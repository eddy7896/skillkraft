"""Official evaluations: unseen work, a time limit, a locked-down screen and a log the trainer watches."""

from collections.abc import Iterator

import pytest
from conftest import CONTENT, add_user, settings_for, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text

from skillkraft_core import db
from skillkraft_core.content import load_evaluations, load_exercises, load_modules
from skillkraft_runner.worker import process_one, score_code

UNSEEN = load_evaluations(CONTENT)
TASKS = sorted(slug for slug, e in UNSEEN.items() if e.module == "boundaries")
EXAM = load_modules(CONTENT)["boundaries"].exam


@pytest.mark.parametrize("slug", sorted(UNSEEN))
def test_each_unseen_exercise_can_be_scored_in_full(slug):
    exercise = UNSEEN[slug]
    settings = settings_for("skillkraft_runner")
    assert score_code(exercise, exercise.reference_test, settings).score == 100
    assert score_code(exercise, exercise.starter_test, settings).score < 100
    assert slug not in load_exercises(CONTENT)


@pytest.fixture
def room(owner, app) -> Iterator[tuple]:
    """A trainer and a learner, with one evaluation created but not started."""
    with (
        TestClient(app, base_url="https://testserver") as boss,
        TestClient(app, base_url="https://testserver") as learner,
    ):
        admin = sign_in(boss, "boss", add_user(owner, "boss", "admin"))
        token = sign_in(learner, "l01", add_user(owner, "l01"))
        data = {"csrf": admin, "title": "Week one", "minutes": "30", "module": "boundaries"}
        assert boss.post("/admin/evaluations", data=data).status_code == 200
        yield boss, admin, learner, token


def test_nothing_unseen_shows_before_the_start(room):
    _, _, learner, _ = room
    page = learner.get("/evaluation").text
    assert not [e for e in UNSEEN.values() if e.brief in page]


def test_an_open_evaluation_locks_practice_and_hides_the_score(owner, room):
    boss, admin, learner, token = room
    slug = TASKS[0]
    boss.post("/admin/evaluations/1/start", data={"csrf": admin})
    for path in ("/", "/exercises/first-test", "/modules/first-test/learn", "/submissions/1"):
        response = learner.get(path, follow_redirects=False)
        assert response.headers.get("location") == "/evaluation", path
    paper = learner.get("/evaluation").text
    assert UNSEEN[slug].brief in paper and paper.count('class="card focus stack answer"') == 8
    assert not [q for q in EXAM if q.explanation in paper]
    for number, question in enumerate(EXAM[:4]):
        sent = learner.post("/evaluation/answers", data={"csrf": token, "question": number, "choice": question.answer})
        assert sent.status_code == 204

    sent = learner.post(f"/evaluation/{slug}/submit", data={"csrf": token, "code": UNSEEN[slug].reference_test})
    assert sent.status_code == 200
    everything = {**load_exercises(CONTENT), **UNSEEN}
    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    process_one(runner, everything, settings_for("skillkraft_runner"))
    shown = learner.get("/submissions/1/sealed").text
    assert "Sent" in shown and "Score" not in shown and 'class="clue"' not in shown
    assert "%</span>" not in learner.get("/evaluation").text
    watch = boss.get("/admin/evaluations/1").text
    assert "100%" in watch and "4 right" in watch

    boss.post("/admin/evaluations/1/close", data={"csrf": admin})
    assert "%</span>" not in learner.get("/evaluation").text
    boss.post("/admin/evaluations/1/release", data={"csrf": admin})
    assert "50%</span>" in learner.get("/evaluation").text
    assert learner.get("/").status_code == 200


def test_rule_breaks_are_recorded_and_shown_to_the_trainer(owner, room):
    boss, admin, learner, token = room
    boss.post("/admin/evaluations/1/start", data={"csrf": admin})
    for kind in ("hidden", "hidden", "fullscreen", "paste"):
        assert learner.post("/evaluation/events", data={"csrf": token, "kind": kind}).status_code == 204
    assert learner.post("/evaluation/events", data={"csrf": token, "kind": "made-up"}).status_code == 422
    watch = boss.get("/admin/evaluations/1").text
    assert 'data-learner="l01" data-breaks="4"' in watch


def test_late_work_is_refused(owner, room):
    boss, admin, learner, token = room
    boss.post("/admin/evaluations/1/start", data={"csrf": admin})
    with owner.begin() as conn:
        conn.execute(text("UPDATE evaluations SET started_at = now() - interval '31 minutes'"))
    late = learner.post(f"/evaluation/{TASKS[0]}/submit", data={"csrf": token, "code": "x"})
    assert late.status_code == 409


def test_each_task_can_be_sent_while_another_is_still_running(room):
    boss, admin, learner, token = room
    boss.post("/admin/evaluations/1/start", data={"csrf": admin})
    first, second = TASKS
    for slug, status in ((first, 200), (second, 200), (first, 409)):
        assert learner.post(f"/evaluation/{slug}/submit", data={"csrf": token, "code": "x"}).status_code == status


@pytest.mark.parametrize("code", ["def test_x():\n    print('LEAK-CHECK')\n    assert False\n", "def test_x(:\n"])
def test_an_evaluation_run_shows_no_output_even_after_release(room, code):
    boss, admin, learner, token = room
    boss.post("/admin/evaluations/1/start", data={"csrf": admin})
    learner.post(f"/evaluation/{TASKS[0]}/submit", data={"csrf": token, "code": code})
    settings = settings_for("skillkraft_runner")
    process_one(db.make_engine(settings.database_url), {**load_exercises(CONTENT), **UNSEEN}, settings)

    def shows_nothing():
        page = learner.get("/submissions/1/sealed").text
        assert "Sent" in page
        for word in ("LEAK-CHECK", "Output on", "must pass", "test_x", 'class="code"'):
            assert word not in page

    shows_nothing()
    boss.post("/admin/evaluations/1/close", data={"csrf": admin})
    boss.post("/admin/evaluations/1/release", data={"csrf": admin})
    shows_nothing()

"""Tool work in evaluations, feedback after release, mock competitions and the trainer's results report."""

from collections.abc import Iterator

import pytest
from conftest import CONTENT, add_user, settings_for, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text

from skillkraft_core import db
from skillkraft_core.content import load_evaluation_uploads, load_modules, load_uploads
from skillkraft_runner.worker import load_jobs, process_one, score_upload

MODULES = load_modules(CONTENT)
SEALED = load_evaluation_uploads(CONTENT)
EXAM = MODULES["boundaries"].exam
# The sealed tasks hold reference answers, so they are added once the repository is private.
needs_sealed = pytest.mark.skipif(not SEALED, reason="sealed tool tasks are not in this checkout")


def tool_settings(tool):
    return settings_for("skillkraft_runner").model_copy(update={"runner_kind": tool})


@needs_sealed
def test_each_tool_has_a_sealed_task_with_new_faults():
    assert {t.tool for t in SEALED.values()} == {"newman", "selenium", "jmeter"}
    practice = load_uploads(CONTENT)
    assert not set(SEALED) & set(practice)
    used = {(m.old, m.new) for t in practice.values() for m in t.mutants}
    for task in SEALED.values():
        assert len(task.mutants) >= 4 and MODULES[task.module].exam, task.slug
        assert not used & {(m.old, m.new) for m in task.mutants}, task.slug
        assert task.job in load_jobs(tool_settings(task.tool))


@pytest.mark.parametrize("slug", sorted(SEALED))
def test_the_reference_catches_every_fault_and_nothing_does_not(slug):
    task = SEALED[slug]
    result = score_upload(task, task.reference, tool_settings(task.tool))
    assert (result.score, result.survived) == (100, 0), (result.survivors, result.output)
    assert score_upload(task, "not a test file", tool_settings(task.tool)).score < 100


@pytest.fixture
def room(owner, app) -> Iterator[tuple]:
    with (
        TestClient(app, base_url="https://testserver") as boss,
        TestClient(app, base_url="https://testserver") as learner,
    ):
        admin = sign_in(boss, "boss", add_user(owner, "boss", "admin"))
        token = sign_in(learner, "l01", add_user(owner, "l01"))
        yield boss, admin, learner, token


def create(boss, admin, *modules, title="Paper"):
    data = {"csrf": admin, "title": title, "minutes": "90", "module": list(modules)}
    assert boss.post("/admin/evaluations", data=data).status_code == 200


def act(boss, admin, action, number=1):
    assert boss.post(f"/admin/evaluations/{number}/{action}", data={"csrf": admin}).status_code == 200


@needs_sealed
def test_a_tool_task_is_sealed_scored_and_screen_rules_are_off(owner, room):
    boss, admin, learner, token = room
    task = next(t for t in SEALED.values() if t.tool == "newman")
    create(boss, admin, task.module)
    assert task.brief not in learner.get("/evaluation").text
    act(boss, admin, "start")
    paper = learner.get("/evaluation").text
    assert task.brief in paper and 'type="file"' in paper and 'data-tools="true"' in paper
    assert learner.get("/downloads/skillkraft-drive.zip", follow_redirects=False).status_code == 200
    assert learner.post("/evaluation/events", data={"csrf": token, "kind": "blur"}).status_code == 204
    assert 'data-learner="l01" data-breaks="0"' in boss.get("/admin/evaluations/1").text
    files = {"upload": ("c.json", task.reference.encode(), "application/json")}
    sent = learner.post(f"/evaluation/uploads/{task.slug}/submit", data={"csrf": token}, files=files)
    assert sent.status_code == 200 and "Waiting" in sent.text
    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    assert process_one(runner, load_jobs(tool_settings("newman")), tool_settings("newman"))
    shown = learner.get("/submissions/1/sealed").text
    assert "Sent" in shown and "Score" not in shown
    assert "100%" in boss.get("/admin/evaluations/1").text


def test_a_python_only_paper_stays_strict(room):
    boss, admin, learner, _ = room
    create(boss, admin, "boundaries")
    act(boss, admin, "start")
    assert 'data-tools="false"' in learner.get("/evaluation").text


def test_the_clock_sends_only_the_work_forms(room):
    script = room[2].get("/static/proctor.js").text
    assert '"#work form[hx-post]"' in script


def test_a_mock_competition_mixes_modules_and_ranks_for_the_trainer_only(owner, app, room):
    boss, admin, learner, token = room
    create(boss, admin, "boundaries", "first-test", title="Mock")
    act(boss, admin, "start")
    # The paper follows course order, whatever order the modules were ticked in.
    first, second = [name for name in MODULES if name in ("boundaries", "first-test")]
    both = [*MODULES[first].exam, *MODULES[second].exam]
    paper = learner.get("/evaluation").text
    assert paper.count('class="card focus stack answer"') == len(both)
    last = len(both) - 1
    data = {"csrf": token, "question": last, "choice": both[last].answer}
    assert learner.post("/evaluation/answers", data=data).status_code == 204
    data["question"] = len(both)
    assert learner.post("/evaluation/answers", data=data).status_code == 409
    with owner.connect() as conn:
        row = conn.execute(text("SELECT module, question FROM quiz_answers")).one()
    assert tuple(row) == (second, len(MODULES[second].exam) - 1)
    board = boss.get("/admin/evaluations/1").text
    assert "Rank" in board and "1 right" in board
    act(boss, admin, "close")
    act(boss, admin, "release")
    assert "Rank" not in learner.get("/evaluation/results/1").text


def test_feedback_opens_only_after_release_to_those_who_sat_it(owner, app, room):
    boss, admin, learner, token = room
    create(boss, admin, "boundaries")
    act(boss, admin, "start")
    wrong = (EXAM[0].answer + 1) % 4
    learner.post("/evaluation/answers", data={"csrf": token, "question": 0, "choice": wrong})
    act(boss, admin, "close")
    assert learner.get("/evaluation/results/1").status_code == 404
    act(boss, admin, "release")
    page = learner.get("/evaluation/results/1").text
    assert EXAM[0].explanation in page and "Not quite" in page and "Not answered" in page
    assert 'href="/evaluation/results/1"' in learner.get("/evaluation").text
    with TestClient(app, base_url="https://testserver") as absent:
        sign_in(absent, "l02", add_user(owner, "l02"))
        assert absent.get("/evaluation/results/1").status_code == 404
    create(boss, admin, "boundaries", title="Second")
    act(boss, admin, "start", 2)
    assert learner.get("/evaluation/results/1").status_code == 404, "no old papers during a new one"


def test_the_trainer_sees_what_the_class_missed_and_downloads_scores(owner, room):
    boss, admin, learner, token = room
    create(boss, admin, "boundaries", title="=Week one")
    act(boss, admin, "start")
    learner.post("/evaluation/answers", data={"csrf": token, "question": 0, "choice": EXAM[0].answer})
    act(boss, admin, "close")
    report = boss.get("/admin/evaluations/1/report").text
    assert "1 of 1" in report and "0 of 1" in report and EXAM[1].question in report
    table = boss.get("/admin/results").text
    assert 'data-learner="l01"' in table and "10%" in table
    download = boss.get("/admin/results.csv")
    assert download.headers["content-type"].startswith("text/csv")
    assert "l01,'=Week one,10" in download.text
    for path in ("/admin/results", "/admin/results.csv", "/admin/evaluations/1/report"):
        assert learner.get(path).status_code == 403

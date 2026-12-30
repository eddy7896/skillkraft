"""Learn, practise, clues for surviving bugs, and time spent on each step."""

from conftest import CONTENT, add_user, settings_for, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text

from skillkraft_core import db
from skillkraft_core.content import load_exercises
from skillkraft_runner.worker import process_one


def test_every_bug_has_a_clue_and_an_explanation_that_give_no_code_away():
    for exercise in load_exercises(CONTENT).values():
        assert exercise.lesson and exercise.example
        assert len(exercise.bug_notes) == len(exercise.bugs)
        shown = " ".join([*exercise.lesson, exercise.example, *[n.clue + n.explanation for n in exercise.bug_notes]])
        for code in (exercise.solution, *exercise.bugs):
            assert not [line for line in code.splitlines() if len(line.strip()) > 8 and line.strip() in shown]


def test_a_learner_reads_the_lesson_then_gets_a_clue_for_each_surviving_bug(owner, client, exercises):
    exercise = exercises["first-test"]
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    assert "/exercises/first-test/learn" in client.get("/").text
    assert exercise.lesson[0][:30] in client.get("/exercises/first-test/learn").text
    code = "from solution import total\ndef test_one():\n    assert total([5]) == 5\n"
    client.post("/exercises/first-test/submit", data={"csrf": csrf, "code": code})
    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    process_one(runner, exercises, settings_for("skillkraft_runner"))
    page = client.get("/submissions/1").text
    assert page.count('class="clue"') == 2 and "Explain" in page


def beat(client, csrf, stage="learn", slug="first-test"):
    return client.post("/activity", data={"csrf": csrf, "slug": slug, "stage": stage})


def test_time_is_counted_by_the_server_and_cannot_be_inflated(owner, app):
    with (
        TestClient(app, base_url="https://testserver") as learner,
        TestClient(app, base_url="https://testserver") as boss,
    ):
        csrf = sign_in(learner, "l01", add_user(owner, "l01"))
        for _ in range(5):
            assert beat(learner, csrf).status_code == 204
        with owner.begin() as conn:
            assert conn.execute(text("SELECT sum(seconds) FROM time_spent")).scalar_one() <= 16
            conn.execute(text("UPDATE beats SET at = now() - interval '1 hour'"))
        beat(learner, csrf, "practice")
        with owner.connect() as conn:
            practice = conn.execute(text("SELECT seconds FROM time_spent WHERE stage = 'practice'")).scalar_one()
        assert practice == 15
        assert beat(learner, csrf, "nap").status_code == 422
        assert beat(learner, csrf, slug="boundaries").status_code == 404
        sign_in(boss, "boss", add_user(owner, "boss", "admin"))
        assert "Time spent" in boss.get("/admin/learners/1").text

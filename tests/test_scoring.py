"""E-SCR-1 and E-SCR-2: the runner alone scores, and bugged versions never reach a browser."""

import pytest
from conftest import CONTENT, add_user, settings_for, sign_in
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from skillkraft_core import db
from skillkraft_core.content import load_exercises
from skillkraft_runner.worker import process_one, score_code

SLUGS = sorted(load_exercises(CONTENT))


def test_there_are_three_tasks_per_module_with_at_least_four_bugs_each(exercises):
    assert len(exercises) == 39
    assert all(len(e.bugs) >= 4 for e in exercises.values())


@pytest.mark.parametrize("slug", SLUGS)
def test_reference_solution_scores_full_and_empty_scores_zero(slug, exercises):
    settings = settings_for("skillkraft_runner")
    exercise = exercises[slug]
    full = score_code(exercise, exercise.reference_test, settings)
    assert (full.score, full.survived) == (100, 0), full.output
    assert score_code(exercise, "", settings).score == 0
    assert score_code(exercise, exercise.starter_test, settings).score < 100


def test_a_test_that_fails_on_correct_code_scores_zero(exercises):
    result = score_code(exercises["first-test"], "def test_a():\n    assert False\n", settings_for("skillkraft_runner"))
    assert result.score == 0 and "assert False" in result.output


def test_the_web_role_cannot_set_a_score(owner):
    add_user(owner, "l01")
    web = db.make_engine(settings_for("skillkraft_web").database_url)
    with web.begin() as conn:
        conn.execute(text("INSERT INTO submissions (user_id, exercise_slug, code) VALUES (1, 'first-test', 'x')"))
    for statement in (
        "UPDATE submissions SET score = 100",
        "INSERT INTO submissions (user_id, exercise_slug, code, score) VALUES (1, 'x', 'x', 100)",
    ):
        with pytest.raises(ProgrammingError), web.begin() as conn:
            conn.execute(text(statement))


def test_submit_run_and_show_the_score_without_leaking_bugs(owner, client, exercises):
    exercise = exercises["first-test"]
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    code = exercise.reference_test
    queued = client.post("/exercises/first-test/submit", data={"csrf": csrf, "code": code, "score": "100"})
    assert queued.status_code == 200 and "Waiting" in queued.text
    second = client.post("/exercises/first-test/submit", data={"csrf": csrf, "code": code})
    assert second.status_code == 409

    runner = db.make_engine(settings_for("skillkraft_runner").database_url)
    assert process_one(runner, exercises, settings_for("skillkraft_runner")) is True
    assert process_one(runner, exercises, settings_for("skillkraft_runner")) is False

    pages = [client.get(p).text for p in ("/", "/exercises/first-test", "/submissions/1")]
    assert "100" in pages[2]
    for page in pages:
        for bug in exercise.bugs:
            changed = set(bug.splitlines()) - set(exercise.solution.splitlines())
            assert not [line for line in changed if line.strip() and line.strip() in page]
        assert exercise.solution not in page


def test_oversized_and_unknown_input_is_refused(owner, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    big = client.post("/exercises/first-test/submit", data={"csrf": csrf, "code": "x" * 30_000})
    assert big.status_code == 413
    missing = client.post("/exercises/no-such/submit", data={"csrf": csrf, "code": "x"})
    assert missing.status_code == 404

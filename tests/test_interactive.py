"""Live class board, tutorial checklist, sortable tables, raise-hand and instant progress."""

from collections.abc import Iterator

import pytest
from conftest import CONTENT, add_user, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text

from skillkraft_core.content import load_modules, load_tutorials

TUTORIALS = load_tutorials(CONTENT)
SLUG, TUTORIAL = next(iter(TUTORIALS.items()))
MODULES = load_modules(CONTENT)


@pytest.fixture
def room(owner, app) -> Iterator[tuple]:
    with (
        TestClient(app, base_url="https://testserver") as boss,
        TestClient(app, base_url="https://testserver") as learner,
    ):
        boss_token = sign_in(boss, "boss", add_user(owner, "boss", "admin"))
        token = sign_in(learner, "l01", add_user(owner, "l01"))
        yield boss, boss_token, learner, token


def _row(page: str, username: str) -> str:
    start = page.index(f'data-learner="{username}"')
    return page[start : page.index("</tr>", start)]


def test_the_board_refreshes_itself_only_for_today(room):
    boss, _, _, _ = room
    assert 'hx-trigger="every 10s"' in boss.get("/admin/today").text
    assert "hx-trigger" not in boss.get("/admin/today", params={"day": "2020-01-01"}).text


def test_the_board_says_what_a_learner_is_on(room):
    boss, _, learner, token = room
    learner.post("/activity", data={"csrf": token, "slug": "first-test", "stage": "learn"})
    assert f"Learn: {MODULES['first-test'].title}" in _row(boss.get("/admin/today").text, "l01")


def test_three_runs_without_full_marks_are_flagged(owner, room):
    boss, _, _, _ = room
    with owner.begin() as conn:
        for _ in range(3):
            conn.execute(
                text(
                    "INSERT INTO submissions (user_id, exercise_slug, code, status, score) "
                    "VALUES (2, 'first-test', 'x', 'done', 40)"
                )
            )
    assert "3 runs without full marks" in _row(boss.get("/admin/today").text, "l01")


def test_a_raised_hand_reaches_the_trainer_and_can_be_lowered(room):
    boss, boss_token, learner, token = room
    assert "I&#39;m stuck" in learner.get("/").text or "I'm stuck" in learner.get("/").text
    raised = learner.post("/help", data={"csrf": token, "place": "/tools", "up": "true"})
    assert raised.status_code == 200 and "Lower hand" in learner.get("/").text
    board = boss.get("/admin/today").text
    assert "Asked for help" in _row(board, "l01") and "/tools" in board
    assert "Asked for help" in boss.get("/admin/log").text
    assert boss.post("/admin/help/2/clear", data={"csrf": boss_token}).status_code == 200
    assert "Asked for help" not in _row(boss.get("/admin/today").text, "l01")
    assert "Lower hand" not in learner.get("/").text


def test_only_the_trainer_lowers_another_hand(room):
    _, _, learner, token = room
    assert learner.post("/admin/help/2/clear", data={"csrf": token}).status_code == 403
    assert learner.post("/help", data={"place": "/", "up": "true"}).status_code == 403  # no CSRF token


def test_a_learner_ticks_tutorial_steps_and_only_their_own_show(owner, app, room):
    boss, _, learner, token = room
    path = f"/tutorials/{SLUG}"
    total = len(TUTORIAL.steps)
    assert f"0 of {total} steps done" in learner.get(path).text
    reply = learner.post(f"{path}/steps/1", data={"csrf": token, "done": "true"}, headers={"HX-Request": "true"})
    assert reply.status_code == 200 and f"1 of {total} steps done" in reply.text
    assert f"1 of {total} steps done" in learner.get(path).text
    with TestClient(app, base_url="https://testserver") as other:
        sign_in(other, "l02", add_user(owner, "l02"))
        assert f"0 of {total} steps done" in other.get(path).text
    assert f"1 of {total}" in boss.get("/admin/learners/2").text
    learner.post(f"{path}/steps/1", data={"csrf": token, "done": "false"})
    assert f"0 of {total} steps done" in learner.get(path).text
    assert learner.post(f"{path}/steps/{total + 1}", data={"csrf": token, "done": "true"}).status_code == 404


def test_the_tables_can_be_searched_and_sorted(room):
    boss, _, _, _ = room
    for path in ("/admin/today", "/admin/progress"):
        page = boss.get(path).text
        assert "data-sortable" in page and 'data-filter="' in page and "/static/tables.js" in page
    assert "/static/copy.js" in room[2].get(f"/tutorials/{SLUG}").text


def test_a_day_in_the_grid_opens_that_day(room):
    boss, _, learner, token = room
    learner.post("/activity", data={"csrf": token, "slug": "first-test", "stage": "learn"})
    assert "&amp;learner=l01" in boss.get("/admin/today").text


def test_a_right_answer_shows_the_session_moving(owner, room):
    _, _, learner, token = room
    module = MODULES["first-test"]
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO releases (session) VALUES (:n) ON CONFLICT DO NOTHING"), {"n": module.session})
    url = f"/modules/{module.slug}/questions/0"
    reply = learner.post(url, data={"csrf": token, "choice": str(module.quiz[0].answer)})
    assert f"Session {module.session}:" in reply.text and "<progress" in reply.text


def test_the_evaluation_clock_sends_only_the_work_forms(room):
    # It once sent every form on the page, raising each learner's hand as time ran out.
    assert '"#work form[hx-post]"' in room[2].get("/static/proctor.js").text

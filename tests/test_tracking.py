"""The trainer's daily tracking: who came, for how long, what they ran, and a log of what happened."""

from collections.abc import Iterator

import pytest
from conftest import add_user, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text


@pytest.fixture
def room(owner, app) -> Iterator[tuple]:
    with (
        TestClient(app, base_url="https://testserver") as boss,
        TestClient(app, base_url="https://testserver") as learner,
    ):
        sign_in(boss, "boss", add_user(owner, "boss", "admin"))
        password = add_user(owner, "l01")
        add_user(owner, "l02")
        learner.post("/login", data={"username": "l01", "password": "not-it"})
        token = sign_in(learner, "l01", password)
        yield boss, learner, token


def _row(page: str, username: str) -> str:
    start = page.index(f'data-learner="{username}"')
    return page[start : page.index("</tr>", start)]


def test_today_shows_who_came_and_who_did_not(owner, room):
    boss, learner, token = room
    data = {"csrf": token, "slug": "first-test", "stage": "learn"}
    assert learner.post("/activity", data=data).status_code == 204
    learner.post("/exercises/first-test/submit", data={"csrf": token, "code": "x"})
    page = boss.get("/admin/today").text
    came, missing = _row(page, "l01"), _row(page, "l02")
    assert "Active" in came and "15 s" in came and 'data-runs="1"' in came
    assert "Not seen" in missing and 'data-runs="0"' in missing
    assert "1 of 2" in page
    with owner.connect() as conn:
        assert conn.execute(text("SELECT seconds FROM daily_time")).scalar_one() == 15


def test_the_log_lists_what_happened(owner, room):
    boss, learner, token = room
    learner.post("/exercises/first-test/submit", data={"csrf": token, "code": "x"})
    log = boss.get("/admin/log").text
    for words in ("Signed in", "Wrong password", "Sent a run", "l01"):
        assert words in log
    assert "Signed in" not in boss.get("/admin/log", params={"learner": "l02"}).text
    assert "Sent a run" not in boss.get("/admin/log", params={"day": "2020-01-01"}).text
    assert boss.get("/admin/log", params={"day": "yesterday"}).status_code == 422
    history = boss.get("/admin/learners/3").text + boss.get("/admin/learners/2").text
    assert "Last 14 days" in history


def test_a_day_is_counted_in_local_time(owner, room):
    boss, _, _ = room
    with owner.begin() as conn:
        conn.execute(text("INSERT INTO audit_events (kind, username, at) VALUES ('login', 'l02', '2026-01-05 20:00Z')"))
    assert "Signed in" in boss.get("/admin/log", params={"day": "2026-01-06"}).text
    assert "Signed in" not in boss.get("/admin/log", params={"day": "2026-01-05"}).text


def test_learners_cannot_see_the_tracking(room):
    _, learner, _ = room
    for path in ("/admin/today", "/admin/log"):
        assert learner.get(path).status_code == 403

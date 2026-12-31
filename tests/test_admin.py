"""The trainer's panel: progress and code (SSOT V2), session release (C4) and account handling (A1, A2)."""

import re
from collections.abc import Iterator

import pytest
from conftest import add_user, sign_in
from fastapi.testclient import TestClient
from sqlalchemy import text


@pytest.fixture
def admin(owner, app) -> Iterator[tuple[TestClient, str]]:
    with TestClient(app, base_url="https://testserver") as client:
        yield client, sign_in(client, "boss", add_user(owner, "boss", "admin"))


def created(page: str) -> list[tuple[str, str]]:
    return re.findall(r'data-username="([^"]+)" data-password="([^"]+)"', page)


def add_scored_submission(owner, username: str, slug: str, score: int, code: str) -> int:
    add_user(owner, username)
    with owner.begin() as conn:
        sql = (
            "INSERT INTO submissions (user_id, exercise_slug, code, status, score, survived) "
            "SELECT id, :s, :c, 'done', :n, 1 FROM users WHERE username = :u RETURNING id"
        )
        return conn.execute(text(sql), {"s": slug, "c": code, "n": score, "u": username}).scalar_one()


def test_progress_shows_best_scores_and_code_escaped(owner, admin):
    client, _ = admin
    number = add_scored_submission(owner, "l01", "first-test", 75, "# <script>alert(1)</script>")
    table = client.get("/admin/progress")
    assert table.status_code == 200 and "l01" in table.text and "75%" in table.text
    learner = client.get("/admin/learners/2")
    assert f"/admin/submissions/{number}" in learner.text
    shown = client.get(f"/admin/submissions/{number}").text
    assert "&lt;script&gt;alert(1)" in shown and "<script>alert(1)" not in shown
    assert client.get("/admin/learners/999").status_code == 404
    assert client.get("/admin/submissions/999").status_code == 404


def test_an_unreleased_exercise_is_invisible_until_released(owner, app, admin):
    trainer, csrf = admin
    with TestClient(app, base_url="https://testserver") as learner:
        token = sign_in(learner, "l01", add_user(owner, "l01"))
        assert "boundaries" not in learner.get("/courses/software-testing/modules").text
        assert learner.get("/exercises/boundaries").status_code == 404
        sent = learner.post("/exercises/boundaries/submit", data={"csrf": token, "code": "x"})
        assert sent.status_code == 404

        assert trainer.post("/admin/sessions/3", data={"csrf": csrf, "released": "true"}).status_code == 200
        assert "boundaries" in learner.get("/courses/software-testing/modules").text
        assert learner.get("/exercises/boundaries").status_code == 200

        trainer.post("/admin/sessions/3", data={"csrf": csrf, "released": "false"})
        assert learner.get("/exercises/boundaries").status_code == 404


def test_only_sessions_with_content_can_be_released(admin):
    client, csrf = admin
    assert client.post("/admin/sessions/31", data={"csrf": csrf, "released": "true"}).status_code == 404


def test_the_trainer_can_choose_user_ids(owner, admin):
    client, csrf = admin
    page = client.post("/admin/users", data={"csrf": csrf, "names": "blue-01\r\nblue-02\r\n"})
    assert [name for name, _ in created(page.text)] == ["blue-01", "blue-02"]
    for names in ("ok-id\nblue-01", "Bad Name", "=cmd", "twice-1\ntwice-1"):
        refused = client.post("/admin/users", data={"csrf": csrf, "names": names})
        assert refused.status_code == 422, names
        assert not created(refused.text)
    with owner.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM users")).scalar_one() == 3


def test_accounts_can_be_searched_without_wildcards(owner, admin):
    client, _ = admin
    add_user(owner, "blue-01")
    add_user(owner, "red-01")
    found = client.get("/admin/users", params={"q": "blue"}).text
    assert "blue-01" in found and "red-01" not in found
    assert "red-01" not in client.get("/admin/users", params={"q": "%"}).text

"""The practice app the laptop labs are written against. It runs on learner laptops, not on the server."""

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

APP = Path(__file__).parents[1] / "practice-apps" / "drive" / "app.py"


def drive(monkeypatch, bugs=False):
    monkeypatch.setenv("DRIVE_BUGS", "1" if bugs else "0")
    monkeypatch.syspath_prepend(str(APP.parent))
    spec = importlib.util.spec_from_file_location("drive_app", APP)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.app)


def token(client, name="ana"):
    reply = client.post("/api/login", json={"username": name, "password": f"{name}-pass-1"})
    assert reply.status_code == 200
    return {"Authorization": f"Bearer {reply.json()['token']}"}


def test_health_and_sign_in(monkeypatch):
    client = drive(monkeypatch)
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.post("/api/login", json={"username": "ana", "password": "no"}).status_code == 401
    assert client.get("/api/files").status_code == 401
    assert 'id="username"' in client.get("/").text


def test_files_can_be_created_read_renamed_and_deleted(monkeypatch):
    client = drive(monkeypatch)
    ana = token(client)
    made = client.post("/api/files", json={"name": "notes.txt", "content": "hi"}, headers=ana)
    assert made.status_code == 201
    number = made.json()["id"]
    assert client.get(f"/api/files/{number}", headers=ana).json() == {
        "id": number,
        "name": "notes.txt",
        "content": "hi",
    }
    assert client.post("/api/files", json={"name": "Notes.txt", "content": ""}, headers=ana).status_code == 409
    assert client.post("/api/files", json={"name": "  ", "content": ""}, headers=ana).status_code == 400
    assert client.put(f"/api/files/{number}", json={"name": "new.txt"}, headers=ana).json()["name"] == "new.txt"
    assert [f["name"] for f in client.get("/api/files?q=NEW", headers=ana).json()] == ["new.txt"]
    assert client.delete(f"/api/files/{number}", headers=ana).status_code == 204
    assert client.get(f"/api/files/{number}", headers=ana).status_code == 404


def test_one_user_cannot_touch_anothers_file(monkeypatch):
    client = drive(monkeypatch)
    ana, bo = token(client), token(client, "bo")
    number = client.post("/api/files", json={"name": "a", "content": "x"}, headers=ana).json()["id"]
    assert client.get(f"/api/files/{number}", headers=bo).status_code == 403
    assert client.delete(f"/api/files/{number}", headers=bo).status_code == 403
    assert client.post("/api/reset").status_code == 204


def test_the_slow_endpoint_is_capped(monkeypatch):
    assert drive(monkeypatch).get("/api/slow?ms=999999").json() == {"waited_ms": 2000}


@pytest.mark.parametrize("bugs, duplicate, other_delete, search", [(False, 409, 403, 1), (True, 201, 204, 0)])
def test_planted_defects_appear_only_when_asked_for(monkeypatch, bugs, duplicate, other_delete, search):
    client = drive(monkeypatch, bugs)
    ana, bo = token(client), token(client, "bo")
    number = client.post("/api/files", json={"name": "Plan", "content": ""}, headers=ana).json()["id"]
    assert len(client.get("/api/files?q=plan", headers=ana).json()) == search
    assert client.post("/api/files", json={"name": "plan", "content": ""}, headers=ana).status_code == duplicate
    assert client.delete(f"/api/files/{number}", headers=bo).status_code == other_delete

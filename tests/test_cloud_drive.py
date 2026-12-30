"""The cloud-drive practice project (ADR-0014): accounts, files, sharing and administration."""

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FOLDER = Path(__file__).parents[1] / "practice-apps" / "drive"
API = "/v1/api"
PASSWORD = "practice-pass-1"


@pytest.fixture
def drive(monkeypatch):
    monkeypatch.syspath_prepend(str(FOLDER))
    sys.modules.pop("cloud", None)
    spec = importlib.util.spec_from_file_location("drive_app", FOLDER / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.app)


def captcha(client):
    data = client.get(f"{API}/captcha").json()["data"]
    assert len(data["code"]) == 6 and data["code"].isdigit()
    return {"captcha_id": data["captcha_id"], "code": data["code"]}


def register(client, name, password=PASSWORD, email=None):
    body = {"email": email or f"{name}@drive.test", "nickname": name, "password": password, **captcha(client)}
    return client.post(f"{API}/auth/register", json=body)


def login(client, email, password=PASSWORD):
    return client.post(f"{API}/auth/login", json={"email": email, "password": password, **captcha(client)})


def signed_in(client, name):
    register(client, name)
    token = login(client, f"{name}@drive.test").json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


def upload(client, who, name="a.txt", content=b"hello", parent=0):
    return client.post(f"{API}/files/upload", headers=who, data={"parent": parent}, files={"file": (name, content)})


def test_register_and_sign_in(drive):
    made = register(drive, "ana")
    assert (made.status_code, made.json()["code"], made.json()["message"]) == (201, 201, "Registered successfully")
    assert register(drive, "ana").json()["message"] == "The email address is already registered"
    assert register(drive, "bo", "1234").json()["message"] == "Password length must be between 8 and 32 characters"
    assert register(drive, "bo", email="bo@drive").json()["message"] == "Please enter a valid email address"
    ok = login(drive, "ana@drive.test").json()
    assert ok["message"] == "Login successful" and ok["data"]["nickname"] == "ana"
    bad = login(drive, "ana@drive.test", "wrong-pass-1")
    assert (bad.status_code, bad.json()["message"]) == (401, "Invalid email or password")


def test_a_code_works_once(drive):
    register(drive, "ana")
    used = captcha(drive)
    body = {"email": "ana@drive.test", "password": PASSWORD, **used}
    assert drive.post(f"{API}/auth/login", json=body).status_code == 200
    assert drive.post(f"{API}/auth/login", json=body).json()["message"] == "Invalid verification code"


def test_password_reset_change_and_sign_out(drive):
    register(drive, "ana")
    body = {"email": "ana@drive.test", "nickname": "ana", "password": "another-pass-1", **captcha(drive)}
    assert drive.post(f"{API}/auth/password/reset", json=body).json()["message"] == "Password reset successful"
    token = login(drive, "ana@drive.test", "another-pass-1").json()["data"]["token"]
    who = {"Authorization": f"Bearer {token}"}
    change = {"old_password": "another-pass-1", "new_password": "third-pass-12"}
    assert drive.put(f"{API}/auth/password", headers=who, json=change).status_code == 200
    assert drive.post(f"{API}/auth/logout", headers=who).status_code == 200
    assert drive.get(f"{API}/auth/me", headers=who).status_code == 401


def test_folders_files_and_the_recycle_bin(drive):
    ana = signed_in(drive, "ana")
    folder = drive.post(f"{API}/files/folder", headers=ana, json={"name": "Docs", "parent": 0}).json()["data"]
    made = upload(drive, ana, parent=folder["id"])
    assert made.status_code == 201
    number = made.json()["data"]["id"]
    assert upload(drive, ana, parent=folder["id"]).status_code == 409
    assert drive.get(f"{API}/files/{number}/download", headers=ana).content == b"hello"
    details = drive.get(f"{API}/files/{folder['id']}", headers=ana).json()["data"]
    assert (details["type"], details["size"], details["files"], details["folders"]) == ("folder", 5, 1, 0)
    renamed = drive.put(f"{API}/files/{number}", headers=ana, json={"name": "b.txt"}).json()["data"]
    assert renamed["path"] == "My Files/Docs/b.txt"
    assert drive.put(f"{API}/files/{number}/move", headers=ana, json={"parent": 0}).status_code == 200
    assert drive.put(f"{API}/files/{folder['id']}/move", headers=ana, json={"parent": folder["id"]}).status_code == 400
    assert drive.delete(f"{API}/files/{number}", headers=ana).status_code == 200
    assert drive.get(f"{API}/files", headers=ana, params={"parent": 0}).json()["data"] == [folder | {"size": 0}]
    assert [f["name"] for f in drive.get(f"{API}/recycle", headers=ana).json()["data"]] == ["b.txt"]
    assert drive.post(f"{API}/recycle/{number}/restore", headers=ana).status_code == 200
    assert len(drive.get(f"{API}/files", headers=ana).json()["data"]) == 2


def test_files_are_private_and_space_is_limited(drive):
    ana, bo = signed_in(drive, "ana"), signed_in(drive, "bo")
    number = upload(drive, ana).json()["data"]["id"]
    for request in (drive.get, drive.delete):
        assert request(f"{API}/files/{number}", headers=bo).status_code == 403
    assert drive.get(f"{API}/files/{number}/download", headers=bo).status_code == 403
    assert upload(drive, ana, "big.bin", b"x" * 20_000_001).status_code == 413


def test_sharing(drive):
    ana, bo = signed_in(drive, "ana"), signed_in(drive, "bo")
    number = upload(drive, ana).json()["data"]["id"]
    share = drive.post(f"{API}/shares", headers=ana, json={"file_id": number, "days": 1, "access_code": "ab12"})
    assert share.status_code == 201
    data = share.json()["data"]
    asked = {"code": data["code"], "access_code": "ab12"}
    assert drive.post(f"{API}/shares/check", headers=bo, json=asked).json()["data"]["name"] == "a.txt"
    assert drive.post(f"{API}/shares/check", headers=bo, json=asked | {"access_code": "zzzz"}).status_code == 403
    assert drive.post(f"{API}/shares/save", headers=bo, json=asked | {"parent": 0}).status_code == 201
    assert [f["name"] for f in drive.get(f"{API}/files", headers=bo).json()["data"]] == ["a.txt"]
    changed = drive.put(f"{API}/shares/{data['id']}", headers=ana, json={"days": 0}).json()["data"]
    assert changed["expires"] == "never"
    assert drive.delete(f"{API}/shares/{data['id']}", headers=bo).status_code == 403
    assert drive.delete(f"{API}/shares/{data['id']}", headers=ana).status_code == 200
    assert drive.post(f"{API}/shares/check", headers=bo, json=asked).status_code == 404


def test_the_web_page_is_served(drive):
    page = drive.get("/cloud")
    assert page.status_code == 200 and "SkillKraft Drive" in page.text


def test_only_the_administrator_manages_users(drive):
    ana = signed_in(drive, "ana")
    assert drive.get(f"{API}/admin/users", headers=ana).status_code == 403
    boss = {"Authorization": f"Bearer {login(drive, 'admin@drive.test', 'admin-pass-1').json()['data']['token']}"}
    users = drive.get(f"{API}/admin/users", headers=boss).json()["data"]
    number = next(u["id"] for u in users if u["email"] == "ana@drive.test")
    assert drive.put(f"{API}/admin/users/{number}", headers=boss, json={"disabled": True}).status_code == 200
    assert drive.get(f"{API}/auth/me", headers=ana).status_code == 401
    assert login(drive, "ana@drive.test").json()["message"] == "Account disabled"
    assert drive.delete(f"{API}/admin/users/{number}", headers=boss).status_code == 200
    assert drive.post(f"{API}/reset/system").status_code == 200
    assert register(drive, "ana").status_code == 201

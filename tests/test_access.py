"""E-AUTH-1 and E-AUTH-2: deny by default, and a learner sees only their own work."""

import re

from conftest import add_user, sign_in
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import text
from starlette.routing import Mount

from skillkraft_web.security import PUBLIC_PATHS

EXPECTED_PUBLIC = {"/login", "/healthz"}


def all_routes(routes):
    """Every route, including those inside included routers. Anything unrecognised fails the test."""
    for route in routes:
        if hasattr(route, "original_router"):
            assert not route.include_context.prefix, "add prefix handling to this test"
            yield from all_routes(route.original_router.routes)
        elif isinstance(route, Mount):
            assert route.path == "/static", f"unexpected mounted app: {route.path}"
        else:
            assert isinstance(route, APIRoute), f"route the guard may not cover: {route}"
            yield route


def private_routes(app):
    for route in all_routes(app.routes):
        if route.path not in EXPECTED_PUBLIC:
            for method in route.methods:
                yield method, re.sub(r"\{[^}]+\}", "1", route.path)


def test_the_public_list_is_exactly_what_is_expected(app):
    assert set(PUBLIC_PATHS) == EXPECTED_PUBLIC


def test_every_private_route_rejects_no_login(app, client):
    routes = list(private_routes(app))
    assert len(routes) >= 8
    for method, path in routes:
        response = client.request(method, path, follow_redirects=False)
        assert response.status_code in (303, 401), f"{method} {path} gave {response.status_code}"
        if response.status_code == 303:
            assert response.headers["location"] == "/login"


def test_learners_are_refused_admin_routes(owner, app, client):
    csrf = sign_in(client, "l01", add_user(owner, "l01"))
    admin = [(m, p) for m, p in private_routes(app) if p.startswith("/admin")]
    assert admin
    for method, path in admin:
        response = client.request(method, path, data={"csrf": csrf})
        assert response.status_code == 403, f"{method} {path} gave {response.status_code}"


def test_changes_need_the_csrf_token(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    assert client.post("/logout", data={}).status_code == 403
    assert client.post("/logout", data={"csrf": "wrong"}).status_code == 403


def test_a_learner_cannot_read_another_learners_submission(owner, app):
    first, second = add_user(owner, "l01"), add_user(owner, "l02")
    with TestClient(app, base_url="https://testserver") as a, TestClient(app, base_url="https://testserver") as b:
        csrf = sign_in(a, "l01", first)
        sent = a.post("/exercises/first-test/submit", data={"csrf": csrf, "code": "# secret-of-l01"})
        assert sent.status_code == 200
        with owner.connect() as conn:
            submission = conn.execute(text("SELECT id FROM submissions")).scalar_one()
        sign_in(b, "l02", second)
        assert b.get(f"/submissions/{submission}").status_code == 404
        assert "secret-of-l01" not in b.get("/exercises/first-test").text


def test_a_disabled_account_loses_its_session(owner, client):
    sign_in(client, "l01", add_user(owner, "l01"))
    with owner.begin() as conn:
        conn.execute(text("UPDATE users SET disabled = true"))
    assert client.get("/", follow_redirects=False).status_code == 303


def test_repeated_wrong_passwords_are_limited(owner, client):
    password = add_user(owner, "l01")
    for _ in range(10):
        client.post("/login", data={"username": "l01", "password": "wrong"})
    blocked = client.post("/login", data={"username": "l01", "password": password})
    assert blocked.status_code == 429


def test_the_admin_creates_learners_and_sees_each_password_once(owner, app):
    with (
        TestClient(app, base_url="https://testserver") as admin,
        TestClient(app, base_url="https://testserver") as learner,
    ):
        csrf = sign_in(admin, "boss", add_user(owner, "boss", "admin"))
        page = admin.post("/admin/users", data={"csrf": csrf, "count": "3"})
        created = re.findall(r'data-username="([^"]+)" data-password="([^"]+)"', page.text)
        assert len(created) == 3
        assert created[0][1] not in admin.get("/admin/users").text
        sign_in(learner, *created[0])
        with owner.connect() as conn:
            hashes = conn.execute(text("SELECT password_hash FROM users")).scalars().all()
        assert all(h.startswith("$argon2") for h in hashes)


def test_responses_carry_security_headers_and_a_safe_cookie(owner, client):
    password = add_user(owner, "l01")
    response = client.post("/login", data={"username": "l01", "password": password}, follow_redirects=False)
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"

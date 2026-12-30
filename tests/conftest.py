"""Shared fixtures. Needs PostgreSQL (TEST_DATABASE_URL) and, for sandbox tests, Docker."""

import os
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from skillkraft_core import accounts, db
from skillkraft_core.content import load_exercises
from skillkraft_core.settings import Settings
from skillkraft_web.app import create_app

ADMIN_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://postgres@127.0.0.1:55432/skillkraft_test")
CONTENT = Path(__file__).parent.parent / "content"


def settings_for(role: str) -> Settings:
    return Settings(database_url=db.with_role(ADMIN_URL, role), content_dir=CONTENT)


@pytest.fixture(scope="session")
def owner() -> Engine:
    db.migrate(ADMIN_URL)
    return db.make_engine(ADMIN_URL)


@pytest.fixture(autouse=True)
def clean(owner: Engine) -> None:
    with owner.begin() as conn:
        tables = "time_spent, beats, evaluation_events, evaluations, submissions, sessions, audit_events, users"
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
        conn.execute(text("DELETE FROM releases"))
        conn.execute(text("INSERT INTO releases (session) VALUES (2)"))


@pytest.fixture(scope="session")
def exercises():
    return load_exercises(CONTENT)


@pytest.fixture
def app():
    return create_app(settings_for("skillkraft_web"))


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def add_user(owner: Engine, username: str, role: str = "learner") -> str:
    """Create a user and return the password."""
    with owner.begin() as conn:
        return accounts.create_user(conn, username, role)


def csrf_of(html: str) -> str:
    match = re.search(r'name="csrf" value="([^"]+)"', html)
    assert match, "no CSRF token on the page"
    return match.group(1)


def sign_in(client: TestClient, username: str, password: str) -> str:
    """Sign in and return the CSRF token."""
    response = client.post("/login", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return csrf_of(response.text)

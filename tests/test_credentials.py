"""Generated user IDs and passwords are easy to read out, and still random (ADR-0009)."""

import re

from conftest import add_user

from skillkraft_core import accounts

ID = re.compile(r"[a-z]{3,6}-\d{2}")
PASSWORD = re.compile(r"[a-z]{3,6}-[a-z]{3,6}-\d{2}")


def test_words_are_short_plain_and_plentiful():
    assert len(set(accounts.WORDS)) == len(accounts.WORDS) >= 100
    assert all(re.fullmatch(r"[a-z]{3,6}", word) for word in accounts.WORDS)


def test_generated_accounts_are_simple_and_different(owner):
    with owner.begin() as conn:
        created = accounts.create_learners(conn, 40)
    names, passwords = zip(*created, strict=True)
    assert len(set(names)) == 40 and len(set(passwords)) == 40
    assert all(ID.fullmatch(name) for name in names)
    assert all(PASSWORD.fullmatch(password) for password in passwords)


def test_a_taken_id_is_never_reused(owner, monkeypatch):
    add_user(owner, "otter-11")
    offered = iter(["otter-11", "otter-11", "maple-22"])
    monkeypatch.setattr(accounts, "new_username", lambda: next(offered))
    with owner.begin() as conn:
        assert [name for name, _ in accounts.create_learners(conn, 1)] == ["maple-22"]


def test_a_reset_gives_a_learner_a_simple_password_and_the_trainer_a_long_one(owner):
    add_user(owner, "otter-11")
    add_user(owner, "boss", "admin")
    with owner.begin() as conn:
        learner = accounts.reset_password(conn, 1)
        trainer = accounts.reset_password(conn, 2)
    assert learner and PASSWORD.fullmatch(learner[1])
    assert trainer and len(trainer[1]) >= 16 and not PASSWORD.fullmatch(trainer[1])

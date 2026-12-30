"""The only module that queries the database (ADR-0001)."""

from collections.abc import Sequence
from typing import Any

from psycopg import sql as pgsql
from sqlalchemy import Connection, RowMapping, text

PAGE_SIZE = 50


def _one(conn: Connection, sql: str, **values: Any) -> RowMapping | None:
    return conn.execute(text(sql), values).mappings().first()


def _all(conn: Connection, sql: str, **values: Any) -> Sequence[RowMapping]:
    return conn.execute(text(sql), values).mappings().all()


def allow_login(conn: Connection, role: str, password: str) -> None:
    """ALTER ROLE takes no bound parameters, so the values are quoted by the driver (SEC-3)."""
    statement = pgsql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(pgsql.Identifier(role), pgsql.Literal(password))
    driver: Any = conn.connection.driver_connection
    driver.execute(statement)


def insert_user(conn: Connection, username: str, password_hash: str, role: str) -> None:
    sql = "INSERT INTO users (username, password_hash, role) VALUES (:u, :p, :r)"
    conn.execute(text(sql), {"u": username, "p": password_hash, "r": role})


def user_by_name(conn: Connection, username: str) -> RowMapping | None:
    return _one(conn, "SELECT id, username, password_hash, role, disabled FROM users WHERE username = :u", u=username)


def list_users(conn: Connection, page: int, search: str = "") -> Sequence[RowMapping]:
    # position() treats the search text literally, so "%" and "_" are not wildcards.
    sql = (
        "SELECT id, username, role, disabled FROM users "
        "WHERE :q = '' OR position(:q IN username) > 0 ORDER BY id LIMIT :n OFFSET :o"
    )
    return _all(conn, sql, q=search, n=PAGE_SIZE, o=(page - 1) * PAGE_SIZE)


def list_learners(conn: Connection, page: int) -> Sequence[RowMapping]:
    sql = "SELECT id, username, disabled FROM users WHERE role = 'learner' ORDER BY username LIMIT :n OFFSET :o"
    return _all(conn, sql, n=PAGE_SIZE, o=(page - 1) * PAGE_SIZE)


def user_by_id(conn: Connection, user_id: int) -> RowMapping | None:
    return _one(conn, "SELECT id, username, role, disabled FROM users WHERE id = :i", i=user_id)


def learner_totals(conn: Connection) -> RowMapping:
    sql = (
        "SELECT count(*) AS learners, count(*) FILTER (WHERE NOT disabled) AS active, "
        "count(*) FILTER (WHERE EXISTS (SELECT 1 FROM submissions s WHERE s.user_id = u.id)) AS started "
        "FROM users u WHERE role = 'learner'"
    )
    return conn.execute(text(sql)).mappings().one()


def scores_for(conn: Connection, user_ids: Sequence[int]) -> Sequence[RowMapping]:
    sql = (
        "SELECT user_id, exercise_slug, max(score) AS best, count(*) AS attempts FROM submissions "
        "WHERE user_id = ANY(:ids) GROUP BY user_id, exercise_slug"
    )
    return _all(conn, sql, ids=list(user_ids))


def submissions_of(conn: Connection, user_id: int, page: int) -> Sequence[RowMapping]:
    sql = (
        "SELECT id, exercise_slug, status, score, created_at FROM submissions "
        "WHERE user_id = :u ORDER BY id DESC LIMIT :n OFFSET :o"
    )
    return _all(conn, sql, u=user_id, n=PAGE_SIZE, o=(page - 1) * PAGE_SIZE)


def any_submission(conn: Connection, submission_id: int) -> RowMapping | None:
    """For the trainer only (V2); learners go through own_submission."""
    sql = (
        "SELECT s.id, s.user_id, u.username, s.exercise_slug, s.code, s.status, s.score, s.survived, s.output, "
        "s.created_at FROM submissions s JOIN users u ON u.id = s.user_id WHERE s.id = :i"
    )
    return _one(conn, sql, i=submission_id)


def released_sessions(conn: Connection) -> set[int]:
    return {row["session"] for row in _all(conn, "SELECT session FROM releases")}


def set_released(conn: Connection, session: int, released: bool) -> None:
    sql = (
        "INSERT INTO releases (session) VALUES (:s) ON CONFLICT (session) DO NOTHING"
        if released
        else "DELETE FROM releases WHERE session = :s"
    )
    conn.execute(text(sql), {"s": session})


def last_username_number(conn: Connection, prefix: str) -> int:
    sql = "SELECT max(substring(username FROM :pattern)::int) AS n FROM users"
    row = _one(conn, sql, pattern=f"^{prefix}([0-9]+)$")
    return int(row["n"] or 0) if row else 0


def set_disabled(conn: Connection, user_id: int, disabled: bool) -> None:
    conn.execute(text("UPDATE users SET disabled = :d WHERE id = :i"), {"d": disabled, "i": user_id})


def set_password(conn: Connection, user_id: int, password_hash: str) -> str | None:
    sql = "UPDATE users SET password_hash = :p WHERE id = :i RETURNING username"
    row = _one(conn, sql, p=password_hash, i=user_id)
    return str(row["username"]) if row else None


def insert_session(conn: Connection, token_hash: str, user_id: int, csrf: str, hours: int) -> None:
    sql = (
        "INSERT INTO sessions (token_hash, user_id, csrf, expires_at) "
        "VALUES (:t, :u, :c, now() + make_interval(hours => :h))"
    )
    conn.execute(text(sql), {"t": token_hash, "u": user_id, "c": csrf, "h": hours})


def session_user(conn: Connection, token_hash: str) -> RowMapping | None:
    sql = (
        "SELECT u.id, u.username, u.role, s.csrf, s.token_hash FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.token_hash = :t AND s.expires_at > now() AND NOT u.disabled"
    )
    return _one(conn, sql, t=token_hash)


def delete_session(conn: Connection, token_hash: str) -> None:
    conn.execute(text("DELETE FROM sessions WHERE token_hash = :t"), {"t": token_hash})


def delete_user_sessions(conn: Connection, user_id: int) -> None:
    conn.execute(text("DELETE FROM sessions WHERE user_id = :u"), {"u": user_id})


def add_audit(conn: Connection, kind: str, username: str, address: str = "") -> None:
    sql = "INSERT INTO audit_events (kind, username, address) VALUES (:k, :u, :a)"
    conn.execute(text(sql), {"k": kind, "u": username, "a": address})


def recent_events(conn: Connection, kind: str, username: str, minutes: int) -> int:
    sql = (
        "SELECT count(*) AS n FROM audit_events "
        "WHERE kind = :k AND username = :u AND at > now() - make_interval(mins => :m)"
    )
    row = _one(conn, sql, k=kind, u=username, m=minutes)
    return int(row["n"]) if row else 0


def insert_submission(conn: Connection, user_id: int, slug: str, code: str) -> int:
    sql = "INSERT INTO submissions (user_id, exercise_slug, code) VALUES (:u, :s, :c) RETURNING id"
    return int(conn.execute(text(sql), {"u": user_id, "s": slug, "c": code}).scalar_one())


def own_submission(conn: Connection, submission_id: int, user_id: int) -> RowMapping | None:
    sql = (
        "SELECT id, exercise_slug, status, score, survived, output, "
        "(SELECT count(*) FROM submissions q WHERE q.status = 'queued' AND q.id <= s.id) AS position "
        "FROM submissions s WHERE s.id = :i AND s.user_id = :u"
    )
    return _one(conn, sql, i=submission_id, u=user_id)


def active_submission_id(conn: Connection, user_id: int) -> int | None:
    sql = "SELECT id FROM submissions WHERE user_id = :u AND status IN ('queued', 'running')"
    row = _one(conn, sql, u=user_id)
    return int(row["id"]) if row else None


def latest_submission(conn: Connection, user_id: int, slug: str) -> RowMapping | None:
    sql = "SELECT id, code FROM submissions WHERE user_id = :u AND exercise_slug = :s ORDER BY id DESC LIMIT 1"
    return _one(conn, sql, u=user_id, s=slug)


def best_scores(conn: Connection, user_id: int) -> dict[str, int]:
    sql = (
        "SELECT exercise_slug, max(score) AS best FROM submissions "
        "WHERE user_id = :u AND score IS NOT NULL GROUP BY exercise_slug"
    )
    return {row["exercise_slug"]: row["best"] for row in _all(conn, sql, u=user_id)}


def requeue_stale(conn: Connection, older_than_seconds: int, max_attempts: int) -> None:
    """A run whose runner died goes back to the queue, a limited number of times (BE-4)."""
    sql = (
        "UPDATE submissions SET status = CASE WHEN attempts < :max THEN 'queued' ELSE 'failed' END "
        "WHERE status = 'running' AND started_at < now() - make_interval(secs => :s)"
    )
    conn.execute(text(sql), {"max": max_attempts, "s": older_than_seconds})


def claim_submission(conn: Connection) -> RowMapping | None:
    sql = (
        "UPDATE submissions SET status = 'running', started_at = now(), attempts = attempts + 1 WHERE id = ("
        "SELECT id FROM submissions WHERE status = 'queued' ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1"
        ") RETURNING id, exercise_slug, code"
    )
    return _one(conn, sql)


def finish_submission(
    conn: Connection, submission_id: int, status: str, score: int | None, survived: int | None, output: str
) -> None:
    sql = (
        "UPDATE submissions SET status = :st, score = :sc, survived = :sv, output = :o, finished_at = now() "
        "WHERE id = :i AND status = 'running'"
    )
    conn.execute(text(sql), {"st": status, "sc": score, "sv": survived, "o": output, "i": submission_id})

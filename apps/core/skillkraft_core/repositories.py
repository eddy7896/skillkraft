"""The only module that queries the database (ADR-0001)."""

from collections.abc import Sequence
from datetime import date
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
        "SELECT s.id, s.user_id, u.username, s.exercise_slug, s.code, s.source, s.status, s.score, "
        "s.survived, s.output, s.created_at FROM submissions s JOIN users u ON u.id = s.user_id WHERE s.id = :i"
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


def set_disabled(conn: Connection, user_id: int, disabled: bool) -> None:
    conn.execute(text("UPDATE users SET disabled = :d WHERE id = :i"), {"d": disabled, "i": user_id})


def set_password(conn: Connection, user_id: int, password_hash: str) -> None:
    conn.execute(text("UPDATE users SET password_hash = :p WHERE id = :i"), {"p": password_hash, "i": user_id})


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


def insert_submission(
    conn: Connection, user_id: int, slug: str, code: str, evaluation_id: int | None = None, source: str | None = None
) -> int:
    sql = (
        "INSERT INTO submissions (user_id, exercise_slug, code, evaluation_id, source) "
        "VALUES (:u, :s, :c, :e, :src) RETURNING id"
    )
    values = {"u": user_id, "s": slug, "c": code, "e": evaluation_id, "src": source}
    return int(conn.execute(text(sql), values).scalar_one())


def own_submission(conn: Connection, submission_id: int, user_id: int) -> RowMapping | None:
    sql = (
        "SELECT id, exercise_slug, status, score, survived, survivors, output, evaluation_id, "
        "(SELECT count(*) FROM submissions q WHERE q.status = 'queued' AND q.id <= s.id) AS position "
        "FROM submissions s WHERE s.id = :i AND s.user_id = :u"
    )
    return _one(conn, sql, i=submission_id, u=user_id)


def active_submission_id(conn: Connection, user_id: int) -> int | None:
    sql = "SELECT id FROM submissions WHERE user_id = :u AND evaluation_id IS NULL AND status IN ('queued', 'running')"
    row = _one(conn, sql, u=user_id)
    return int(row["id"]) if row else None


def latest_submission(conn: Connection, user_id: int, slug: str) -> RowMapping | None:
    sql = "SELECT id, code FROM submissions WHERE user_id = :u AND exercise_slug = :s ORDER BY id DESC LIMIT 1"
    return _one(conn, sql, u=user_id, s=slug)


def best_scores(conn: Connection, user_id: int) -> dict[str, int]:
    sql = (
        "SELECT exercise_slug, max(score) AS best FROM submissions "
        "WHERE user_id = :u AND score IS NOT NULL AND evaluation_id IS NULL GROUP BY exercise_slug"
    )
    return {row["exercise_slug"]: row["best"] for row in _all(conn, sql, u=user_id)}


def requeue_stale(conn: Connection, older_than_seconds: int, max_attempts: int, pattern: str, exclude: bool) -> None:
    """A run whose runner died goes back to the queue, a limited number of times (BE-4)."""
    sql = (
        "UPDATE submissions SET status = CASE WHEN attempts < :max THEN 'queued' ELSE 'failed' END "
        "WHERE status = 'running' AND started_at < now() - make_interval(secs => :s) "
        "AND (exercise_slug LIKE :p) <> :x"
    )
    conn.execute(text(sql), {"max": max_attempts, "s": older_than_seconds, "p": pattern, "x": exclude})


def claim_submission(conn: Connection, pattern: str, exclude: bool) -> RowMapping | None:
    """The oldest waiting run whose name matches the pattern, or, with exclude, does not."""
    sql = (
        "UPDATE submissions SET status = 'running', started_at = now(), attempts = attempts + 1 WHERE id = ("
        "SELECT id FROM submissions WHERE status = 'queued' AND (exercise_slug LIKE :p) <> :x "
        "ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1"
        ") RETURNING id, exercise_slug, code, source"
    )
    return _one(conn, sql, p=pattern, x=exclude)


def finish_submission(
    conn: Connection, submission_id: int, status: str, score: int | None, survivors: list[int], output: str
) -> None:
    sql = (
        "UPDATE submissions SET status = :st, score = :sc, survived = :sv, survivors = :list, output = :o, "
        "finished_at = now() WHERE id = :i AND status = 'running'"
    )
    survived = None if score is None else len(survivors)
    values = {"st": status, "sc": score, "sv": survived, "list": survivors, "o": output, "i": submission_id}
    conn.execute(text(sql), values)


# The course runs in India, so a day starts at midnight there.
TIME_ZONE = "Asia/Kolkata"


def add_time(conn: Connection, user_id: int, slug: str, stage: str, interval: int) -> None:
    """Credit at most one interval, and never more than the time since this learner's last beat."""
    sql = (
        "WITH last AS (SELECT at FROM beats WHERE user_id = :u FOR UPDATE), "
        "credit AS (SELECT least(:n, "
        "coalesce(floor(extract(epoch FROM now() - (SELECT at FROM last))), :n))::int AS s), "
        "today AS (INSERT INTO daily_time (user_id, day, seconds) "
        "SELECT :u, (now() AT TIME ZONE :tz)::date, s FROM credit ON CONFLICT (user_id, day) "
        "DO UPDATE SET seconds = daily_time.seconds + excluded.seconds, last_at = now()) "
        "INSERT INTO time_spent (user_id, exercise_slug, stage, seconds) SELECT :u, :slug, :stage, s FROM credit "
        "ON CONFLICT (user_id, exercise_slug, stage) DO UPDATE SET seconds = time_spent.seconds + excluded.seconds"
    )
    conn.execute(text(sql), {"u": user_id, "slug": slug, "stage": stage, "n": interval, "tz": TIME_ZONE})
    beat = (
        "INSERT INTO beats (user_id, at, slug, stage) VALUES (:u, now(), :slug, :stage) "
        "ON CONFLICT (user_id) DO UPDATE SET at = now(), slug = excluded.slug, stage = excluded.stage"
    )
    conn.execute(text(beat), {"u": user_id, "slug": slug, "stage": stage})


def last_beats(conn: Connection) -> Sequence[RowMapping]:
    """Where each learner last was on a lesson, and how many minutes ago."""
    sql = "SELECT user_id, slug, stage, floor(extract(epoch FROM now() - at) / 60)::int AS minutes FROM beats"
    return _all(conn, sql)


def raise_hand(conn: Connection, user_id: int, place: str) -> None:
    sql = (
        "INSERT INTO help_requests (user_id, place) VALUES (:u, :p) "
        "ON CONFLICT (user_id) DO UPDATE SET place = excluded.place"
    )
    conn.execute(text(sql), {"u": user_id, "p": place})


def lower_hand(conn: Connection, user_id: int) -> None:
    conn.execute(text("DELETE FROM help_requests WHERE user_id = :u"), {"u": user_id})


def hand_up(conn: Connection, user_id: int) -> bool:
    return _one(conn, "SELECT 1 AS up FROM help_requests WHERE user_id = :u", u=user_id) is not None


def raised_hands(conn: Connection) -> Sequence[RowMapping]:
    sql = "SELECT user_id, place, floor(extract(epoch FROM now() - asked_at) / 60)::int AS minutes FROM help_requests"
    return _all(conn, sql)


def tick_step(conn: Connection, user_id: int, tutorial: str, step: int, done: bool) -> None:
    values = {"u": user_id, "t": tutorial, "s": step}
    if done:
        sql = "INSERT INTO tutorial_steps (user_id, tutorial, step) VALUES (:u, :t, :s) ON CONFLICT DO NOTHING"
    else:
        sql = "DELETE FROM tutorial_steps WHERE user_id = :u AND tutorial = :t AND step = :s"
    conn.execute(text(sql), values)


def ticked_steps(conn: Connection) -> Sequence[RowMapping]:
    return _all(conn, "SELECT user_id, tutorial, step FROM tutorial_steps")


def time_of(conn: Connection, user_id: int) -> Sequence[RowMapping]:
    return _all(conn, "SELECT exercise_slug, stage, seconds FROM time_spent WHERE user_id = :u", u=user_id)


_EVALUATION = (
    "SELECT id, title, minutes, module, modules, slugs, released, started_at, closed_at, "
    "(started_at IS NOT NULL AND closed_at IS NULL AND now() < started_at + make_interval(mins => minutes)) AS open, "
    "greatest(0, floor(extract(epoch FROM started_at + make_interval(mins => minutes) - now())))::int AS seconds_left "
    "FROM evaluations "
)


def evaluations(conn: Connection) -> Sequence[RowMapping]:
    return _all(conn, _EVALUATION + "ORDER BY id DESC LIMIT :n", n=PAGE_SIZE)


def evaluation(conn: Connection, evaluation_id: int) -> RowMapping | None:
    return _one(conn, _EVALUATION + "WHERE id = :i", i=evaluation_id)


def open_evaluation(conn: Connection) -> RowMapping | None:
    sql = (
        _EVALUATION + "WHERE started_at IS NOT NULL AND closed_at IS NULL "
        "AND now() < started_at + make_interval(mins => minutes) ORDER BY id DESC LIMIT 1"
    )
    return _one(conn, sql)


def insert_evaluation(conn: Connection, title: str, minutes: int, modules: list[str], slugs: list[str]) -> None:
    sql = "INSERT INTO evaluations (title, minutes, module, modules, slugs) VALUES (:t, :m, :first, :all, :s)"
    conn.execute(text(sql), {"t": title, "m": minutes, "first": modules[0], "all": modules, "s": slugs})


def start_evaluation(conn: Connection, evaluation_id: int) -> None:
    sql = "UPDATE evaluations SET started_at = now() WHERE id = :i AND started_at IS NULL"
    conn.execute(text(sql), {"i": evaluation_id})


def close_evaluation(conn: Connection, evaluation_id: int) -> None:
    sql = "UPDATE evaluations SET closed_at = now() WHERE id = :i AND closed_at IS NULL"
    conn.execute(text(sql), {"i": evaluation_id})


def release_evaluation(conn: Connection, evaluation_id: int) -> None:
    conn.execute(text("UPDATE evaluations SET released = true WHERE id = :i"), {"i": evaluation_id})


def add_event(conn: Connection, evaluation_id: int, user_id: int, kind: str) -> None:
    sql = "INSERT INTO evaluation_events (evaluation_id, user_id, kind) VALUES (:e, :u, :k)"
    conn.execute(text(sql), {"e": evaluation_id, "u": user_id, "k": kind})


def event_counts(conn: Connection, evaluation_id: int) -> Sequence[RowMapping]:
    sql = "SELECT user_id, kind, count(*) AS n FROM evaluation_events WHERE evaluation_id = :e GROUP BY user_id, kind"
    return _all(conn, sql, e=evaluation_id)


def handed_in(conn: Connection, evaluation_id: int) -> Sequence[RowMapping]:
    """The last thing each learner sent for each exercise; that is what counts."""
    sql = (
        "SELECT DISTINCT ON (user_id, exercise_slug) id, user_id, exercise_slug, status, score "
        "FROM submissions WHERE evaluation_id = :e ORDER BY user_id, exercise_slug, id DESC"
    )
    return _all(conn, sql, e=evaluation_id)


def all_learners(conn: Connection) -> Sequence[RowMapping]:
    sql = "SELECT id, username FROM users WHERE role = 'learner' AND NOT disabled ORDER BY username LIMIT :n"
    return _all(conn, sql, n=200)


def save_answer(
    conn: Connection, user_id: int, module: str, question: int, choice: int, evaluation_id: int | None = None
) -> None:
    sql = (
        "INSERT INTO quiz_answers (user_id, module, question, choice, evaluation_id) VALUES (:u, :m, :q, :c, :e) "
        "ON CONFLICT (user_id, module, question, (coalesce(evaluation_id, 0))) DO UPDATE SET choice = excluded.choice"
    )
    conn.execute(text(sql), {"u": user_id, "m": module, "q": question, "c": choice, "e": evaluation_id})


def practice_answers(conn: Connection, user_ids: Sequence[int]) -> Sequence[RowMapping]:
    sql = (
        "SELECT user_id, module, question, choice FROM quiz_answers WHERE user_id = ANY(:ids) AND evaluation_id IS NULL"
    )
    return _all(conn, sql, ids=list(user_ids))


def evaluation_answers(conn: Connection, evaluation_id: int) -> Sequence[RowMapping]:
    sql = "SELECT user_id, module, question, choice FROM quiz_answers WHERE evaluation_id = :e"
    return _all(conn, sql, e=evaluation_id)


def examples_run(conn: Connection, user_id: int) -> set[str]:
    sql = "SELECT DISTINCT exercise_slug FROM submissions WHERE user_id = :u AND exercise_slug LIKE 'example:%'"
    return {row["exercise_slug"] for row in _all(conn, sql, u=user_id)}


# Everything that happened, from the records the platform already keeps.
_EVENTS = (
    "SELECT u.id AS user_id, a.username, a.at, a.kind, NULL AS slug, NULL::int AS score, NULL::int AS run "
    "FROM audit_events a LEFT JOIN users u ON u.username = a.username "
    "UNION ALL SELECT s.user_id, u.username, s.created_at, "
    "CASE WHEN s.evaluation_id IS NOT NULL THEN 'evaluation_run' WHEN s.source IS NOT NULL THEN 'example' "
    "ELSE 'run' END, s.exercise_slug, s.score, s.id FROM submissions s JOIN users u ON u.id = s.user_id "
    "UNION ALL SELECT e.user_id, u.username, e.at, 'screen_' || e.kind, NULL, NULL, NULL "
    "FROM evaluation_events e JOIN users u ON u.id = e.user_id"
)


def events(conn: Connection, first: date, last: date, username: str, limit: int, offset: int) -> Sequence[RowMapping]:
    """Newest first, for the local days first to last. An empty username means everyone."""
    sql = (
        f"SELECT *, at AT TIME ZONE :tz AS local FROM ({_EVENTS}) AS e "  # noqa: S608 - fixed text, bound values
        "WHERE (at AT TIME ZONE :tz)::date BETWEEN :first AND :last AND (:u = '' OR username = :u) "
        "ORDER BY at DESC LIMIT :n OFFSET :o"
    )
    return _all(conn, sql, tz=TIME_ZONE, first=first, last=last, u=username, n=limit, o=offset)


def today(conn: Connection) -> date:
    found: date = conn.execute(text("SELECT (now() AT TIME ZONE :tz)::date"), {"tz": TIME_ZONE}).scalar_one()
    return found


def daily_time(conn: Connection, first: date, last: date) -> Sequence[RowMapping]:
    sql = "SELECT user_id, day, seconds FROM daily_time WHERE day BETWEEN :first AND :last"
    return _all(conn, sql, first=first, last=last)


def all_learner_names(conn: Connection) -> Sequence[RowMapping]:
    return _all(conn, "SELECT id, username FROM users WHERE role = 'learner' AND NOT disabled ORDER BY username")

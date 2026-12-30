"""What the trainer's pages do. The guard has already checked the role before any of this runs."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping
from sqlalchemy.exc import IntegrityError

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise

MAX_BATCH = 40


class BadUserIds(Exception):
    pass


@dataclass(frozen=True)
class Cell:
    best: int | None
    attempts: int


@dataclass(frozen=True)
class Row:
    id: int
    username: str
    disabled: bool
    cells: list[Cell]


@dataclass(frozen=True)
class Session:
    number: int
    titles: list[str]
    released: bool


def overview(engine: Engine, exercises: dict[str, Exercise], page: int) -> tuple[RowMapping, list[Row], bool]:
    with engine.connect() as conn:
        totals = repo.learner_totals(conn)
        learners = repo.list_learners(conn, page)
        scores = repo.scores_for(conn, [u["id"] for u in learners])
    found = {(s["user_id"], s["exercise_slug"]): Cell(s["best"], s["attempts"]) for s in scores}
    rows = [
        Row(u["id"], u["username"], u["disabled"], [found.get((u["id"], slug), Cell(None, 0)) for slug in exercises])
        for u in learners
    ]
    return totals, rows, len(learners) == repo.PAGE_SIZE


def learner(engine: Engine, user_id: int, page: int) -> tuple[RowMapping, list[RowMapping], bool] | None:
    with engine.connect() as conn:
        user = repo.user_by_id(conn, user_id)
        if user is None:
            return None
        history = list(repo.submissions_of(conn, user_id, page))
    return user, history, len(history) == repo.PAGE_SIZE


def time_spent(engine: Engine, user_id: int, exercises: dict[str, Exercise]) -> list[tuple[str, dict[str, int]]]:
    """Seconds on each step, for every exercise the learner has spent time on."""
    with engine.connect() as conn:
        rows = repo.time_of(conn, user_id)
    found: dict[str, dict[str, int]] = {}
    for row in rows:
        found.setdefault(row["exercise_slug"], {})[row["stage"]] = row["seconds"]
    return [(e.title, found[slug]) for slug, e in exercises.items() if slug in found]


def submission(engine: Engine, submission_id: int) -> RowMapping | None:
    with engine.connect() as conn:
        return repo.any_submission(conn, submission_id)


def sessions(engine: Engine, exercises: dict[str, Exercise]) -> list[Session]:
    with engine.connect() as conn:
        released = repo.released_sessions(conn)
    numbers = sorted({e.session for e in exercises.values()})
    return [Session(n, [e.title for e in exercises.values() if e.session == n], n in released) for n in numbers]


def set_released(engine: Engine, number: int, released: bool) -> None:
    with engine.begin() as conn:
        repo.set_released(conn, number, released)


def users(engine: Engine, page: int, search: str) -> tuple[list[RowMapping], bool]:
    with engine.connect() as conn:
        found = list(repo.list_users(conn, page, search))
    return found, len(found) == repo.PAGE_SIZE


def create_accounts(engine: Engine, count: int | None, names_text: str) -> list[tuple[str, str]]:
    names = [line.strip() for line in names_text.splitlines() if line.strip()]
    if len(names) > MAX_BATCH or not (names or count):
        raise BadUserIds(f"Give a number of accounts, or up to {MAX_BATCH} user IDs.")
    try:
        with engine.begin() as conn:
            return accounts.create_named(conn, names) if names else accounts.create_learners(conn, count or 0)
    except ValueError as error:
        raise BadUserIds(f"No account was created: {error}.") from error
    except IntegrityError as error:
        raise BadUserIds("No account was created: one of those user IDs is already taken.") from error


def reset_password(engine: Engine, user_id: int) -> tuple[str, str] | None:
    with engine.begin() as conn:
        return accounts.reset_password(conn, user_id)


def set_disabled(engine: Engine, user_id: int, disabled: bool) -> None:
    with engine.begin() as conn:
        accounts.set_disabled(conn, user_id, disabled)

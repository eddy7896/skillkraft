"""What the trainer's pages do. The guard has already checked the role before any of this runs."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping
from sqlalchemy.exc import IntegrityError

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise, Module, Upload

MAX_BATCH = 40


class BadUserIds(Exception):
    pass


@dataclass(frozen=True)
class Cell:
    """One learner in one module."""

    answered_right: int
    questions: int
    tasks: list[int | None]
    runs: int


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


def _cell(
    module: Module,
    exercises: dict[str, Exercise],
    uploads: dict[str, Upload],
    scores: dict[str, RowMapping],
    chosen: dict[int, int],
) -> Cell:
    tasks = [u.job for u in uploads.values() if u.module == module.slug]
    tasks += [e.slug for e in exercises.values() if e.module == module.slug]
    best = [scores[slug]["best"] if slug in scores else None for slug in tasks]
    runs = sum(scores[slug]["attempts"] for slug in tasks if slug in scores)
    right = sum(chosen.get(i) == q.answer for i, q in enumerate(module.quiz))
    return Cell(right, len(module.quiz), best, runs)


def overview(
    engine: Engine,
    modules: dict[str, Module],
    exercises: dict[str, Exercise],
    uploads: dict[str, Upload],
    page: int,
) -> tuple[RowMapping, list[Row], bool]:
    with engine.connect() as conn:
        totals = repo.learner_totals(conn)
        learners = repo.list_learners(conn, page)
        ids = [u["id"] for u in learners]
        scores = repo.scores_for(conn, ids)
        answers = repo.practice_answers(conn, ids)
    rows = []
    for u in learners:
        mine = {s["exercise_slug"]: s for s in scores if s["user_id"] == u["id"]}
        cells = []
        for module in modules.values():
            chosen = {
                a["question"]: a["choice"] for a in answers if a["user_id"] == u["id"] and a["module"] == module.slug
            }
            cells.append(_cell(module, exercises, uploads, mine, chosen))
        rows.append(Row(u["id"], u["username"], u["disabled"], cells))
    return totals, rows, len(learners) == repo.PAGE_SIZE


def learner(engine: Engine, user_id: int, page: int) -> tuple[RowMapping, list[RowMapping], bool] | None:
    with engine.connect() as conn:
        user = repo.user_by_id(conn, user_id)
        if user is None:
            return None
        history = list(repo.submissions_of(conn, user_id, page))
    return user, history, len(history) == repo.PAGE_SIZE


def time_spent(engine: Engine, user_id: int, modules: dict[str, Module]) -> list[tuple[str, dict[str, int]]]:
    """Seconds on each step, for every module the learner has spent time on."""
    with engine.connect() as conn:
        rows = repo.time_of(conn, user_id)
    found: dict[str, dict[str, int]] = {}
    for row in rows:
        found.setdefault(row["exercise_slug"], {})[row["stage"]] = row["seconds"]
    return [(m.title, found[slug]) for slug, m in modules.items() if slug in found]


def submission(engine: Engine, submission_id: int) -> RowMapping | None:
    with engine.connect() as conn:
        return repo.any_submission(conn, submission_id)


def sessions(engine: Engine, modules: dict[str, Module]) -> list[Session]:
    with engine.connect() as conn:
        released = repo.released_sessions(conn)
    numbers = sorted({m.session for m in modules.values()})
    return [Session(n, [m.title for m in modules.values() if m.session == n], n in released) for n in numbers]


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


def lower_hand(engine: Engine, user_id: int) -> None:
    with engine.begin() as conn:
        repo.lower_hand(conn, user_id)

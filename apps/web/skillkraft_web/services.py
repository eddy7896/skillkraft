"""What the routes do, between the request and the database."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping
from sqlalchemy.exc import IntegrityError

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise

MAX_CODE_CHARS = 20_000


class AlreadyRunning(Exception):
    pass


class CodeTooLong(Exception):
    pass


@dataclass(frozen=True)
class ExerciseView:
    """Only what a learner may see: no solution, reference test or bugged version."""

    slug: str
    title: str
    session: int
    brief: str
    signature: str
    hint: str
    best: int | None


def view_of(exercise: Exercise, best: int | None) -> ExerciseView:
    return ExerciseView(
        exercise.slug, exercise.title, exercise.session, exercise.brief, exercise.signature, exercise.hint, best
    )


def is_released(engine: Engine, exercise: Exercise) -> bool:
    with engine.connect() as conn:
        return exercise.session in repo.released_sessions(conn)


def progress(engine: Engine, exercises: dict[str, Exercise], user_id: int, see_all: bool) -> list[ExerciseView]:
    with engine.connect() as conn:
        best = repo.best_scores(conn, user_id)
        released = repo.released_sessions(conn)
    return [view_of(e, best.get(e.slug)) for e in exercises.values() if see_all or e.session in released]


def open_exercise(engine: Engine, exercise: Exercise, user_id: int) -> tuple[ExerciseView, str, int | None]:
    with engine.connect() as conn:
        latest = repo.latest_submission(conn, user_id, exercise.slug)
        best = repo.best_scores(conn, user_id).get(exercise.slug)
    code = latest["code"] if latest else exercise.starter_test
    return view_of(exercise, best), code, latest["id"] if latest else None


def submit(engine: Engine, user_id: int, slug: str, code: str) -> int:
    code = code.replace("\r\n", "\n").replace("\x00", "")
    if len(code) > MAX_CODE_CHARS:
        raise CodeTooLong
    try:
        with engine.begin() as conn:
            return repo.insert_submission(conn, user_id, slug, code)
    except IntegrityError as error:
        raise AlreadyRunning from error


def submission(engine: Engine, submission_id: int, user_id: int) -> RowMapping | None:
    with engine.connect() as conn:
        return repo.own_submission(conn, submission_id, user_id)


def active_submission(engine: Engine, user_id: int) -> RowMapping | None:
    with engine.connect() as conn:
        found = repo.active_submission_id(conn, user_id)
        return repo.own_submission(conn, found, user_id) if found else None


def sign_in(engine: Engine, username: str, password: str, address: str) -> str | None:
    with engine.begin() as conn:
        return accounts.sign_in(conn, username, password, address)

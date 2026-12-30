"""What the routes do, between the request and the database."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine, RowMapping
from sqlalchemy.exc import IntegrityError

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise, Module

MAX_CODE_CHARS = 20_000


class AlreadyRunning(Exception):
    pass


class CodeTooLong(Exception):
    pass


# The browser reports once per interval while the learner is active; the server never credits more.
BEAT_SECONDS = 15


PLAYGROUND_PREFIX = "example:"


@dataclass(frozen=True)
class ExerciseView:
    """Only what a learner may see: no solution, reference test or bugged version."""

    slug: str
    module: str
    title: str
    session: int
    brief: str
    signature: str
    hint: str
    best: int | None


@dataclass(frozen=True)
class ModuleProgress:
    slug: str
    title: str
    session: int
    answered_right: int
    questions: int
    tasks_done: int
    tasks: int


def view_of(e: Exercise, best: int | None) -> ExerciseView:
    return ExerciseView(e.slug, e.module, e.title, e.session, e.brief, e.signature, e.hint, best)


def is_released(engine: Engine, session: int) -> bool:
    with engine.connect() as conn:
        return session in repo.released_sessions(conn)


def right_answers(module: Module, chosen: dict[int, int]) -> int:
    return sum(chosen.get(i) == q.answer for i, q in enumerate(module.quiz))


def progress(
    engine: Engine, modules: dict[str, Module], exercises: dict[str, Exercise], user_id: int, see_all: bool
) -> list[ModuleProgress]:
    with engine.connect() as conn:
        best = repo.best_scores(conn, user_id)
        released = repo.released_sessions(conn)
        answers = repo.practice_answers(conn, [user_id])
    rows = []
    for module in modules.values():
        if not (see_all or module.session in released):
            continue
        chosen = {a["question"]: a["choice"] for a in answers if a["module"] == module.slug}
        tasks = [e.slug for e in exercises.values() if e.module == module.slug]
        done = sum(best.get(slug) == 100 for slug in tasks)
        right = right_answers(module, chosen)
        rows.append(
            ModuleProgress(module.slug, module.title, module.session, right, len(module.quiz), done, len(tasks))
        )
    return rows


def practice_of(
    engine: Engine, module: Module, exercises: dict[str, Exercise], user_id: int
) -> tuple[dict[int, int], list[ExerciseView]]:
    with engine.connect() as conn:
        answers = repo.practice_answers(conn, [user_id])
        best = repo.best_scores(conn, user_id)
    chosen = {a["question"]: a["choice"] for a in answers if a["module"] == module.slug}
    return chosen, [view_of(e, best.get(e.slug)) for e in exercises.values() if e.module == module.slug]


def answer(engine: Engine, user_id: int, module: str, question: int, choice: int) -> None:
    with engine.begin() as conn:
        repo.save_answer(conn, user_id, module, question, choice)


def open_exercise(engine: Engine, exercise: Exercise, user_id: int) -> tuple[ExerciseView, str, int | None]:
    with engine.connect() as conn:
        latest = repo.latest_submission(conn, user_id, exercise.slug)
        best = repo.best_scores(conn, user_id).get(exercise.slug)
    code = latest["code"] if latest else exercise.starter_test
    return view_of(exercise, best), code, latest["id"] if latest else None


def _clean(code: str) -> str:
    code = code.replace("\r\n", "\n").replace("\x00", "")
    if len(code) > MAX_CODE_CHARS:
        raise CodeTooLong
    return code


def submit(
    engine: Engine,
    user_id: int,
    slug: str,
    code: str,
    evaluation_id: int | None = None,
    source: str | None = None,
) -> int:
    code = _clean(code)
    source = None if source is None else _clean(source)
    try:
        with engine.begin() as conn:
            return repo.insert_submission(conn, user_id, slug, code, evaluation_id, source)
    except IntegrityError as error:
        raise AlreadyRunning from error


def _view(row: RowMapping, exercises: dict[str, Exercise]) -> dict[str, Any]:
    """What a learner may see of a run. Evaluation runs are sealed: no score, survivors or clues."""
    sealed = row["evaluation_id"] is not None
    hidden: dict[str, Any] = {"score": None, "survived": None, "survivors": []} if sealed else {}
    exercise = exercises.get(row["exercise_slug"])
    notes = exercise.bug_notes if exercise and not sealed else ()
    clues = [notes[i] for i in row["survivors"] if i < len(notes)]
    playground = row["exercise_slug"].startswith(PLAYGROUND_PREFIX)
    return {**row, **hidden, "sealed": sealed, "playground": playground, "clues": clues}


def submission(
    engine: Engine, exercises: dict[str, Exercise], submission_id: int, user_id: int
) -> dict[str, Any] | None:
    with engine.connect() as conn:
        row = repo.own_submission(conn, submission_id, user_id)
    return _view(row, exercises) if row else None


def active_submission(engine: Engine, exercises: dict[str, Exercise], user_id: int) -> dict[str, Any] | None:
    with engine.connect() as conn:
        found = repo.active_submission_id(conn, user_id)
    return submission(engine, exercises, found, user_id) if found else None


def record_time(engine: Engine, user_id: int, slug: str, stage: str) -> None:
    with engine.begin() as conn:
        repo.add_time(conn, user_id, slug, stage, BEAT_SECONDS)


def sign_in(engine: Engine, username: str, password: str, address: str) -> str | None:
    with engine.begin() as conn:
        return accounts.sign_in(conn, username, password, address)

"""What the routes do, between the request and the database."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import Engine, RowMapping
from sqlalchemy.exc import IntegrityError

from skillkraft_core import accounts
from skillkraft_core import repositories as repo
from skillkraft_core.content import UPLOAD_PREFIX, Exercise, Module, Upload
from skillkraft_web.plain import explain_result

MAX_CODE_CHARS = 20_000
# A Postman collection or JMeter plan is bigger than a test file.
MAX_UPLOAD_CHARS = 50_000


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
    href: str = ""


def view_of(e: Exercise, best: int | None) -> ExerciseView:
    return ExerciseView(
        e.slug, e.module, e.title, e.session, e.brief, e.signature, e.hint, best, f"/exercises/{e.slug}"
    )


def is_released(engine: Engine, session: int) -> bool:
    with engine.connect() as conn:
        return session in repo.released_sessions(conn)


def right_answers(module: Module, chosen: dict[int, int]) -> int:
    return sum(chosen.get(i) == q.answer for i, q in enumerate(module.quiz))


def upload_view(u: Upload, session: int, best: int | None) -> ExerciseView:
    return ExerciseView(u.slug, u.module, u.title, session, u.brief, "", u.hint, best, f"/uploads/{u.slug}")


def practice_of(
    engine: Engine, module: Module, exercises: dict[str, Exercise], uploads: dict[str, Upload], user_id: int
) -> tuple[dict[int, int], list[ExerciseView]]:
    with engine.connect() as conn:
        answers = repo.practice_answers(conn, [user_id])
        best = repo.best_scores(conn, user_id)
    chosen = {a["question"]: a["choice"] for a in answers if a["module"] == module.slug}
    tasks = [upload_view(u, module.session, best.get(u.job)) for u in uploads.values() if u.module == module.slug]
    tasks += [view_of(e, best.get(e.slug)) for e in exercises.values() if e.module == module.slug]
    return chosen, tasks


def answer(engine: Engine, user_id: int, module: str, question: int, choice: int) -> None:
    with engine.begin() as conn:
        repo.save_answer(conn, user_id, module, question, choice)


def latest_run(engine: Engine, job: str, user_id: int) -> tuple[str, str, int | None]:
    """(job, what was sent, run id) of the learner's newest run of this task."""
    with engine.connect() as conn:
        latest = repo.latest_submission(conn, user_id, job)
    return (job, latest["code"], latest["id"]) if latest else (job, "", None)


def open_exercise(engine: Engine, exercise: Exercise, user_id: int) -> tuple[ExerciseView, str, int | None]:
    with engine.connect() as conn:
        latest = repo.latest_submission(conn, user_id, exercise.slug)
        best = repo.best_scores(conn, user_id).get(exercise.slug)
    code = latest["code"] if latest else exercise.starter_test
    return view_of(exercise, best), code, latest["id"] if latest else None


def _clean(code: str, limit: int = MAX_CODE_CHARS) -> str:
    code = code.replace("\r\n", "\n").replace("\x00", "")
    if len(code) > limit:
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
    code = _clean(code, MAX_UPLOAD_CHARS if slug.startswith(UPLOAD_PREFIX) else MAX_CODE_CHARS)
    source = None if source is None else _clean(source)
    try:
        with engine.begin() as conn:
            return repo.insert_submission(conn, user_id, slug, code, evaluation_id, source)
    except IntegrityError as error:
        raise AlreadyRunning from error


def _view(row: RowMapping, exercises: dict[str, Any]) -> dict[str, Any]:
    """What a learner may see of a run. Evaluation runs are sealed: no score, survivors or clues."""
    sealed = row["evaluation_id"] is not None
    hidden: dict[str, Any] = {"score": None, "survived": None, "survivors": []} if sealed else {}
    if sealed and row["status"] == "done":
        hidden["output"] = ""  # it would show whether the work passes, and could carry the solution
    exercise = exercises.get(row["exercise_slug"])
    notes = exercise.bug_notes if exercise and not sealed else ()
    clues = [notes[i] for i in row["survivors"] if i < len(notes)]
    playground = row["exercise_slug"].startswith(PLAYGROUND_PREFIX)
    view = {**row, **hidden, "sealed": sealed, "playground": playground, "clues": clues}
    return {**view, "summary": explain_result(view)}


def submission(engine: Engine, exercises: dict[str, Any], submission_id: int, user_id: int) -> dict[str, Any] | None:
    with engine.connect() as conn:
        row = repo.own_submission(conn, submission_id, user_id)
    return _view(row, exercises) if row else None


def active_submission(engine: Engine, exercises: dict[str, Any], user_id: int) -> dict[str, Any] | None:
    with engine.connect() as conn:
        found = repo.active_submission_id(conn, user_id)
    return submission(engine, exercises, found, user_id) if found else None


def record_time(engine: Engine, user_id: int, slug: str, stage: str) -> None:
    with engine.begin() as conn:
        repo.add_time(conn, user_id, slug, stage, BEAT_SECONDS)


def set_hand(engine: Engine, user_id: int, username: str, place: str | None) -> None:
    """Raise the hand at a place, or lower it with None. Raising is kept in the activity log."""
    with engine.begin() as conn:
        if place is None:
            repo.lower_hand(conn, user_id)
            return
        if not repo.hand_up(conn, user_id):
            repo.add_audit(conn, "help", username)
        repo.raise_hand(conn, user_id, place)


def ticked(engine: Engine, user_id: int, tutorial: str) -> set[int]:
    with engine.connect() as conn:
        rows = repo.ticked_steps(conn)
    return {r["step"] for r in rows if r["user_id"] == user_id and r["tutorial"] == tutorial}


def tick(engine: Engine, user_id: int, tutorial: str, step: int, done: bool) -> None:
    with engine.begin() as conn:
        repo.tick_step(conn, user_id, tutorial, step, done)


def sign_in(engine: Engine, username: str, password: str, address: str) -> str | None:
    with engine.begin() as conn:
        return accounts.sign_in(conn, username, password, address)

"""Scoring (ADR-0004) and the queue loop."""

import json
import logging
import threading
import time
from dataclasses import dataclass

from sqlalchemy import Engine

from skillkraft_core import db
from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise, load_evaluations, load_exercises
from skillkraft_core.settings import Settings, from_environment
from skillkraft_runner.sandbox import run_tests

MAX_ATTEMPTS = 3
IDLE_SECONDS = 0.5
ERROR_BACKOFF_SECONDS = 5
log = logging.getLogger("skillkraft.runner")


@dataclass(frozen=True)
class Result:
    score: int
    survivors: list[int]
    output: str

    @property
    def survived(self) -> int:
        return len(self.survivors)


def score_code(exercise: Exercise, test: str, settings: Settings) -> Result:
    """Run on the correct version first; then count the bugged versions the tests catch."""
    correct = run_tests(exercise.solution, test, settings)
    everything = list(range(len(exercise.bugs)))
    if correct.status == "timeout":
        return Result(0, everything, "Your tests took too long and were stopped.\n" + correct.output)
    if correct.status != "passed":
        return Result(0, everything, "Your tests must pass on the correct code first.\n\n" + correct.output)
    survivors = [i for i, bug in enumerate(exercise.bugs) if run_tests(bug, test, settings).status == "passed"]
    caught = len(exercise.bugs) - len(survivors)
    # The output of runs on bugged versions is never kept: it could show their code (E-SCR-2).
    shown = "\n".join(line for line in correct.output.splitlines() if "generated xml file" not in line)
    return Result(caught * 100 // len(exercise.bugs), survivors, shown)


PLAYGROUND = {"passed": "All tests passed.", "failed": "Some tests failed.", "timeout": "Stopped: it took too long."}


def play(source: str, test: str, settings: Settings) -> str:
    """A playground run: the learner's own code and test. Nothing is scored."""
    outcome = run_tests(source, test, settings)
    shown = "\n".join(line for line in outcome.output.splitlines() if "generated xml file" not in line)
    return f"{PLAYGROUND[outcome.status]}\n\n{shown}"


def _requeue_after(settings: Settings, bug_count: int) -> int:
    return settings.run_timeout_seconds * (bug_count + 1) + 60


def process_one(engine: Engine, exercises: dict[str, Exercise], settings: Settings) -> bool:
    """Take one job. Return False when the queue is empty."""
    longest = max(len(e.bugs) for e in exercises.values())
    with engine.begin() as conn:
        repo.requeue_stale(conn, _requeue_after(settings, longest), MAX_ATTEMPTS)
        job = repo.claim_submission(conn)
    if job is None:
        return False
    status, score, survivors = "done", None, []
    try:
        if job["source"] is not None:
            output = play(job["source"], job["code"], settings)
        else:
            result = score_code(exercises[job["exercise_slug"]], job["code"], settings)
            score, survivors, output = result.score, result.survivors, result.output
    except Exception:
        log.exception(json.dumps({"event": "run_failed", "submission": job["id"]}))
        status, score, survivors = "failed", None, []
        output = "The platform could not run your tests. Please run them again and tell your trainer."
    with engine.begin() as conn:
        repo.finish_submission(conn, job["id"], status, score, survivors, output)
    log.info(json.dumps({"event": "run_finished", "submission": job["id"], "status": status}))
    return True


def _loop(engine: Engine, exercises: dict[str, Exercise], settings: Settings) -> None:
    while True:
        try:
            if not process_one(engine, exercises, settings):
                time.sleep(IDLE_SECONDS)
        except Exception:
            log.exception(json.dumps({"event": "queue_error"}))
            time.sleep(ERROR_BACKOFF_SECONDS)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    settings = from_environment()
    exercises = {**load_exercises(settings.content_dir), **load_evaluations(settings.content_dir)}
    engine = db.make_engine(settings.database_url)
    for _ in range(settings.run_cap):
        threading.Thread(target=_loop, args=(engine, exercises, settings), daemon=True).start()
    threading.Event().wait()


if __name__ == "__main__":
    main()

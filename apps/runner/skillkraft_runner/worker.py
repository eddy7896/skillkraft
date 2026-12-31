"""Scoring (ADR-0004) and the queue loop."""

import json
import logging
import threading
import time
from dataclasses import dataclass

from sqlalchemy import Engine

from skillkraft_core import db
from skillkraft_core import repositories as repo
from skillkraft_core.content import (
    APP_FILES,
    UPLOAD_PREFIX,
    Exercise,
    Upload,
    load_evaluation_uploads,
    load_evaluations,
    load_exercises,
    load_uploads,
)
from skillkraft_core.settings import Settings, from_environment
from skillkraft_runner.sandbox import run_tests, run_tool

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


def score_upload(task: Upload, work: str, settings: Settings) -> Result:
    """The same rule as for code: pass on the correct app, then count the faulty apps that are caught."""
    app = {name: (settings.practice_app_dir / name).read_text() for name in APP_FILES}
    everything = list(range(len(task.mutants)))
    correct = run_tool(task.tool, app, work, task.min_samples, settings)
    if correct.status == "timeout":
        return Result(0, everything, "The run took too long and was stopped.\n" + correct.output)
    if correct.status != "passed":
        return Result(0, everything, "Your work must pass against the correct app first.\n\n" + correct.output)
    survivors = []
    for index, mutant in enumerate(task.mutants):
        if app[mutant.file].count(mutant.old) != 1:
            raise RuntimeError(f"{task.slug}: fault {index} no longer fits the practice app")
        faulty = {**app, mutant.file: app[mutant.file].replace(mutant.old, mutant.new)}
        if run_tool(task.tool, faulty, work, task.min_samples, settings).status == "passed":
            survivors.append(index)
    caught = len(task.mutants) - len(survivors)
    return Result(caught * 100 // len(task.mutants), survivors, correct.output)


Jobs = dict[str, Exercise] | dict[str, Upload]


def load_jobs(settings: Settings) -> Jobs:
    """What this runner can score, by the name a run is queued under."""
    if settings.runner_kind == "python":
        return {**load_exercises(settings.content_dir), **load_evaluations(settings.content_dir)}
    uploads = [*load_uploads(settings.content_dir).values(), *load_evaluation_uploads(settings.content_dir).values()]
    return {u.job: u for u in uploads if u.tool == settings.runner_kind}


def process_one(engine: Engine, exercises: Jobs, settings: Settings) -> bool:
    """Take one job of this runner's kind. Return False when there is none."""
    python = settings.runner_kind == "python"
    pattern = f"{UPLOAD_PREFIX}%" if python else f"{UPLOAD_PREFIX}{settings.runner_kind}:%"
    if python:
        longest = max(len(e.bugs) for e in exercises.values() if isinstance(e, Exercise))
        stale_after = settings.run_timeout_seconds * (longest + 1) + 60
    else:
        longest = max(len(u.mutants) for u in exercises.values() if isinstance(u, Upload))
        stale_after = settings.tool_timeout_seconds * (longest + 1) + 60
    with engine.begin() as conn:
        repo.requeue_stale(conn, stale_after, MAX_ATTEMPTS, pattern, exclude=python)
        job = repo.claim_submission(conn, pattern, exclude=python)
    if job is None:
        return False
    status, score, survivors = "done", None, []
    try:
        if job["source"] is not None:
            output = play(job["source"], job["code"], settings)
        else:
            item = exercises[job["exercise_slug"]]
            if isinstance(item, Upload):
                result = score_upload(item, job["code"], settings)
            else:
                result = score_code(item, job["code"], settings)
            score, survivors, output = result.score, result.survivors, result.output
    except Exception:
        log.exception(json.dumps({"event": "run_failed", "submission": job["id"]}))
        status, score, survivors = "failed", None, []
        output = "The platform could not run your tests. Please run them again and tell your trainer."
    with engine.begin() as conn:
        repo.finish_submission(conn, job["id"], status, score, survivors, output)
    log.info(json.dumps({"event": "run_finished", "submission": job["id"], "status": status}))
    return True


def _loop(engine: Engine, exercises: Jobs, settings: Settings) -> None:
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
    exercises = load_jobs(settings)
    engine = db.make_engine(settings.database_url)
    for _ in range(settings.run_cap):
        threading.Thread(target=_loop, args=(engine, exercises, settings), daemon=True).start()
    threading.Event().wait()


if __name__ == "__main__":
    main()

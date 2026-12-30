"""Official evaluations: run by the trainer, sealed from learners until released."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping

from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise, Module

# Rule breaks. "joined" is also recorded, to show who has started.
BREAKS = ("hidden", "blur", "fullscreen", "paste", "copy")


class NotOpen(Exception):
    pass


@dataclass(frozen=True)
class Task:
    slug: str
    title: str
    brief: str
    signature: str
    code: str
    sent: int | None


@dataclass(frozen=True)
class Watched:
    username: str
    joined: bool
    breaks: dict[str, int]
    total: int
    work: list[RowMapping | None]
    answered: int
    right: int
    score: int


def total_score(module: Module, chosen: dict[int, int], task_scores: list[int]) -> tuple[int, int]:
    """(right answers, percentage). Each multiple-choice question and each task is worth the same."""
    right = sum(chosen.get(i) == q.answer for i, q in enumerate(module.exam))
    return right, (right * 100 + sum(task_scores)) // (len(module.exam) + len(task_scores))


def chosen_answers(engine: Engine, evaluation_id: int, user_id: int) -> dict[int, int]:
    with engine.connect() as conn:
        rows = repo.evaluation_answers(conn, evaluation_id)
    return {r["question"]: r["choice"] for r in rows if r["user_id"] == user_id}


def answer(engine: Engine, modules: dict[str, Module], user_id: int, question: int, choice: int) -> None:
    with engine.begin() as conn:
        evaluation = repo.open_evaluation(conn)
        if evaluation is None:
            raise NotOpen
        if not 0 <= question < len(modules[evaluation["module"]].exam):
            raise NotOpen
        repo.save_answer(conn, user_id, evaluation["module"], question, choice, evaluation["id"])


def current(engine: Engine) -> RowMapping | None:
    with engine.connect() as conn:
        return repo.open_evaluation(conn)


def tasks(engine: Engine, evaluation: RowMapping, unseen: dict[str, Exercise], user_id: int) -> list[Task]:
    found = []
    with engine.connect() as conn:
        sent = {r["exercise_slug"]: r["id"] for r in repo.handed_in(conn, evaluation["id"]) if r["user_id"] == user_id}
        for slug in evaluation["slugs"]:
            exercise = unseen[slug]
            latest = repo.latest_submission(conn, user_id, slug) if slug in sent else None
            code = latest["code"] if latest else exercise.starter_test
            found.append(Task(slug, exercise.title, exercise.brief, exercise.signature, code, sent.get(slug)))
    return found


def released_results(engine: Engine, modules: dict[str, Module], user_id: int) -> list[tuple[str, str, int]]:
    """(module, title, score) for each released evaluation, newest first."""
    results = []
    with engine.connect() as conn:
        for item in repo.evaluations(conn):
            if not item["released"] or item["open"] or item["module"] not in modules:
                continue
            sent = {r["exercise_slug"]: r for r in repo.handed_in(conn, item["id"]) if r["user_id"] == user_id}
            answers = repo.evaluation_answers(conn, item["id"])
            chosen = {r["question"]: r["choice"] for r in answers if r["user_id"] == user_id}
            scores = [(sent[slug]["score"] or 0) if slug in sent else 0 for slug in item["slugs"]]
            results.append((item["module"], item["title"], total_score(modules[item["module"]], chosen, scores)[1]))
    return results


def record(engine: Engine, user_id: int, kind: str) -> None:
    with engine.begin() as conn:
        evaluation = repo.open_evaluation(conn)
        if evaluation is None:
            raise NotOpen
        repo.add_event(conn, evaluation["id"], user_id, kind)


def listing(engine: Engine) -> list[RowMapping]:
    with engine.connect() as conn:
        return list(repo.evaluations(conn))


def create(engine: Engine, title: str, minutes: int, module: str, slugs: list[str]) -> None:
    with engine.begin() as conn:
        repo.insert_evaluation(conn, title, minutes, module, slugs)


def change(engine: Engine, evaluation_id: int, action: str) -> bool:
    """Start, close or release. Only one evaluation can be open at a time."""
    with engine.begin() as conn:
        if repo.evaluation(conn, evaluation_id) is None:
            return False
        if action == "start" and repo.open_evaluation(conn) is None:
            repo.start_evaluation(conn, evaluation_id)
        elif action == "close":
            repo.close_evaluation(conn, evaluation_id)
        elif action == "release":
            repo.release_evaluation(conn, evaluation_id)
    return True


def watch(engine: Engine, modules: dict[str, Module], evaluation_id: int) -> tuple[RowMapping, list[Watched]] | None:
    with engine.connect() as conn:
        evaluation = repo.evaluation(conn, evaluation_id)
        if evaluation is None:
            return None
        learners = repo.all_learners(conn)
        counts = repo.event_counts(conn, evaluation_id)
        work = {(r["user_id"], r["exercise_slug"]): r for r in repo.handed_in(conn, evaluation_id)}
        answers = repo.evaluation_answers(conn, evaluation_id)
    events: dict[int, dict[str, int]] = {}
    for row in counts:
        events.setdefault(row["user_id"], {})[row["kind"]] = row["n"]
    rows = []
    for person in learners:
        seen = events.get(person["id"], {})
        breaks = {kind: seen[kind] for kind in BREAKS if kind in seen}
        sent = [work.get((person["id"], slug)) for slug in evaluation["slugs"]]
        chosen = {r["question"]: r["choice"] for r in answers if r["user_id"] == person["id"]}
        scores = [(item["score"] or 0) if item else 0 for item in sent]
        right, score = total_score(modules[evaluation["module"]], chosen, scores)
        watched = Watched(person["username"], bool(seen), breaks, sum(breaks.values()), sent, len(chosen), right, score)
        rows.append(watched)
    return evaluation, rows

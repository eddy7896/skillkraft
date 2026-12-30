"""Official evaluations: run by the trainer, sealed from learners until released."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping

from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise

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
    score: int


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


def released_results(engine: Engine, unseen: dict[str, Exercise], user_id: int) -> list[tuple[str, int]]:
    """The learner's score for each released evaluation: the average over its exercises."""
    results = []
    with engine.connect() as conn:
        for item in repo.evaluations(conn):
            if item["released"] and not item["open"]:
                mine = [r for r in repo.handed_in(conn, item["id"]) if r["user_id"] == user_id]
                results.append((item["title"], sum(r["score"] or 0 for r in mine) // len(item["slugs"])))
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


def create(engine: Engine, title: str, minutes: int, slugs: list[str]) -> None:
    with engine.begin() as conn:
        repo.insert_evaluation(conn, title, minutes, slugs)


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


def watch(engine: Engine, evaluation_id: int) -> tuple[RowMapping, list[Watched]] | None:
    with engine.connect() as conn:
        evaluation = repo.evaluation(conn, evaluation_id)
        if evaluation is None:
            return None
        learners = repo.all_learners(conn)
        counts = repo.event_counts(conn, evaluation_id)
        work = {(r["user_id"], r["exercise_slug"]): r for r in repo.handed_in(conn, evaluation_id)}
    events: dict[int, dict[str, int]] = {}
    for row in counts:
        events.setdefault(row["user_id"], {})[row["kind"]] = row["n"]
    rows = []
    for person in learners:
        seen = events.get(person["id"], {})
        breaks = {kind: seen[kind] for kind in BREAKS if kind in seen}
        sent = [work.get((person["id"], slug)) for slug in evaluation["slugs"]]
        score = sum((item["score"] or 0) if item else 0 for item in sent) // len(sent)
        rows.append(Watched(person["username"], bool(seen), breaks, sum(breaks.values()), sent, score))
    return evaluation, rows

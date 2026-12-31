"""The trainer's view of how the class did: what was missed, each learner's scores, and a CSV of them."""

import csv
import io
from dataclasses import dataclass

from sqlalchemy import Connection, Engine, RowMapping

from skillkraft_core import repositories as repo
from skillkraft_core.content import Module, Question
from skillkraft_web.evaluation_service import Papers, paper, total_score


@dataclass(frozen=True)
class Line:
    title: str
    right: int  # learners who got it right, or for a task the average score
    takers: int


@dataclass(frozen=True)
class Sitting:
    """One finished evaluation and the score of each learner who sat it."""

    id: int
    title: str
    scores: dict[str, int]


Sat = tuple[list[tuple[str, int, Question]], list[RowMapping], dict[tuple[int, str], RowMapping], set[int]]


def _sat(conn: Connection, evaluation: RowMapping, modules: dict[str, Module]) -> Sat:
    """(questions, answers, work, user ids who took part)."""
    answers = list(repo.evaluation_answers(conn, evaluation["id"]))
    work = {(r["user_id"], r["exercise_slug"]): r for r in repo.handed_in(conn, evaluation["id"])}
    joined = {r["user_id"] for r in repo.event_counts(conn, evaluation["id"])}
    takers = joined | {r["user_id"] for r in answers} | {user for user, _ in work}
    return paper(modules, evaluation), answers, work, takers


def report(
    engine: Engine, modules: dict[str, Module], papers: Papers, evaluation_id: int
) -> tuple[RowMapping, list[Line], list[Line]] | None:
    """(evaluation, questions most missed first, tasks) or None."""
    with engine.connect() as conn:
        evaluation = repo.evaluation(conn, evaluation_id)
        if evaluation is None:
            return None
        questions, answers, work, takers = _sat(conn, evaluation, modules)
    picked = {(r["user_id"], r["module"], r["question"]): r["choice"] for r in answers}
    lines = [
        Line(q.question, sum(picked.get((user, m, i)) == q.answer for user in takers), len(takers))
        for m, i, q in questions
    ]
    lines.sort(key=lambda line: line.right)
    tasks = []
    for slug in evaluation["slugs"]:
        scores = [(work[(user, slug)]["score"] or 0) if (user, slug) in work else 0 for user in takers]
        tasks.append(Line(papers[slug].title, sum(scores) // max(1, len(scores)), len(takers)))
    return evaluation, lines, tasks


def sittings(engine: Engine, modules: dict[str, Module]) -> tuple[list[str], list[Sitting]]:
    """(learner user IDs, finished evaluations oldest first)."""
    found = []
    with engine.connect() as conn:
        learners = repo.all_learner_names(conn)
        for evaluation in reversed(list(repo.evaluations(conn))):
            if evaluation["started_at"] is None or evaluation["open"]:
                continue
            questions, answers, work, takers = _sat(conn, evaluation, modules)
            scores = {}
            for person in learners:
                if person["id"] not in takers:
                    continue
                picked = {(r["module"], r["question"]): r["choice"] for r in answers if r["user_id"] == person["id"]}
                chosen = {n: picked[(m, i)] for n, (m, i, _) in enumerate(questions) if (m, i) in picked}
                done = [work.get((person["id"], slug)) for slug in evaluation["slugs"]]
                marks = [(row["score"] or 0) if row else 0 for row in done]
                scores[person["username"]] = total_score(questions, chosen, marks)[1]
            found.append(Sitting(evaluation["id"], evaluation["title"], scores))
    return [p["username"] for p in learners], found


def _cell(value: str) -> str:
    """A spreadsheet must not read a title as a formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


def as_csv(learners: list[str], found: list[Sitting]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["learner", "evaluation", "score"])
    for name in learners:
        for sitting in found:
            if name in sitting.scores:
                writer.writerow([_cell(name), _cell(sitting.title), sitting.scores[name]])
    return out.getvalue()

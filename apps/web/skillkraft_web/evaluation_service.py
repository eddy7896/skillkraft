"""Official evaluations: run by the trainer, sealed from learners until released."""

from dataclasses import dataclass

from sqlalchemy import Engine, RowMapping

from skillkraft_core import repositories as repo
from skillkraft_core.content import UPLOAD_FILES, UPLOAD_PREFIX, Exercise, Module, Question, Upload

# Rule breaks. "joined" is also recorded, to show who has started.
BREAKS = ("hidden", "blur", "fullscreen", "paste", "copy")


class NotOpen(Exception):
    pass


Papers = dict[str, Exercise | Upload]


@dataclass(frozen=True)
class Task:
    slug: str  # the name its runs are kept under
    name: str  # the name in its web address
    title: str
    brief: str
    signature: str
    code: str
    sent: int | None
    extension: str = ""  # set for tool work, which is uploaded as a file
    hint: str = ""


def uses_tools(evaluation: RowMapping) -> bool:
    """Tool work happens outside the browser, so the screen rules cannot apply (ADR-0020)."""
    return any(slug.startswith(UPLOAD_PREFIX) for slug in evaluation["slugs"])


def paper(modules: dict[str, Module], evaluation: RowMapping) -> list[tuple[str, int, Question]]:
    """Every multiple-choice question of an evaluation, with the module and number its answer is kept under."""
    names = evaluation["modules"] or [evaluation["module"]]
    return [(name, i, q) for name in names if name in modules for i, q in enumerate(modules[name].exam)]


def _chosen(questions: list[tuple[str, int, Question]], rows: list[RowMapping], user_id: int) -> dict[int, int]:
    """One learner's answers by position on the paper."""
    mine = {(r["module"], r["question"]): r["choice"] for r in rows if r["user_id"] == user_id}
    return {n: mine[(m, i)] for n, (m, i, _) in enumerate(questions) if (m, i) in mine}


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


def total_score(
    questions: list[tuple[str, int, Question]], chosen: dict[int, int], task_scores: list[int]
) -> tuple[int, int]:
    """(right answers, percentage). Each multiple-choice question and each task is worth the same."""
    right = sum(chosen.get(n) == q.answer for n, (_, _, q) in enumerate(questions))
    return right, (right * 100 + sum(task_scores)) // max(1, len(questions) + len(task_scores))


def chosen_answers(engine: Engine, modules: dict[str, Module], evaluation: RowMapping, user_id: int) -> dict[int, int]:
    with engine.connect() as conn:
        rows = repo.evaluation_answers(conn, evaluation["id"])
    return _chosen(paper(modules, evaluation), list(rows), user_id)


def answer(engine: Engine, modules: dict[str, Module], user_id: int, question: int, choice: int) -> None:
    with engine.begin() as conn:
        evaluation = repo.open_evaluation(conn)
        if evaluation is None:
            raise NotOpen
        questions = paper(modules, evaluation)
        if not 0 <= question < len(questions):
            raise NotOpen
        module, number, _ = questions[question]
        repo.save_answer(conn, user_id, module, number, choice, evaluation["id"])


def current(engine: Engine) -> RowMapping | None:
    with engine.connect() as conn:
        return repo.open_evaluation(conn)


def tasks(engine: Engine, evaluation: RowMapping, papers: Papers, user_id: int) -> list[Task]:
    found = []
    with engine.connect() as conn:
        sent = {r["exercise_slug"]: r["id"] for r in repo.handed_in(conn, evaluation["id"]) if r["user_id"] == user_id}
        for slug in evaluation["slugs"]:
            item, number = papers[slug], sent.get(slug)
            if isinstance(item, Upload):
                extension = UPLOAD_FILES[item.tool]
                found.append(
                    Task(slug, item.slug, item.title, item.brief, "", "", number, extension=extension, hint=item.hint)
                )
                continue
            latest = repo.latest_submission(conn, user_id, slug) if slug in sent else None
            code = latest["code"] if latest else item.starter_test
            found.append(Task(slug, slug, item.title, item.brief, item.signature, code, number))
    return found


@dataclass(frozen=True)
class Outcome:
    id: int
    module: str  # empty for a mock competition, which belongs to no one module
    title: str
    score: int


def released_results(engine: Engine, modules: dict[str, Module], user_id: int) -> list[Outcome]:
    """Each released evaluation, newest first."""
    results = []
    with engine.connect() as conn:
        for item in repo.evaluations(conn):
            questions = paper(modules, item)
            if not item["released"] or item["open"] or not questions:
                continue
            sent = {r["exercise_slug"]: r for r in repo.handed_in(conn, item["id"]) if r["user_id"] == user_id}
            chosen = _chosen(questions, list(repo.evaluation_answers(conn, item["id"])), user_id)
            scores = [(sent[slug]["score"] or 0) if slug in sent else 0 for slug in item["slugs"]]
            module = "" if len(item["modules"]) > 1 else item["module"]
            results.append(Outcome(item["id"], module, item["title"], total_score(questions, chosen, scores)[1]))
    return results


@dataclass(frozen=True)
class Answered:
    question: str
    picked: str  # empty when not answered
    right: bool
    explanation: str


@dataclass(frozen=True)
class Attempt:
    title: str
    score: int | None
    clues: list[tuple[str, str]]


def feedback(
    engine: Engine, modules: dict[str, Module], papers: Papers, evaluation_id: int, user_id: int
) -> tuple[str, list[Answered], list[Attempt]] | None:
    """What one learner missed, after release, and only if they sat it (ADR-0020)."""
    with engine.connect() as conn:
        evaluation = repo.evaluation(conn, evaluation_id)
        if evaluation is None or not evaluation["released"] or evaluation["open"]:
            return None
        if repo.open_evaluation(conn) is not None:
            return None  # no old papers while another is being sat
        sent = {r["exercise_slug"]: r for r in repo.handed_in(conn, evaluation_id) if r["user_id"] == user_id}
        answers = list(repo.evaluation_answers(conn, evaluation_id))
        joined = any(r["user_id"] == user_id for r in repo.event_counts(conn, evaluation_id))
    questions = paper(modules, evaluation)
    chosen = _chosen(questions, answers, user_id)
    if not (joined or chosen or sent):
        return None
    answered = [
        Answered(q.question, q.options[chosen[n]] if n in chosen else "", chosen.get(n) == q.answer, q.explanation)
        for n, (_, _, q) in enumerate(questions)
    ]
    attempts = []
    for slug in evaluation["slugs"]:
        item, row = papers.get(slug), sent.get(slug)
        if item is None:
            continue
        survivors = (row["survivors"] or []) if row and row["status"] == "done" else []
        clues = [(item.bug_notes[i].clue, item.bug_notes[i].explanation) for i in survivors if i < len(item.bug_notes)]
        attempts.append(Attempt(item.title, row["score"] if row else None, clues))
    return evaluation["title"], answered, attempts


def record(engine: Engine, user_id: int, kind: str) -> None:
    with engine.begin() as conn:
        evaluation = repo.open_evaluation(conn)
        if evaluation is None:
            raise NotOpen
        if kind in BREAKS and uses_tools(evaluation):
            return  # leaving the window is how the tools are used
        repo.add_event(conn, evaluation["id"], user_id, kind)


def listing(engine: Engine) -> list[RowMapping]:
    with engine.connect() as conn:
        return list(repo.evaluations(conn))


def create(engine: Engine, title: str, minutes: int, modules: list[str], slugs: list[str]) -> None:
    with engine.begin() as conn:
        repo.insert_evaluation(conn, title, minutes, modules, slugs)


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
    questions = paper(modules, evaluation)
    rows = []
    for person in learners:
        seen = events.get(person["id"], {})
        breaks = {kind: seen[kind] for kind in BREAKS if kind in seen}
        sent = [work.get((person["id"], slug)) for slug in evaluation["slugs"]]
        chosen = _chosen(questions, list(answers), person["id"])
        scores = [(item["score"] or 0) if item else 0 for item in sent]
        right, score = total_score(questions, chosen, scores)
        watched = Watched(person["username"], bool(seen), breaks, sum(breaks.values()), sent, len(chosen), right, score)
        rows.append(watched)
    rows.sort(key=lambda row: (-row.score, row.username))
    return evaluation, rows

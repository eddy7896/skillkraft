"""Where a learner is: in each module, in each session of the course, and what to do next."""

from dataclasses import dataclass

from sqlalchemy import Engine

from skillkraft_core import repositories as repo
from skillkraft_core.content import Exercise, Module, Upload
from skillkraft_web.evaluation_service import Outcome
from skillkraft_web.services import PLAYGROUND_PREFIX, ExerciseView, right_answers


@dataclass(frozen=True)
class Card:
    number: int
    slug: str
    title: str
    session: int
    locked: bool
    learn_done: int
    learn_total: int
    practice_done: int
    practice_total: int
    score: int | None
    lab_total: int
    has_exam: bool

    @property
    def complete(self) -> bool:
        """Laptop-only sessions have nothing to tick off: the trainer checks them."""
        return self.practice_done == self.practice_total


@dataclass(frozen=True)
class Board:
    cards: list[Card]
    heading: str
    action: str
    href: str


# The stages of the course: (name, last session in it, what the learner can do afterwards).
STAGES = (
    ("Foundations", 9, "Write unit tests and test documents."),
    ("API testing", 15, "Test an interface with Postman."),
    ("Web testing", 20, "Drive a browser with Selenium."),
    ("Performance", 24, "Load test an app with JMeter."),
    ("Mobile and challenges", 30, "Test a phone app and take on unseen tasks."),
)
STATES = {"locked": "Locked", "open": "Open", "current": "You are here", "done": "Done"}


@dataclass(frozen=True)
class Stop:
    """One session on the path."""

    session: int
    state: str
    cards: list[Card]

    @property
    def label(self) -> str:
        return STATES[self.state]


@dataclass(frozen=True)
class Stage:
    name: str
    goal: str
    stops: list[Stop]

    @property
    def cards(self) -> list[Card]:
        return [card for stop in self.stops for card in stop.cards]

    @property
    def done(self) -> int:
        return sum(stop.state == "done" for stop in self.stops)


def journey(board: Board) -> list[Stage]:
    """The sessions in order, grouped into stages. Exactly one open session is where the learner is."""
    sessions: dict[int, list[Card]] = {}
    for card in board.cards:
        sessions.setdefault(card.session, []).append(card)
    open_sessions = [n for n, cards in sessions.items() if not all(c.locked for c in cards)]
    # Laptop modules without questions have nothing to tick off, so they never count as done here.
    done = {n for n in open_sessions if all(c.complete and c.practice_total for c in sessions[n])}
    # The same place the "Continue" button leads to; with nothing left to do, the latest open session.
    ahead = [c.session for c in board.cards if board.href.startswith(f"/modules/{c.slug}/")]
    current = ahead[0] if ahead else max(open_sessions, default=0)
    done.discard(current)
    stops = []
    for number, cards in sorted(sessions.items()):
        state = "locked" if number not in open_sessions else "done" if number in done else "open"
        stops.append(Stop(number, "current" if number == current else state, cards))
    stages, first = [], 1
    for name, last, goal in STAGES:
        stages.append(Stage(name, goal, [s for s in stops if first <= s.session <= last]))
        first = last + 1
    return stages


def _last_run_example(module: Module, run: set[str]) -> int:
    """The number (from 1) of the furthest example the learner has run, or 0."""
    names = [f"{PLAYGROUND_PREFIX}{module.slug}:{i}" for i in range(len(module.examples))]
    return max((i + 1 for i, name in enumerate(names) if name in run), default=0)


def _learn_step(module: Module, run: set[str]) -> int:
    last = _last_run_example(module, run)
    total = len(module.concepts) + len(module.examples)
    return min(len(module.concepts) + last + 1, total) if last else 1


def learn_step(engine: Engine, module: Module, user_id: int) -> int:
    with engine.connect() as conn:
        return _learn_step(module, repo.examples_run(conn, user_id))


def practice_step(module: Module, answers: dict[int, int], tasks: list[ExerciseView]) -> int:
    """The first task not yet complete, then the first question not yet right. Labs come before both."""
    if module.labs and not answers and all(task.best is None for task in tasks):
        return 1
    open_tasks = [len(module.labs) + i + 1 for i, task in enumerate(tasks) if task.best != 100]
    wrong = [len(module.labs) + len(tasks) + i + 1 for i, q in enumerate(module.quiz) if answers.get(i) != q.answer]
    return next(iter(open_tasks + wrong), 1)


def build(
    engine: Engine,
    modules: dict[str, Module],
    exercises: dict[str, Exercise],
    uploads: dict[str, Upload],
    user_id: int,
    see_all: bool,
    results: list[Outcome],
) -> Board:
    with engine.connect() as conn:
        released = repo.released_sessions(conn)
        best = repo.best_scores(conn, user_id)
        answers = repo.practice_answers(conn, [user_id])
        run = repo.examples_run(conn, user_id)
    latest: dict[str, int] = {}
    for result in results:
        latest.setdefault(result.module, result.score)
    cards = []
    for number, module in enumerate(modules.values(), 1):
        chosen = {a["question"]: a["choice"] for a in answers if a["module"] == module.slug}
        tasks = [e.slug for e in exercises.values() if e.module == module.slug]
        tasks += [u.job for u in uploads.values() if u.module == module.slug]
        ran = sum(f"{PLAYGROUND_PREFIX}{module.slug}:{i}" in run for i in range(len(module.examples)))
        cards.append(
            Card(
                number=number,
                slug=module.slug,
                title=module.title,
                session=module.session,
                locked=not (see_all or module.session in released),
                learn_done=ran,
                learn_total=len(module.examples),
                practice_done=right_answers(module, chosen) + sum(best.get(slug) == 100 for slug in tasks),
                practice_total=len(module.quiz) + len(tasks),
                score=latest.get(module.slug),
                lab_total=len(module.labs),
                has_exam=bool(module.exam),
            )
        )
    return _next_action(cards, modules, run)


def _next_action(cards: list[Card], modules: dict[str, Module], run: set[str]) -> Board:
    open_cards = [c for c in cards if not c.locked]
    started = any(c.learn_done or c.practice_done for c in open_cards)
    heading = "Continue where you left off" if started else "Start here"
    unfinished = next((c for c in open_cards if not c.complete), None)
    if unfinished is None:
        done = "Everything open is complete" if open_cards else "Nothing is open yet"
        return Board(cards, done, "", "")
    base = f"/modules/{unfinished.slug}"
    read_first = unfinished.learn_total == 0  # a laptop module: start with the reading
    if unfinished.practice_done or (not read_first and unfinished.learn_done == unfinished.learn_total):
        return Board(cards, heading, f"Practise: {unfinished.title}", f"{base}/practise")
    step = _learn_step(modules[unfinished.slug], run)
    return Board(cards, heading, f"Learn: {unfinished.title}", f"{base}/learn?step={step}")

"""The trainer's daily tracking: attendance, time, runs and the activity log."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import Engine, RowMapping

from skillkraft_core import repositories as repo
from skillkraft_core.content import Module, Tutorial

DAYS = 14
LOG_PAGE = 100
MOST_EVENTS = 5000
STAGES = {"learn": "Learn", "practice": "Practise"}
NOW_MINUTES, QUIET_MINUTES, STUCK_RUNS = 2, 10, 3
RUNS = ("run", "example", "evaluation_run")
WORDS = {
    "login": "Signed in",
    "help": "Asked for help",
    "login_failed": "Wrong password",
    "password_reset": "Password was reset",
    "user_created": "Account was created",
    "run": "Sent a run",
    "example": "Ran an example",
    "evaluation_run": "Sent evaluation work",
    "screen_joined": "Joined the evaluation",
    "screen_hidden": "Left the evaluation tab",
    "screen_blur": "Clicked away from the evaluation",
    "screen_fullscreen": "Left full screen",
    "screen_paste": "Pasted during the evaluation",
    "screen_copy": "Copied during the evaluation",
}


def duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} s"
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"


@dataclass(frozen=True)
class Learner:
    """One learner on one day."""

    id: int
    username: str
    seconds: int
    runs: int
    full_marks: int
    first: str
    last: str
    wrong_passwords: int
    days: list[tuple[date, int]]
    now_on: str
    flags: list[str]
    hand: str | None
    steps: int

    @property
    def status(self) -> str:
        if self.seconds or self.runs:
            return "Active"
        return "Signed in" if self.first else "Not seen"

    @property
    def time(self) -> str:
        return duration(self.seconds)


@dataclass(frozen=True)
class Day:
    day: date
    is_today: bool
    learners: list[Learner]

    @property
    def present(self) -> int:
        return sum(x.status != "Not seen" for x in self.learners)

    @property
    def total_time(self) -> str:
        return duration(sum(x.seconds for x in self.learners))

    @property
    def runs(self) -> int:
        return sum(x.runs for x in self.learners)

    @property
    def wrong_passwords(self) -> int:
        return sum(x.wrong_passwords for x in self.learners)


def _stuck(mine: list[RowMapping]) -> bool:
    """The last few scored runs of one task, newest first, all short of full marks."""
    scored = [e for e in mine if e["kind"] == "run" and e["score"] is not None]
    if not scored:
        return False
    same = [e["score"] for e in scored if e["slug"] == scored[0]["slug"]][:STUCK_RUNS]
    return len(same) == STUCK_RUNS and 100 not in same


def day_view(engine: Engine, wanted: date | None, modules: dict[str, Module]) -> Day:
    with engine.connect() as conn:
        now = repo.today(conn)
        day = min(wanted or now, now)
        window = [day - timedelta(days=n) for n in range(DAYS - 1, -1, -1)]
        people = repo.all_learner_names(conn)
        times = {(r["user_id"], r["day"]): r["seconds"] for r in repo.daily_time(conn, window[0], day)}
        events = repo.events(conn, day, day, "", MOST_EVENTS, 0)
        beats = {r["user_id"]: r for r in repo.last_beats(conn)}
        hands = {r["user_id"]: r for r in repo.raised_hands(conn)}
        ticks = Counter(r["user_id"] for r in repo.ticked_steps(conn))
    learners = []
    for person in people:
        mine = [e for e in events if e["user_id"] == person["id"]]
        seen = [e["local"] for e in mine if e["kind"] == "login" or e["kind"] in RUNS]
        now_on, flags, hand = "", [], None
        if day == now:
            beat, asked = beats.get(person["id"]), hands.get(person["id"])
            if asked:
                hand = asked["place"]
                flags.append(f"Asked for help {asked['minutes']} min ago")
            if _stuck(mine):
                flags.append(f"{STUCK_RUNS} runs without full marks")
            if beat and beat["slug"] in modules and beat["minutes"] < NOW_MINUTES:
                now_on = f"{STAGES[beat['stage']]}: {modules[beat['slug']].title}"
            elif beat and seen and beat["minutes"] >= QUIET_MINUTES:
                flags.append(f"No lesson activity for {beat['minutes']} min")
        learners.append(
            Learner(
                id=person["id"],
                username=person["username"],
                seconds=times.get((person["id"], day), 0),
                runs=sum(e["kind"] in RUNS for e in mine),
                full_marks=len({e["slug"] for e in mine if e["score"] == 100}),
                first=f"{min(seen):%H:%M}" if seen else "",
                last=f"{max(seen):%H:%M}" if seen else "",
                wrong_passwords=sum(e["kind"] == "login_failed" for e in mine),
                days=[(d, times.get((person["id"], d), 0)) for d in window],
                now_on=now_on,
                flags=flags,
                hand=hand,
                steps=ticks[person["id"]],
            )
        )
    return Day(day, day == now, learners)


def log(engine: Engine, wanted: date | None, username: str, page: int) -> tuple[date, list[RowMapping], bool]:
    with engine.connect() as conn:
        day = wanted or repo.today(conn)
        rows = list(repo.events(conn, day, day, username, LOG_PAGE + 1, (page - 1) * LOG_PAGE))
    return day, rows[:LOG_PAGE], len(rows) > LOG_PAGE


def history(engine: Engine, user_id: int, username: str) -> tuple[list[tuple[date, str, int]], list[RowMapping]]:
    """The last days of one learner (day, time, runs), newest first, and their recent events."""
    with engine.connect() as conn:
        now = repo.today(conn)
        first = now - timedelta(days=DAYS - 1)
        times = {r["day"]: r["seconds"] for r in repo.daily_time(conn, first, now) if r["user_id"] == user_id}
        events = list(repo.events(conn, first, now, username, MOST_EVENTS, 0))
    days = []
    for n in range(DAYS):
        day = now - timedelta(days=n)
        runs = sum(e["kind"] in RUNS and e["local"].date() == day for e in events)
        days.append((day, duration(times.get(day, 0)), runs))
    return days, events[:30]


def tutorial_progress(engine: Engine, user_id: int, tutorials: dict[str, Tutorial]) -> list[tuple[str, int, int]]:
    """(title, steps ticked, steps) of every tutorial, for one learner."""
    with engine.connect() as conn:
        mine = Counter(r["tutorial"] for r in repo.ticked_steps(conn) if r["user_id"] == user_id)
    return [(t.title, mine[slug], len(t.steps)) for slug, t in tutorials.items()]

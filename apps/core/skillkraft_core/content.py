"""Modules and exercises read from the content folder. Solutions, bugged versions and answers stay on the server."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Note:
    """Shown when a bugged version survives. Never contains code from the solution or the bug."""

    clue: str
    explanation: str


@dataclass(frozen=True)
class Exercise:
    """A test-writing task, scored by the bugged versions it catches."""

    slug: str
    module: str
    order: int
    session: int
    title: str
    brief: str
    signature: str
    hint: str
    starter_test: str
    solution: str
    reference_test: str
    bugs: tuple[str, ...]
    bug_notes: tuple[Note, ...] = ()


def explain_lines(code: str, notes: tuple[str, ...]) -> list[tuple[str, str]]:
    """Pair every non-blank line of code with its note."""
    return list(zip((line for line in code.splitlines() if line.strip()), notes, strict=False))


@dataclass(frozen=True)
class Concept:
    title: str
    text: str
    picture: dict[str, Any] | None = None


@dataclass(frozen=True)
class Example:
    """Shown in full and runnable in the playground, so it is never a graded task."""

    title: str
    note: str
    source: str
    test: str
    source_notes: tuple[str, ...] = ()
    test_notes: tuple[str, ...] = ()

    @property
    def explained(self) -> tuple[tuple[str, list[tuple[str, str]]], ...]:
        """Each file with its lines beside their plain-words notes."""
        return (
            ("solution.py", explain_lines(self.source, self.source_notes)),
            ("test_solution.py", explain_lines(self.test, self.test_notes)),
        )


@dataclass(frozen=True)
class Question:
    question: str
    options: tuple[str, ...]
    answer: int
    explanation: str


@dataclass(frozen=True)
class Lab:
    """A guided task done with tools on the learner's laptop. The trainer checks it."""

    title: str
    goal: str
    steps: tuple[str, ...]
    check: str
    code: str = ""
    code_notes: tuple[str, ...] = ()

    @property
    def explained(self) -> list[tuple[str, str]]:
        return explain_lines(self.code, self.code_notes)


@dataclass(frozen=True)
class Module:
    slug: str
    order: int
    session: int
    title: str
    concepts: tuple[Concept, ...]
    examples: tuple[Example, ...]
    quiz: tuple[Question, ...]
    exam: tuple[Question, ...]
    labs: tuple[Lab, ...] = ()


SYSTEMS = (("windows", "Windows"), ("mac", "Mac"), ("linux", "Linux"))


@dataclass(frozen=True)
class Tool:
    """A guide to one tool of the course, open to every learner from the first day."""

    slug: str
    title: str
    sessions: str
    what: str
    used_for: str
    install: tuple[tuple[str, tuple[dict[str, str], ...]], ...]
    how: tuple[str, ...]
    commands: tuple[dict[str, str], ...]
    practice: tuple[dict[str, str], ...] = ()


def load_tools(content_dir: Path) -> dict[str, Tool]:
    found = {}
    for data in json.loads((content_dir / "tools.json").read_text()):
        data["install"] = tuple((name, tuple(data["install"][key])) for key, name in SYSTEMS)
        data["how"], data["commands"] = tuple(data["how"]), tuple(data["commands"])
        data["practice"] = tuple(data["practice"])
        found[data["slug"]] = Tool(**data)
    return found


@dataclass(frozen=True)
class Tutorial:
    """A guided walk through real tests against a public practice target."""

    slug: str
    tool: str
    title: str
    about: str
    minutes: int
    needs: tuple[str, ...]
    steps: tuple[dict[str, str], ...]
    tasks: tuple[str, ...]


def load_tutorials(content_dir: Path) -> dict[str, Tutorial]:
    found = {}
    for data in json.loads((content_dir / "tutorials.json").read_text()):
        for key in ("needs", "steps", "tasks"):
            data[key] = tuple(data[key])
        found[data["slug"]] = Tutorial(**data)
    return found


def load_projects(content_dir: Path) -> tuple[dict[str, str], ...]:
    """Open-source projects a learner can run on their own computer and test."""
    return tuple(json.loads((content_dir / "projects.json").read_text()))


def _question(data: dict[str, object]) -> Question:
    options = data.pop("options")
    assert isinstance(options, list)  # noqa: S101 - content is checked by tests
    return Question(options=tuple(options), **data)  # type: ignore[arg-type]


def load_modules(content_dir: Path) -> dict[str, Module]:
    found = []
    for path in (content_dir / "modules").glob("*/module.json"):
        data = json.loads(path.read_text())
        found.append(
            Module(
                slug=path.parent.name,
                order=data["order"],
                session=data["session"],
                title=data["title"],
                concepts=tuple(Concept(**c) for c in data["concepts"]),
                examples=tuple(
                    Example(**{**e, "source_notes": tuple(e["source_notes"]), "test_notes": tuple(e["test_notes"])})
                    for e in data["examples"]
                ),
                quiz=tuple(_question(q) for q in data["quiz"]),
                exam=tuple(_question(q) for q in data["exam"]),
                labs=tuple(
                    Lab(**{**lab, "steps": tuple(lab["steps"]), "code_notes": tuple(lab.get("code_notes", ()))})
                    for lab in data.get("labs", ())
                ),
            )
        )
    if not found:
        raise RuntimeError(f"no modules under {content_dir}")
    return {m.slug: m for m in sorted(found, key=lambda m: (m.session, m.order))}


def _load(folder: Path) -> Exercise:
    meta = json.loads((folder / "exercise.json").read_text())
    notes = tuple(Note(**note) for note in meta.pop("bug_notes", ()))
    return Exercise(
        slug=folder.name,
        starter_test=(folder / "starter_test.py").read_text(),
        solution=(folder / "solution.py").read_text(),
        reference_test=(folder / "reference_test.py").read_text(),
        bugs=tuple(path.read_text() for path in sorted((folder / "bugs").glob("*.py"))),
        bug_notes=notes,
        **meta,
    )


def _load_all(folder: Path) -> dict[str, Exercise]:
    found = [_load(path.parent) for path in folder.glob("*/exercise.json")]
    if not found:
        raise RuntimeError(f"no exercises under {folder}")
    return {e.slug: e for e in sorted(found, key=lambda e: (e.session, e.module, e.order, e.slug))}


def load_exercises(content_dir: Path) -> dict[str, Exercise]:
    """Practice tasks."""
    return _load_all(content_dir / "python")


def load_evaluations(content_dir: Path) -> dict[str, Exercise]:
    """Tasks kept for official evaluations; they never appear in practice."""
    return _load_all(content_dir / "evaluation")


UPLOAD_PREFIX = "upload:"
# What each tool's submission is called, and the app files a fault may change.
UPLOAD_FILES = {"newman": "json", "selenium": "py", "jmeter": "jmx"}
APP_FILES = ("app.py", "cloud.py", "index.html", "cloud.html")


@dataclass(frozen=True)
class Mutant:
    file: str
    old: str
    new: str


@dataclass(frozen=True)
class Upload:
    """Work made with a tool on the laptop, uploaded and scored by the faults it catches."""

    slug: str
    tool: str
    module: str
    order: int
    title: str
    brief: str
    hint: str
    min_samples: int
    starter: str
    reference: str
    mutants: tuple[Mutant, ...]
    bug_notes: tuple[Note, ...]

    @property
    def job(self) -> str:
        """The name a run is queued under. The tool in it decides which worker takes it."""
        return f"{UPLOAD_PREFIX}{self.tool}:{self.slug}"


def load_evaluation_uploads(content_dir: Path) -> dict[str, Upload]:
    """Tool tasks kept for official evaluations; they never appear in practice."""
    return load_uploads(content_dir, "evaluation-uploads")


def load_uploads(content_dir: Path, folder: str = "uploads") -> dict[str, Upload]:
    found = []
    for path in (content_dir / folder).glob("*/task.json"):
        data = json.loads(path.read_text())
        extension = UPLOAD_FILES[data["tool"]]
        starter = path.parent / f"starter.{extension}"
        bugs = data.pop("bugs")
        found.append(
            Upload(
                slug=path.parent.name,
                starter=starter.read_text() if starter.exists() else "",
                reference=(path.parent / f"reference.{extension}").read_text(),
                mutants=tuple(Mutant(b["file"], b["old"], b["new"]) for b in bugs),
                bug_notes=tuple(Note(b["clue"], b["explanation"]) for b in bugs),
                **data,
            )
        )
    return {u.slug: u for u in sorted(found, key=lambda u: (u.module, u.order, u.slug))}

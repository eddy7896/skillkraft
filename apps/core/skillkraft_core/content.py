"""Modules and exercises read from the content folder. Solutions, bugged versions and answers stay on the server."""

import json
from dataclasses import dataclass
from pathlib import Path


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


@dataclass(frozen=True)
class Concept:
    title: str
    text: str


@dataclass(frozen=True)
class Example:
    """Shown in full and runnable in the playground, so it is never a graded task."""

    title: str
    note: str
    source: str
    test: str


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
                examples=tuple(Example(**e) for e in data["examples"]),
                quiz=tuple(_question(q) for q in data["quiz"]),
                exam=tuple(_question(q) for q in data["exam"]),
                labs=tuple(Lab(**{**lab, "steps": tuple(lab["steps"])}) for lab in data.get("labs", ())),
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

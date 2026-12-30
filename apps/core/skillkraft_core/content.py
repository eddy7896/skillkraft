"""Exercises read from the content folder. Solutions and bugged versions stay on the server."""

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
    slug: str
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
    lesson: tuple[str, ...] = ()
    example: str = ""
    bug_notes: tuple[Note, ...] = ()


def _load(folder: Path) -> Exercise:
    meta = json.loads((folder / "exercise.json").read_text())
    lesson = tuple(meta.pop("lesson", ()))
    notes = tuple(Note(**note) for note in meta.pop("bug_notes", ()))
    return Exercise(
        slug=folder.name,
        starter_test=(folder / "starter_test.py").read_text(),
        solution=(folder / "solution.py").read_text(),
        reference_test=(folder / "reference_test.py").read_text(),
        bugs=tuple(path.read_text() for path in sorted((folder / "bugs").glob("*.py"))),
        lesson=lesson,
        bug_notes=notes,
        **meta,
    )


def _load_all(folder: Path) -> dict[str, Exercise]:
    found = [_load(path.parent) for path in folder.glob("*/exercise.json")]
    if not found:
        raise RuntimeError(f"no exercises under {folder}")
    return {e.slug: e for e in sorted(found, key=lambda e: e.order)}


def load_exercises(content_dir: Path) -> dict[str, Exercise]:
    """Practice exercises."""
    return _load_all(content_dir / "python")


def load_evaluations(content_dir: Path) -> dict[str, Exercise]:
    """Exercises kept for official evaluations; they never appear in practice."""
    return _load_all(content_dir / "evaluation")

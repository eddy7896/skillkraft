"""Exercises read from the content folder. Solutions and bugged versions stay on the server."""

import json
from dataclasses import dataclass
from pathlib import Path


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


def _load(folder: Path) -> Exercise:
    meta = json.loads((folder / "exercise.json").read_text())
    return Exercise(
        slug=folder.name,
        starter_test=(folder / "starter_test.py").read_text(),
        solution=(folder / "solution.py").read_text(),
        reference_test=(folder / "reference_test.py").read_text(),
        bugs=tuple(path.read_text() for path in sorted((folder / "bugs").glob("*.py"))),
        **meta,
    )


def load_exercises(content_dir: Path) -> dict[str, Exercise]:
    found = [_load(path.parent) for path in (content_dir / "python").glob("*/exercise.json")]
    if not found:
        raise RuntimeError(f"no exercises under {content_dir}")
    return {e.slug: e for e in sorted(found, key=lambda e: e.order)}

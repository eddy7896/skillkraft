"""A run result in plain words. Reads only what the learner is already shown, so it can reveal nothing more."""

import re
from typing import Any


def _summary(good: bool, happened: str, expected: str, next_step: str) -> dict[str, Any]:
    return {"good": good, "happened": happened, "expected": expected, "next": next_step}


def _last(pattern: str, output: str) -> re.Match[str] | None:
    found = None
    for found in re.finditer(pattern, output, re.MULTILINE):  # noqa: B007 - the last match is wanted
        pass
    return found


EXPECTED = "Every check in your tests should be true."

# Messages recognised by a word alone: (word, what happened, what to try next).
WORDS = (
    ("took too long", "The run was stopped because it took too long.", "Look for a loop that never ends."),
    (
        "IndentationError",
        "Python could not read the code: the spaces at the start of a line are off.",
        "Lines inside a function start with 4 spaces.",
    ),
    (
        "SyntaxError",
        "Python could not read the code.",
        "Check for a missing bracket, quote or colon near the line shown below.",
    ),
)


def _name_error(found: re.Match[str], _: str) -> dict[str, Any]:
    name = found[1]
    hint = f"Check the spelling of {name}, and that it is imported or given a value before use."
    return _summary(False, f"Python does not know the name {name}.", EXPECTED, hint)


def _import_error(found: re.Match[str], _: str) -> dict[str, Any]:
    hint = "The name after import must match a name in solution.py."
    return _summary(False, f"An import did not work: {found[1]}", EXPECTED, hint)


def _not_raised(found: re.Match[str], _: str) -> dict[str, Any]:
    return _summary(
        False,
        "The code accepted a value without complaining.",
        f"The test expected it to be refused with {found[1]}.",
        "Either the value should be allowed, or the code is missing a check.",
    )


def _not_equal(found: re.Match[str], output: str) -> dict[str, Any]:
    call = _last(r"^E\s+\+\s+where .+? = (.+)$", output)
    source = f" for {call[1]}" if call else ""
    hint = "Decide which one is right: the code or the expected value. Change one thing, then run again."
    return _summary(False, f"The code gave {found[1]}{source}.", f"The test expected {found[2]}.", hint)


def _not_true(found: re.Match[str], _: str) -> dict[str, Any]:
    hint = "Work out the value by hand and compare it with what the test asks for."
    return _summary(False, f"This check was not true: assert {found[1]}", EXPECTED, hint)


# Messages read with a pattern, the most specific first.
PATTERNS = (
    (r"NameError: name '(\w+)' is not defined", _name_error),
    (r"(?:ImportError|ModuleNotFoundError): (.+)$", _import_error),
    (r"DID NOT RAISE (?:<class ')?(?:builtins\.)?(\w+)", _not_raised),
    (r"^E\s+assert (.+?) == (.+)$", _not_equal),
    (r"^E\s+assert (.+)$", _not_true),
)


def _failure(output: str) -> dict[str, Any]:
    """The most useful reading of a run that did not pass."""
    for word, happened, next_step in WORDS:
        if word in output:
            return _summary(False, happened, EXPECTED, next_step)
    for pattern, read in PATTERNS:
        if found := _last(pattern, output):
            return read(found, output)
    if "no tests ran" in output or "collected 0 items" in output:
        hint = "A test is a function whose name starts with test_."
        return _summary(False, "No test was found.", "At least one test should run.", hint)
    hint = "Read the output below from the bottom up: the last lines name the problem."
    return _summary(False, "The run failed.", EXPECTED, hint)


def explain_result(result: dict[str, Any]) -> dict[str, Any] | None:
    """What happened, what was expected and what to try next. None while running or when sealed."""
    if result["status"] != "done" or result["sealed"]:
        return None
    output = result["output"] or ""
    if result["playground"]:
        if output.startswith("All tests passed."):
            return _summary(
                True,
                "All your checks passed.",
                "The code behaved as the tests describe.",
                "Now break the code on purpose and run again. A good test should fail.",
            )
        return _failure(output)
    if "must pass" in output or "took too long" in output:
        found = _failure(output)
        found["next"] += " Your tests must pass on the correct code before they can be scored."
        return found
    if result["score"] == 100:
        return _summary(
            True,
            "Your tests caught every broken version.",
            "Each broken version should fail a test.",
            "Well done. Move on to the next step.",
        )
    return _summary(
        False,
        f"{result['survived']} broken version(s) passed your tests.",
        "Each broken version should fail at least one test.",
        "Read the clues, add a test for one of them and run again.",
    )

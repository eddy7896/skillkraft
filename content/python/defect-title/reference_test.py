from solution import problems

FULL = {"title": "t", "steps": "s", "expected": "e", "actual": "a"}


def test_complete():
    assert problems(FULL) == []


def test_empty():
    assert problems({}) == ["actual", "expected", "steps", "title"]


def test_spaces_are_blank():
    assert problems({**FULL, "steps": "   "}) == ["steps"]


def test_extra_fields():
    assert problems({**FULL, "owner": ""}) == []

import pytest
from solution import priority


@pytest.mark.parametrize("severity, users, expected", [
    ("critical", 1, "P1"), ("major", 100, "P1"), ("major", 99, "P2"),
    ("minor", 100, "P2"), ("minor", 99, "P3")])
def test_priority(severity, users, expected):
    assert priority(severity, users) == expected


def test_unknown():
    with pytest.raises(ValueError):
        priority("tiny", 1)

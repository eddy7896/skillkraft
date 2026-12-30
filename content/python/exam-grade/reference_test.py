import pytest
from solution import grade


def test_case_0():
    assert grade(55) == "pass"


def test_case_1():
    assert grade(85) == "distinction"


def test_case_2():
    assert grade(10) == "fail"


def test_refused_0():
    with pytest.raises(ValueError):
        grade(-10)


def test_refused_1():
    with pytest.raises(ValueError):
        grade(150)

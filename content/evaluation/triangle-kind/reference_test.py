import pytest
from solution import kind


def test_case_0():
    assert kind(3, 3, 3) == "equilateral"


def test_case_1():
    assert kind(3, 3, 4) == "isosceles"


def test_case_2():
    assert kind(4, 3, 3) == "isosceles"


def test_case_3():
    assert kind(3, 4, 3) == "isosceles"


def test_case_4():
    assert kind(3, 4, 5) == "scalene"


def test_refused_0():
    with pytest.raises(ValueError):
        kind(0, 1, 1)


def test_refused_1():
    with pytest.raises(ValueError):
        kind(1, 1, -1)

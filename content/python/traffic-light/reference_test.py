import pytest
from solution import next_light


def test_case_0():
    assert next_light("red") == "green"


def test_case_1():
    assert next_light("green") == "amber"


def test_case_2():
    assert next_light("amber") == "red"


def test_refused_0():
    with pytest.raises(ValueError):
        next_light("blue")

import pytest
from solution import state


def test_case_0():
    assert state(-20) == "ice"


def test_case_1():
    assert state(50) == "water"


def test_case_2():
    assert state(150) == "steam"


def test_refused_0():
    with pytest.raises(ValueError):
        state(-500)

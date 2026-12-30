import pytest
from solution import move


def test_case_0():
    assert move("new", "assign") == "assigned"


def test_case_1():
    assert move("assigned", "solve") == "solved"


def test_case_2():
    assert move("solved", "close") == "closed"


def test_case_3():
    assert move("solved", "reopen") == "assigned"


def test_refused_0():
    with pytest.raises(ValueError):
        move("new", "solve")


def test_refused_1():
    with pytest.raises(ValueError):
        move("closed", "reopen")

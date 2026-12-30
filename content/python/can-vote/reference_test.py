import pytest
from solution import can_vote


def test_case_0():
    assert can_vote(30) == True


def test_case_1():
    assert can_vote(18) == True


def test_case_2():
    assert can_vote(17) == False


def test_case_3():
    assert can_vote(0) == False


def test_case_4():
    assert can_vote(120) == True


def test_refused_0():
    with pytest.raises(ValueError):
        can_vote(-1)


def test_refused_1():
    with pytest.raises(ValueError):
        can_vote(121)

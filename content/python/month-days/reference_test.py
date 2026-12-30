import pytest
from solution import days


def test_case_0():
    assert days(1, False) == 31


def test_case_1():
    assert days(2, False) == 28


def test_case_2():
    assert days(2, True) == 29


def test_case_3():
    assert days(4, False) == 30


def test_case_4():
    assert days(6, False) == 30


def test_case_5():
    assert days(9, False) == 30


def test_case_6():
    assert days(11, False) == 30


def test_case_7():
    assert days(12, False) == 31


def test_refused_0():
    with pytest.raises(ValueError):
        days(0, False)


def test_refused_1():
    with pytest.raises(ValueError):
        days(13, False)

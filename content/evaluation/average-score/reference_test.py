import pytest
from solution import average


def test_case_0():
    assert average([4, 6]) == 5


def test_case_1():
    assert average([5]) == 5


def test_case_2():
    assert average([1, 2]) == 1


def test_case_3():
    assert average([3, 3, 9]) == 5


def test_case_4():
    assert average([]) == 0

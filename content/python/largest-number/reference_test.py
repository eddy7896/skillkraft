import pytest
from solution import largest


def test_case_0():
    assert largest([2, 9, 4]) == 9


def test_case_1():
    assert largest([9, 2]) == 9


def test_case_2():
    assert largest([1, 2, 9]) == 9


def test_case_3():
    assert largest([-5, -2]) == -2


def test_case_4():
    assert largest([]) == None

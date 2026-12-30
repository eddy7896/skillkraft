import pytest
from solution import price


def test_case_0():
    assert price(False, False) == 10


def test_case_1():
    assert price(True, False) == 7


def test_case_2():
    assert price(False, True) == 8


def test_case_3():
    assert price(True, True) == 5

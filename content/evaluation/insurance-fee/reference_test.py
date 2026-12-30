import pytest
from solution import fee


def test_case_0():
    assert fee(False, False) == 100


def test_case_1():
    assert fee(True, False) == 150


def test_case_2():
    assert fee(False, True) == 130


def test_case_3():
    assert fee(True, True) == 180

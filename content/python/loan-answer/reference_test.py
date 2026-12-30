import pytest
from solution import loan


def test_case_0():
    assert loan(True, True) == "approved"


def test_case_1():
    assert loan(True, False) == "review"


def test_case_2():
    assert loan(False, True) == "review"


def test_case_3():
    assert loan(False, False) == "refused"

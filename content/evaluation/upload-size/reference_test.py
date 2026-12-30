import pytest
from solution import allowed


def test_case_0():
    assert allowed(100) == True


def test_case_1():
    assert allowed(0) == False


def test_case_2():
    assert allowed(1) == True


def test_case_3():
    assert allowed(500) == True


def test_case_4():
    assert allowed(501) == False

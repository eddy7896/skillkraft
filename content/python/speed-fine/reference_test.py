import pytest
from solution import fine


def test_case_0():
    assert fine(60) == 100


def test_case_1():
    assert fine(50) == 0


def test_case_2():
    assert fine(51) == 100


def test_case_3():
    assert fine(70) == 100


def test_case_4():
    assert fine(71) == 300

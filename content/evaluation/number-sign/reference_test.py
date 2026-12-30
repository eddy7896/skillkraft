import pytest
from solution import describe


def test_case_0():
    assert describe(0) == "zero"


def test_case_1():
    assert describe(2) == "positive even"


def test_case_2():
    assert describe(4) == "positive even"


def test_case_3():
    assert describe(3) == "positive odd"


def test_case_4():
    assert describe(-4) == "negative even"


def test_case_5():
    assert describe(-3) == "negative odd"

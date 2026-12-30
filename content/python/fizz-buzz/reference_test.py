import pytest
from solution import say


def test_case_0():
    assert say(1) == "1"


def test_case_1():
    assert say(3) == "fizz"


def test_case_2():
    assert say(5) == "buzz"


def test_case_3():
    assert say(15) == "fizzbuzz"


def test_case_4():
    assert say(30) == "fizzbuzz"


def test_case_5():
    assert say(9) == "fizz"

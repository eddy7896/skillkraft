import pytest
from solution import initials


def test_case_0():
    assert initials("ada byron") == "AB"


def test_case_1():
    assert initials("ada") == "A"


def test_case_2():
    assert initials("") == ""


def test_case_3():
    assert initials("a b c") == "ABC"


def test_case_4():
    assert initials("  ada  byron ") == "AB"

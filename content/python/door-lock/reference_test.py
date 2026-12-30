import pytest
from solution import door


def test_case_0():
    assert door("open", "close") == "closed"


def test_case_1():
    assert door("closed", "open") == "open"


def test_case_2():
    assert door("closed", "lock") == "locked"


def test_case_3():
    assert door("locked", "unlock") == "closed"


def test_refused_0():
    with pytest.raises(ValueError):
        door("locked", "open")


def test_refused_1():
    with pytest.raises(ValueError):
        door("open", "lock")

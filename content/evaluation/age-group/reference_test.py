import pytest
from solution import group


def test_case_0():
    assert group(7) == "child"


def test_case_1():
    assert group(15) == "teen"


def test_case_2():
    assert group(40) == "adult"


def test_refused_0():
    with pytest.raises(ValueError):
        group(-5)


def test_refused_1():
    with pytest.raises(ValueError):
        group(200)

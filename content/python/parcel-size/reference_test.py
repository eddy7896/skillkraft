import pytest
from solution import parcel


def test_case_0():
    assert parcel(500) == "small"


def test_case_1():
    assert parcel(9000) == "large"


def test_refused_0():
    with pytest.raises(ValueError):
        parcel(-100)


def test_refused_1():
    with pytest.raises(ValueError):
        parcel(50000)

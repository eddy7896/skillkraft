import pytest
from solution import is_open


@pytest.mark.parametrize("day, hour, result", [(1, 9, True), (5, 16, True), (6, 10, False), (3, 8, False), (3, 17, False), (7, 12, False)])
def test_open(day, hour, result):
    assert is_open(day, hour) is result


@pytest.mark.parametrize("day", [0, 8])
def test_bad_day(day):
    with pytest.raises(ValueError):
        is_open(day, 10)

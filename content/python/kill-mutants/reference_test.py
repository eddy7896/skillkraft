import pytest
from solution import clamp


@pytest.mark.parametrize("value, low, high, result", [(1, 3, 8, 3), (9, 3, 8, 8), (3, 3, 8, 3), (8, 3, 8, 8), (5, 3, 8, 5), (7, 4, 4, 4)])
def test_clamp(value, low, high, result):
    assert clamp(value, low, high) == result


def test_bad_limits():
    with pytest.raises(ValueError):
        clamp(1, 5, 4)

import pytest
from solution import fee


@pytest.mark.parametrize("hours, cost", [(0, 0), (1, 0), (2, 3), (7, 18), (8, 20), (30, 20)])
def test_fee(hours, cost):
    assert fee(hours) == cost


def test_negative():
    with pytest.raises(ValueError):
        fee(-1)

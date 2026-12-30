import pytest
from solution import price


@pytest.mark.parametrize("age, member, cost", [(0, False, 0), (4, True, 0), (5, False, 5), (17, True, 5), (18, False, 10), (18, True, 8)])
def test_price(age, member, cost):
    assert price(age, member) == cost


def test_negative():
    with pytest.raises(ValueError):
        price(-1, False)

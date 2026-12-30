import pytest
from solution import total


@pytest.mark.parametrize("prices, expected", [([], 0), ([99], 99), ([100], 90), ([60, 60], 110), ([0], 0)])
def test_total(prices, expected):
    assert total(prices) == expected


def test_negative():
    with pytest.raises(ValueError):
        total([50, -1])

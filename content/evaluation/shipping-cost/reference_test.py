import pytest
from solution import cost


@pytest.mark.parametrize("weight, express, expected", [(1, False, 4), (2, False, 4), (3, False, 9), (10, False, 9), (11, False, 20), (2, True, 8), (11, True, 40)])
def test_cost(weight, express, expected):
    assert cost(weight, express) == expected


def test_zero():
    with pytest.raises(ValueError):
        cost(0, False)

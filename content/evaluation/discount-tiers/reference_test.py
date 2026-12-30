import pytest
from solution import discount


@pytest.mark.parametrize("total,rate", [(0, 0), (99, 0), (100, 5), (499, 5), (500, 10)])
def test_rates(total, rate):
    assert discount(total) == rate


def test_negative():
    with pytest.raises(ValueError):
        discount(-1)

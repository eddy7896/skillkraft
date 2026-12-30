import pytest
from solution import ticket_price


@pytest.mark.parametrize("age,price", [(6, 5), (30, 10), (80, 7)])
def test_groups(age, price):
    assert ticket_price(age) == price


@pytest.mark.parametrize("age", [-5, 200])
def test_not_allowed(age):
    with pytest.raises(ValueError):
        ticket_price(age)

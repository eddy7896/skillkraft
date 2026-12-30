import pytest
from solution import shipping


@pytest.mark.parametrize(
    "member,amount,cost",
    [(True, 50, 0), (True, 49, 3), (False, 50, 5), (False, 49, 8)],
)
def test_rules(member, amount, cost):
    assert shipping(member, amount) == cost

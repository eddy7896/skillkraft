import pytest
from solution import next_state


@pytest.mark.parametrize(
    "state,action,result",
    [("new", "pay", "paid"), ("paid", "ship", "shipped"), ("new", "cancel", "cancelled"), ("paid", "cancel", "cancelled")],
)
def test_allowed(state, action, result):
    assert next_state(state, action) == result


@pytest.mark.parametrize("state,action", [("new", "ship"), ("shipped", "cancel"), ("cancelled", "pay"), ("paid", "pay")])
def test_refused(state, action):
    with pytest.raises(ValueError):
        next_state(state, action)

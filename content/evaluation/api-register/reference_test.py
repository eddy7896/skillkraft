import pytest
from solution import register


def test_adds():
    users = ["bob"]
    assert register(users, "ana") == 201
    assert users == ["bob", "ana"]


@pytest.mark.parametrize("name, status", [("an", 400), ("BOB", 409), ("Cat", 409)])
def test_refused(name, status):
    users = ["bob", "cAT"]
    assert register(users, name) == status
    assert users == ["bob", "cAT"]

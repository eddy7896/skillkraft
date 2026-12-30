from unittest.mock import Mock

from solution import on_login


def test_ok():
    assert on_login("ana", True, Mock()) == "welcome"

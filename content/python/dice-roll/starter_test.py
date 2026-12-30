from unittest.mock import Mock

from solution import turn


def test_six():
    dice = Mock()
    dice.randint.return_value = 6
    assert turn(dice) == "again"

from unittest.mock import Mock

import pytest
from solution import turn


@pytest.mark.parametrize("number, result", [(1, "skip"), (2, "move 2"), (5, "move 5"), (6, "again")])
def test_turn(number, result):
    dice = Mock()
    dice.randint.return_value = number
    assert turn(dice) == result
    dice.randint.assert_called_once_with(1, 6)

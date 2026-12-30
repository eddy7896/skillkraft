from unittest.mock import Mock

import pytest
from solution import checkout


@pytest.mark.parametrize("answer, expected", [(True, "paid"), (False, "declined")])
def test_pays_once(answer, expected):
    bank = Mock()
    bank.pay.return_value = answer
    assert checkout(10, bank) == expected
    bank.pay.assert_called_once_with(10)


@pytest.mark.parametrize("amount", [0, -3])
def test_nothing_to_pay(amount):
    bank = Mock()
    assert checkout(amount, bank) == "nothing to pay"
    bank.pay.assert_not_called()


def test_smallest_payment():
    bank = Mock()
    bank.pay.return_value = True
    assert checkout(1, bank) == "paid"

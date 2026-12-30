from unittest.mock import Mock

from solution import checkout


def test_paid():
    bank = Mock()
    bank.pay.return_value = True
    assert checkout(10, bank) == "paid"

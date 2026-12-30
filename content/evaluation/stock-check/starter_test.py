from unittest.mock import Mock

from solution import reorder


def test_low():
    stock = Mock()
    stock.count.return_value = 1
    assert reorder("tea", stock, Mock()) is True

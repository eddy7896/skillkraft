from unittest.mock import Mock

import pytest
from solution import reorder


@pytest.mark.parametrize("count, low", [(0, True), (4, True), (5, False), (50, False)])
def test_reorder(count, low):
    stock, supplier = Mock(), Mock()
    stock.count.return_value = count
    assert reorder("tea", stock, supplier) is low
    stock.count.assert_called_once_with("tea")
    if low:
        supplier.order.assert_called_once_with("tea", 20)
    else:
        supplier.order.assert_not_called()

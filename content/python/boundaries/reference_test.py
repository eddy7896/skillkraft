import pytest
from solution import valid_length


@pytest.mark.parametrize("size,expected", [(7, False), (8, True), (20, True), (21, False)])
def test_edges(size, expected):
    assert valid_length("a" * size) is expected

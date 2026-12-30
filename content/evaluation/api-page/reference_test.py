import pytest
from solution import page


@pytest.mark.parametrize("number, size, reply", [
    (1, 2, (200, [1, 2])), (3, 2, (200, [5])), (9, 2, (200, [])), (0, 2, (400, [])), (1, 0, (400, [])), (2, 1, (200, [2]))])
def test_page(number, size, reply):
    assert page([1, 2, 3, 4, 5], number, size) == reply

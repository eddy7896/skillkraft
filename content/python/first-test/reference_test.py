from solution import total


def test_empty():
    assert total([]) == 0


def test_one():
    assert total([5]) == 5


def test_several():
    assert total([2, 3, 10]) == 15


def test_equal_prices():
    assert total([4, 4]) == 8

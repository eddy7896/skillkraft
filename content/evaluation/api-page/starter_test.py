from solution import page


def test_first():
    assert page([1, 2, 3], 1, 2) == (200, [1, 2])

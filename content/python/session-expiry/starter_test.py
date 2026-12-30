from solution import expired


def test_old():
    assert expired(0, 100) is True

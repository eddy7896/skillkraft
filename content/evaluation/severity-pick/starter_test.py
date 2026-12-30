from solution import severity


def test_crash():
    assert severity(True, True, False) == "critical"

from solution import priority


def test_critical():
    assert priority("critical", 500) == "P1"

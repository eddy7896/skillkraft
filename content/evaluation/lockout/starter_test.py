from solution import status


def test_ok():
    assert status(0, True) == "ok"

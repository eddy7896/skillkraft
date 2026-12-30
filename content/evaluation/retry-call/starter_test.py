from solution import fetch


def test_works():
    assert fetch(lambda: 5) == 5

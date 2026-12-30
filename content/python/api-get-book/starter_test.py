from solution import get_book


def test_status():
    assert get_book(1)[0] == 200

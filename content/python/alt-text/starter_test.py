from solution import missing_alt


def test_good():
    assert missing_alt([{"src": "a.png", "alt": "A cat"}]) == []

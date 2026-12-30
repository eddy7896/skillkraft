from solution import count


def test_two():
    assert count("a b") == {"a": 1, "b": 1}

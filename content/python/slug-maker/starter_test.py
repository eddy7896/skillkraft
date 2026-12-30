from solution import slug


def test_two_words():
    assert slug("hello world") == "hello-world"

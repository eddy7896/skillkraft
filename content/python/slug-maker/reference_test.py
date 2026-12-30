import pytest
from solution import slug


def test_case_and_spaces():
    assert slug("  Hello   Big World ") == "hello-big-world"


def test_one_word():
    assert slug("a") == "a"


@pytest.mark.parametrize("title", ["", "   "])
def test_blank(title):
    with pytest.raises(ValueError):
        slug(title)

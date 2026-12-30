import pytest
from solution import total


@pytest.mark.parametrize("text, expected", [("", 0), ("7", 7), (" 1 , 2 ", 3), ("1,2,", 3), ("5,-2", 3), ("10,20,30", 60), ("1, ,2", 3)])
def test_total(text, expected):
    assert total(text) == expected


def test_word():
    with pytest.raises(ValueError):
        total("1,two")

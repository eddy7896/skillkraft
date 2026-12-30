import pytest
from solution import roman


@pytest.mark.parametrize("n, expected", [(1, "I"), (3, "III"), (4, "IV"), (5, "V"), (8, "VIII"), (9, "IX"), (10, "X")])
def test_numerals(n, expected):
    assert roman(n) == expected


@pytest.mark.parametrize("n", [0, 11])
def test_refused(n):
    with pytest.raises(ValueError):
        roman(n)

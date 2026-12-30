import pytest
from solution import mask


@pytest.mark.parametrize("number, result", [("1234 5678 9012 3456", "************3456"), ("123456789012", "********9012")])
def test_mask(number, result):
    assert mask(number) == result


@pytest.mark.parametrize("number", ["12345678901", "12345678901x", ""])
def test_refused(number):
    with pytest.raises(ValueError):
        mask(number)

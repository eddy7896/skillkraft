import pytest
from solution import dotted


@pytest.mark.parametrize("name, expected", [("ada byron king", "A.B.K."), ("  zed ", "Z."), ("Ada Byron", "A.B.")])
def test_dotted(name, expected):
    assert dotted(name) == expected


def test_blank():
    with pytest.raises(ValueError):
        dotted("  ")

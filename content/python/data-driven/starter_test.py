import pytest
from solution import is_leap


@pytest.mark.parametrize("year,expected", [(2024, True)])
def test_leap(year, expected):
    assert is_leap(year) is expected

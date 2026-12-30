import pytest
from solution import is_leap


@pytest.mark.parametrize("year,expected", [(2024, True), (2023, False), (2022, False), (1900, False), (2000, True), (2100, False)])
def test_leap(year, expected):
    assert is_leap(year) is expected

import pytest
from solution import ok


@pytest.mark.parametrize("password, result", [
    ("abcdefgh12", True), ("abcdefg12", False), ("abcdefghij", False), ("xx-ANA-12345", False), ("1abcdefghi", True)])
def test_ok(password, result):
    assert ok(password, "Ana") is result

import pytest
from solution import severity


@pytest.mark.parametrize("c, d, w, expected", [
    (True, False, False, "critical"), (False, True, True, "critical"), (True, False, True, "critical"),
    (False, False, True, "minor"), (False, False, False, "major")])
def test_severity(c, d, w, expected):
    assert severity(c, d, w) == expected

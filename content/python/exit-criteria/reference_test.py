import pytest
from solution import can_stop


@pytest.mark.parametrize("run, total, critical, expected", [
    (95, 100, 0, True), (94, 100, 0, False), (100, 100, 1, False), (0, 0, 0, False), (19, 20, 0, True)])
def test_can_stop(run, total, critical, expected):
    assert can_stop(run, total, critical) is expected

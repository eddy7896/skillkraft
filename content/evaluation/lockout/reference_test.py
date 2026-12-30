import pytest
from solution import status


@pytest.mark.parametrize("failures, good, result", [(0, True, "ok"), (4, True, "ok"), (4, False, "wrong"), (5, True, "locked"), (9, False, "locked")])
def test_status(failures, good, result):
    assert status(failures, good) == result


def test_negative():
    with pytest.raises(ValueError):
        status(-1, True)

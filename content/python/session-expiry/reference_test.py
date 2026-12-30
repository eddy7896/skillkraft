import pytest
from solution import expired


@pytest.mark.parametrize("started, now, result", [(0, 0, False), (100, 130, False), (100, 131, True)])
def test_expired(started, now, result):
    assert expired(started, now) is result


def test_backwards():
    with pytest.raises(ValueError):
        expired(10, 9)

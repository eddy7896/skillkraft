from unittest.mock import Mock

from solution import alert


def test_one_high():
    assert alert([150], Mock()) == 1

from unittest.mock import Mock

from solution import advise


def test_warm():
    sensor = Mock()
    sensor.temperature.return_value = 25
    assert advise(sensor) == "shirt"

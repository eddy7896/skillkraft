from unittest.mock import Mock

import pytest
from solution import advise


@pytest.mark.parametrize("degrees, expected", [(-1, "stay in"), (0, "coat"), (14, "coat"), (15, "shirt")])
def test_advice(degrees, expected):
    sensor = Mock()
    sensor.temperature.return_value = degrees
    assert advise(sensor) == expected

from unittest.mock import Mock

import pytest
from solution import fetch


def test_third_time_works():
    source = Mock(side_effect=[ConnectionError, ConnectionError, "ok"])
    assert fetch(source) == "ok"
    assert source.call_count == 3


def test_gives_up():
    source = Mock(side_effect=ConnectionError)
    with pytest.raises(ConnectionError):
        fetch(source)
    assert source.call_count == 3


def test_first_time():
    source = Mock(return_value=1)
    assert fetch(source) == 1
    assert source.call_count == 1


def test_other_errors_at_once():
    source = Mock(side_effect=[KeyError, "ok"])
    with pytest.raises(KeyError):
        fetch(source)

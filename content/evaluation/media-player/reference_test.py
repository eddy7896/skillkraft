import pytest
from solution import press


def test_case_0():
    assert press("stopped", "play") == "playing"


def test_case_1():
    assert press("paused", "play") == "playing"


def test_case_2():
    assert press("playing", "pause") == "paused"


def test_case_3():
    assert press("playing", "stop") == "stopped"


def test_case_4():
    assert press("paused", "stop") == "stopped"


def test_refused_0():
    with pytest.raises(ValueError):
        press("stopped", "pause")


def test_refused_1():
    with pytest.raises(ValueError):
        press("playing", "play")

import pytest
from solution import grade


@pytest.mark.parametrize("score, letter", [(100, "A"), (80, "A"), (79, "B"), (65, "B"), (64, "C"), (50, "C"), (49, "F"), (0, "F")])
def test_grade(score, letter):
    assert grade(score) == letter


@pytest.mark.parametrize("score", [-1, 101])
def test_outside(score):
    with pytest.raises(ValueError):
        grade(score)

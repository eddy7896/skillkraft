import pytest
from solution import next_id


@pytest.mark.parametrize("ids, expected", [([], "TC-001"), (["TC-009", "TC-002"], "TC-010"), (["TC-099"], "TC-100"), (["TC-001", "TC-005"], "TC-006")])
def test_next(ids, expected):
    assert next_id(ids) == expected

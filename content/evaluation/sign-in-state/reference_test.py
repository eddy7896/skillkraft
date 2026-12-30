import pytest
from solution import sign_in


@pytest.mark.parametrize(
    "failed,verified,result",
    [(0, True, "ok"), (2, True, "ok"), (3, True, "locked"), (4, True, "locked"), (0, False, "verify"), (5, False, "verify")],
)
def test_rules(failed, verified, result):
    assert sign_in(failed, verified) == result

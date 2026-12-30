from unittest.mock import Mock

import pytest
from solution import on_login


@pytest.mark.parametrize("ok, reply, line", [(True, "welcome", "bo: ok"), (False, "try again", "bo: failed")])
def test_login(ok, reply, line):
    log = Mock()
    assert on_login("bo", ok, log) == reply
    log.write.assert_called_once_with(line)

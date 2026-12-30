from unittest.mock import Mock, call

from solution import alert


def test_messages():
    mailer = Mock()
    assert alert([150, 20, 100, 101], mailer) == 2
    assert mailer.send.call_args_list == [call("High: 150"), call("High: 101")]


def test_quiet():
    mailer = Mock()
    assert alert([], mailer) == 0
    mailer.send.assert_not_called()

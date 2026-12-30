from solution import delete


def test_owner():
    assert delete({1: "ana"}, "t-ana", 1) == 204

from solution import Todos


def test_add():
    assert Todos().add("tea")[0] == 201

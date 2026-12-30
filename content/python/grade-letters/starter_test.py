from solution import grade


def test_each_letter():
    assert [grade(90), grade(70), grade(55), grade(10)] == ["A", "B", "C", "F"]

from solution import next_state


def test_pay():
    assert next_state("new", "pay") == "paid"

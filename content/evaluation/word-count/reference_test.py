from solution import count


def test_empty():
    assert count("") == {}


def test_case_punctuation_and_repeats():
    assert count("Tea, tea.  Milk,sugar") == {"tea": 2, "milk": 1, "sugar": 1}

from solution import render


def test_plain():
    assert render("ana", "hi") == "<li><b>ana</b>: hi</li>"

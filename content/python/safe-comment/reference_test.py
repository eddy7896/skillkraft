import pytest
from solution import render


def test_both_values_escaped():
    assert render("<i>", "<script>") == "<li><b>&lt;i&gt;</b>: &lt;script&gt;</li>"


def test_quotes_and_ampersand():
    assert render("a&b", 'say "hi"') == "<li><b>a&amp;b</b>: say &quot;hi&quot;</li>"


@pytest.mark.parametrize("text", ["", "  "])
def test_blank(text):
    with pytest.raises(ValueError):
        render("ana", text)

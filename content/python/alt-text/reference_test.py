from solution import missing_alt


def test_all_kinds():
    images = [{"src": "z.png"}, {"src": "b.png", "alt": "  "}, {"src": "c.png", "decorative": True},
              {"src": "d.png", "alt": "A dog"}, {"src": "a.png", "alt": "", "decorative": False}]
    assert missing_alt(images) == ["z.png", "b.png", "a.png"]


def test_none():
    assert missing_alt([]) == []

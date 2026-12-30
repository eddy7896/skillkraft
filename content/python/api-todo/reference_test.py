from solution import Todos


def test_add_and_list():
    api = Todos()
    assert api.listing() == (200, [])
    assert api.add(" tea ") == (201, {"id": 1, "title": "tea"})
    assert api.add("milk") == (201, {"id": 2, "title": "milk"})
    assert api.listing() == (200, [{"id": 1, "title": "tea"}, {"id": 2, "title": "milk"}])


def test_blank_is_refused():
    api = Todos()
    assert api.add("   ") == (400, {"error": "title required"})
    assert api.listing() == (200, [])

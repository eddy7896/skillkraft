import pytest
from solution import get_book


@pytest.mark.parametrize("book_id, reply", [
    (1, (200, {"id": 1, "title": "Emma"})), (2, (200, {"id": 2, "title": "Dune"})),
    (3, (404, {"error": "not found"})), (0, (400, {"error": "bad id"})), (-1, (400, {"error": "bad id"}))])
def test_get(book_id, reply):
    assert get_book(book_id) == reply

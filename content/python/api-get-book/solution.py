BOOKS = {1: "Emma", 2: "Dune"}


def get_book(book_id):
    if book_id < 1:
        return 400, {"error": "bad id"}
    if book_id not in BOOKS:
        return 404, {"error": "not found"}
    return 200, {"id": book_id, "title": BOOKS[book_id]}

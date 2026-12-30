import pytest
from solution import delete


def test_owner_deletes_only_that_doc():
    docs = {1: "ana", 2: "ana"}
    assert delete(docs, "t-ana", 1) == 204
    assert docs == {2: "ana"}


@pytest.mark.parametrize("token, doc_id, status", [("", 1, 401), ("t-x", 1, 401), ("t-x", 9, 401), ("t-ana", 9, 404), ("t-bo", 1, 403)])
def test_refused(token, doc_id, status):
    docs = {1: "ana"}
    assert delete(docs, token, doc_id) == status
    assert docs == {1: "ana"}

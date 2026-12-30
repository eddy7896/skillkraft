USERS = {"t-ana": "ana", "t-bo": "bo"}


def delete(docs, token, doc_id):
    user = USERS.get(token)
    if user is None:
        return 401
    if doc_id not in docs:
        return 404
    del docs[doc_id]
    return 204

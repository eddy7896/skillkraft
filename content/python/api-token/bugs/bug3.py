USERS = {"t-ana": "ana", "t-bo": "bo"}


def delete(docs, token, doc_id):
    user = USERS.get(token)
    if user is None:
        return 401
    if doc_id not in docs:
        return 404
    if docs[doc_id] != user:
        del docs[doc_id]
        return 403
    del docs[doc_id]
    return 204

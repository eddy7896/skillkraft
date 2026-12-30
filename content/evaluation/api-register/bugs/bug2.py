def register(users, name):
    if len(name) <= 3:
        return 400
    if name.lower() in [user.lower() for user in users]:
        return 409
    users.append(name)
    return 201

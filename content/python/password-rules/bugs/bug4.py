def ok(password, name):
    if len(password) < 10:
        return False
    return name.lower() not in password.lower()

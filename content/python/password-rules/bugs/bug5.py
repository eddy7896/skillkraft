def ok(password, name):
    if len(password) < 10:
        return False
    if not any(char.isdigit() for char in password[-2:]):
        return False
    return name.lower() not in password.lower()

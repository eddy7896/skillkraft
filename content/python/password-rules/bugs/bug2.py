def ok(password, name):
    if len(password) <= 10:
        return False
    if not any(char.isdigit() for char in password):
        return False
    return name.lower() not in password.lower()

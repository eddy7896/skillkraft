def mask(number):
    digits = number.replace(" ", "")
    if len(digits) < 12:
        raise ValueError("not a card number")
    return "*" * (len(digits) - 4) + digits[-4:]

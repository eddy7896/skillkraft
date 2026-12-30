def mask(number):
    digits = number.replace(" ", "")
    if len(digits) < 12 or not digits.isdigit():
        raise ValueError("not a card number")
    return "*" * 8 + digits[-4:]

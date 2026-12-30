def mask(number):
    digits = number
    if len(digits) < 12 or not digits.isdigit():
        raise ValueError("not a card number")
    return "*" * (len(digits) - 4) + digits[-4:]

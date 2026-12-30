def describe(number: int) -> str:
    if number == 0:
        return "zero"
    sign = "positive" if number > 0 else "negative"
    parity = "even" if number % 2 == 0 or number < 0 else "odd"
    return f"{sign} {parity}"

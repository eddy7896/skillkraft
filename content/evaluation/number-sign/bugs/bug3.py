def describe(number: int) -> str:
    if number == 0:
        return "positive even"
    sign = "positive" if number > 0 else "negative"
    parity = "even" if number % 2 == 0 else "odd"
    return f"{sign} {parity}"

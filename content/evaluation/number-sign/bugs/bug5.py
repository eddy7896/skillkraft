def describe(number: int) -> str:
    if number == 0:
        return "zero"
    sign = "positive" if number > 0 else "negative"
    parity = "odd" if number % 2 == 1 and number > 0 else "even"
    return f"{sign} {parity}"

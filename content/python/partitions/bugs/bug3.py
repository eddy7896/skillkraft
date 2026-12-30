def ticket_price(age: int) -> int:
    if age > 120:
        raise ValueError("age out of range")
    if age <= 12:
        return 5
    if age <= 64:
        return 10
    return 7

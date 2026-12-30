def price(student: bool, weekday: bool) -> int:
    cost = 7 if student else 10
    if weekday:
        cost -= 2
    return cost

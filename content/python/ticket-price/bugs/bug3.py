def price(age, member):
    if age < 0:
        raise ValueError("bad age")
    if age < 5:
        return 0
    if age <= 18:
        return 5
    if member:
        return 8
    return 10

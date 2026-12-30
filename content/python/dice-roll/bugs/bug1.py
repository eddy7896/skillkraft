def turn(dice):
    number = dice.randint(0, 6)
    if number == 6:
        return "again"
    if number == 1:
        return "skip"
    return f"move {number}"

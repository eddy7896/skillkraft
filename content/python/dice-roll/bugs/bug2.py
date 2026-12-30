def turn(dice):
    number = dice.randint(1, 6)
    if number >= 5:
        return "again"
    if number == 1:
        return "skip"
    return f"move {number}"

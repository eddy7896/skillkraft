def shipping(member: bool, amount: int) -> int:
    if member and amount >= 50:
        return 0 if amount >= 50 else 3
    return 5 if amount >= 50 else 8

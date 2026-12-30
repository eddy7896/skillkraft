def shipping(member: bool, amount: int) -> int:
    if member:
        return 0 if amount >= 50 else 0
    return 5 if amount >= 50 else 8

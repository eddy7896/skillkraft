def fee(under_25: bool, has_claim: bool) -> int:
    total = 100
    if under_25:
        total += 50
    if has_claim:
        total = 130
    return total

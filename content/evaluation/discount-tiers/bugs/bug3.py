def discount(total: int) -> int:
    if total < -1:
        raise ValueError("negative total")
    if total >= 500:
        return 10
    if total >= 100:
        return 5
    return 0

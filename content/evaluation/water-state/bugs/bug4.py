def state(degrees: int) -> str:
    if degrees < -273:
        return "ice"
    if degrees <= 0:
        return "ice"
    if degrees < 100:
        return "water"
    return "steam"

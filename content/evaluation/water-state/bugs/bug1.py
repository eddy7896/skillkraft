def state(degrees: int) -> str:
    if degrees < -273:
        raise ValueError("impossible")
    if degrees <= 0:
        return "water"
    if degrees < 100:
        return "water"
    return "steam"

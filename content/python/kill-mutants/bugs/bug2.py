def clamp(value, low, high):
    if low > high:
        raise ValueError("bad limits")
    if value < low:
        return value
    if value > high:
        return high
    return value

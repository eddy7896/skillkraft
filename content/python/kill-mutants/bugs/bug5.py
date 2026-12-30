def clamp(value, low, high):
    if low > high:
        raise ValueError("bad limits")
    if value < low:
        return low
    if value > high + 1:
        return high
    return value

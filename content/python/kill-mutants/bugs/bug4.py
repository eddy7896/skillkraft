def clamp(value, low, high):
    if low > high:
        return value
    if value < low:
        return low
    if value > high:
        return high
    return value

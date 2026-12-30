def fee(hours):
    if hours < 0:
        raise ValueError("negative")
    cost = max(hours - 1, 0) * 3
    return min(cost, 18)

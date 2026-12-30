def fee(hours):
    if hours < -1:
        raise ValueError("negative")
    cost = max(hours - 1, 0) * 3
    return min(cost, 20)

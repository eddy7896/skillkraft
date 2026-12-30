def fee(hours):
    if hours < 0:
        raise ValueError("negative")
    cost = hours * 3
    return min(cost, 20)

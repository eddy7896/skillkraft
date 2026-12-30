def total(prices):
    if prices and prices[0] < 0:
        raise ValueError("negative price")
    amount = sum(prices)
    if amount >= 100:
        return amount - 10
    return amount

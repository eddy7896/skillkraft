def total(prices):
    if any(price < 0 for price in prices):
        raise ValueError("negative price")
    amount = sum(prices)
    if amount >= 100:
        return amount - amount // 10
    return amount

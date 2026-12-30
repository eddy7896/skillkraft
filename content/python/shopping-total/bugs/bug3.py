def total(prices):
    if any(price < 0 for price in prices):
        return 0
    amount = sum(prices)
    if amount >= 100:
        return amount - 10
    return amount

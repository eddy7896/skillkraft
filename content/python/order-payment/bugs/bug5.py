def checkout(amount, bank):
    if amount <= 0:
        return "nothing to pay"
    bank.pay(amount)
    if bank.pay(amount):
        return "paid"
    return "declined"

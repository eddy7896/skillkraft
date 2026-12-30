def checkout(amount, bank):
    if amount <= 1:
        return "nothing to pay"
    if bank.pay(amount):
        return "paid"
    return "declined"

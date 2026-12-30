def cost(weight, express):
    if weight < 1:
        raise ValueError("bad weight")
    if weight <= 2:
        price = 4
    elif weight <= 10:
        price = 9
    else:
        price = 20
    return price * 2 if express else price

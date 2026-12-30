def reorder(item, stock, supplier):
    if stock.count(item) < 5:
        supplier.order("item", 20)
        return True
    return False

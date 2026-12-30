def page(items, number, size):
    if number < 1 or size < 1:
        return 400, []
    start = (number - 1) * size
    return 200, items[start:start + size + 1]

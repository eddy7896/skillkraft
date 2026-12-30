def next_id(ids):
    numbers = [int(item.split("-")[1]) for item in ids]
    return f"TC-{(numbers[-1] if numbers else 0) + 1:03d}"

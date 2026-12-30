def next_id(ids):
    numbers = [int(item.split("-")[1]) for item in ids]
    return f"TC-{len(numbers) + 1:03d}"

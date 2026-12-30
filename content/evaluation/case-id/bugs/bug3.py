def next_id(ids):
    numbers = [int(item.split("-")[1]) for item in ids]
    return f"TC-00{max(numbers, default=0) + 1}"

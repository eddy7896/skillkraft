def total(text):
    parts = text.split(",")
    return sum(int(part) for part in parts if part)

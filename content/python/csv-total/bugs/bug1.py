def total(text):
    parts = [part.strip() for part in text.split(",")]
    return sum(int(part) for part in parts if part.isdigit())

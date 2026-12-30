def total(text):
    parts = [part.strip() for part in text.split(",")]
    return sum(int(part) for part in parts[:2] if part)

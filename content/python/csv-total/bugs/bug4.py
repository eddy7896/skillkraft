def total(text):
    parts = [part.strip() for part in text.replace("-", "").split(",")]
    return sum(int(part) for part in parts if part)

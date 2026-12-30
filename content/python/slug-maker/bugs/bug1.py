def slug(title):
    words = title.split()
    if not words:
        raise ValueError("empty title")
    return "-".join(words)

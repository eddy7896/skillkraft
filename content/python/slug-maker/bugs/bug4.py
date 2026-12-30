def slug(title):
    words = title.lower().split()
    if not words:
        raise ValueError("empty title")
    return "-".join(words[:2])

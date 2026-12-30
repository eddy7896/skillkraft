def dotted(name):
    words = name.split()
    if not words:
        raise ValueError("no name")
    return "".join(word[0].upper() + ("." if len(words) > 1 else "") for word in words)

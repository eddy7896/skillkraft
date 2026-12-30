def dotted(name):
    words = name.split()
    if not words:
        raise ValueError("no name")
    return "".join(word[0] + "." for word in words)

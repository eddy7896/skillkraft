def dotted(name):
    words = name.split()
    if not words:
        return ""
    return "".join(word[0].upper() + "." for word in words)

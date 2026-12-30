def count(text):
    found = {}
    for word in text.lower().replace(".", " ").replace(",", " ").split():
        found[word] = 1
    return found

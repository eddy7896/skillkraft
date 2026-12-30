def count(text):
    found = {}
    for word in text.lower().replace(".", " ").replace(",", " ").split(" "):
        found[word] = found.get(word, 0) + 1
    return found

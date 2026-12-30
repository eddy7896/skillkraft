def grade(score):
    if score < -1 or score > 100:
        raise ValueError("bad score")
    if score >= 80:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    return "F"

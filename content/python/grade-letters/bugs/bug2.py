def grade(score):
    if score < 0 or score > 100:
        raise ValueError("bad score")
    if score >= 80:
        return "A"
    if score >= 66:
        return "B"
    if score >= 50:
        return "C"
    return "F"

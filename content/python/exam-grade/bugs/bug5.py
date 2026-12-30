def grade(mark: int) -> str:
    if mark < 0 or mark > 100:
        raise ValueError("mark out of range")
    if mark >= 70:
        return "distinction"
    if mark >= 40:
        return "fail"
    return "fail"

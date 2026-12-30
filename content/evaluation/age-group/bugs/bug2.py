def group(age: int) -> str:
    if age < 0 or age > 120:
        raise ValueError("bad age")
    if age <= 12:
        return "child"
    if age <= 19:
        return "adult"
    return "adult"

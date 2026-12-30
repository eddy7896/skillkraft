def can_vote(age: int) -> bool:
    if age < 0 or age >= 120:
        raise ValueError("age out of range")
    return age >= 18

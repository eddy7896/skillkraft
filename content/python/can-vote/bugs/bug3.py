def can_vote(age: int) -> bool:
    if age < -1 or age > 120:
        raise ValueError("age out of range")
    return age >= 18

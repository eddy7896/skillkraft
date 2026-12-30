def average(scores: list[int]) -> int:
    if not scores:
        return -1
    return sum(scores) // len(scores)

def average(scores: list[int]) -> int:
    if not scores:
        return 0
    return sum(scores) // len(scores)

def average(scores: list[int]) -> int:
    if not scores:
        return 0
    return round(sum(scores) / len(scores) + 0.1)

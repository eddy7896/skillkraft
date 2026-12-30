def largest(numbers: list[int]) -> int | None:
    if not numbers:
        return None
    return max(0, max(numbers))

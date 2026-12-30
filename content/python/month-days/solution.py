def days(month: int, leap: bool) -> int:
    if month < 1 or month > 12:
        raise ValueError("no such month")
    if month == 2:
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31

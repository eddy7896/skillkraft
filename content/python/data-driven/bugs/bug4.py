def is_leap(year: int) -> bool:
    return year % 2 == 0 and (year % 100 != 0 or year % 400 == 0)

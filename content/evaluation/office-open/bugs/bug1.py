def is_open(day, hour):
    if day < 1 or day > 7:
        raise ValueError("bad day")
    return day <= 6 and 9 <= hour < 17

def is_open(day, hour):
    if day < 0 or day > 7:
        raise ValueError("bad day")
    return day <= 5 and 9 <= hour < 17

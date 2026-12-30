def parcel(grams: int) -> str:
    if grams <= 0 or grams > 20000:
        raise ValueError("cannot send")
    return "small" if grams <= 2000 else "large"

def expired(started, now):
    if now < started:
        raise ValueError("clock went backwards")
    return now > 30

def expired(started, now):
    if now < started:
        raise ValueError("clock went backwards")
    return now - started >= 30

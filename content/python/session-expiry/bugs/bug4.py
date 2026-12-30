def expired(started, now):
    if now < started:
        return False
    return now - started > 30

def status(failures, password_ok):
    if failures < 0:
        raise ValueError("bad count")
    if failures >= 5 and not password_ok:
        return "locked"
    return "ok" if password_ok else "wrong"

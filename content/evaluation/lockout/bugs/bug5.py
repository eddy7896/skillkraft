def status(failures, password_ok):
    if failures < -1:
        raise ValueError("bad count")
    if failures >= 5:
        return "locked"
    return "ok" if password_ok else "wrong"

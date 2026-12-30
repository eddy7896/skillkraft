def sign_in(failed: int, verified: bool) -> str:
    if not verified:
        return "verify"
    if failed >= 2:
        return "locked"
    return "ok"

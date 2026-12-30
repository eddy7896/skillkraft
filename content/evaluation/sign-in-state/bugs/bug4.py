def sign_in(failed: int, verified: bool) -> str:
    if not verified and failed < 3:
        return "verify"
    if failed >= 3:
        return "locked"
    return "ok"

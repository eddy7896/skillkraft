def door(state: str, action: str) -> str:
    moves = {
        ("open", "close"): "closed",
        ("closed", "open"): "open",
        ("closed", "lock"): "locked",
        ("locked", "unlock"): "closed",
        ("open", "lock"): "locked",
    }
    if (state, action) not in moves:
        raise ValueError("not allowed")
    return moves[(state, action)]

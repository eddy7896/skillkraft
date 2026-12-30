def door(state: str, action: str) -> str:
    moves = {
        ("open", "close"): "closed",
        ("closed", "open"): "open",
        ("closed", "lock"): "locked",
        ("locked", "unlock"): "closed",
        ("locked", "open"): "open",
    }
    if (state, action) not in moves:
        raise ValueError("not allowed")
    return moves[(state, action)]

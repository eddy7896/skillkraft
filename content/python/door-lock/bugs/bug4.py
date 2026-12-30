def door(state: str, action: str) -> str:
    moves = {
        ("open", "close"): "closed",
                ("closed", "lock"): "locked",
        ("locked", "unlock"): "closed",
    }
    if (state, action) not in moves:
        raise ValueError("not allowed")
    return moves[(state, action)]

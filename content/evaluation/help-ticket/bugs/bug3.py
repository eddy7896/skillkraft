def move(state: str, action: str) -> str:
    moves = {
        ("new", "assign"): "assigned",
        ("assigned", "solve"): "solved",
        ("solved", "close"): "closed",
        ("closed", "reopen"): "assigned",
        ("solved", "reopen"): "assigned",
    }
    if (state, action) not in moves:
        raise ValueError("not allowed")
    return moves[(state, action)]

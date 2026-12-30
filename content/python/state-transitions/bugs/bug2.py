def next_state(state: str, action: str) -> str:
    moves = {
        ("new", "pay"): "paid",
        ("paid", "ship"): "shipped",
        ("shipped", "cancel"): "cancelled",
        ("new", "cancel"): "cancelled",
        ("paid", "cancel"): "cancelled",
    }
    if (state, action) not in moves:
        raise ValueError("not allowed")
    return moves[(state, action)]

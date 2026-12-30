def next_state(state: str, action: str) -> str:
    moves = {
        ("new", "pay"): "paid",
        ("paid", "ship"): "shipped",
        ("new", "cancel"): "cancelled",
        ("paid", "cancel"): "cancelled",
    }
    if (state, action) not in moves:
        return state
    return moves[(state, action)]

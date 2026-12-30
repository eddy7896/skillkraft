def press(state: str, button: str) -> str:
    moves = {
        ("stopped", "play"): "playing",
        ("paused", "play"): "playing",
        ("playing", "pause"): "stopped",
        ("playing", "stop"): "stopped",
        ("paused", "stop"): "stopped",
    }
    if (state, button) not in moves:
        raise ValueError("not allowed")
    return moves[(state, button)]

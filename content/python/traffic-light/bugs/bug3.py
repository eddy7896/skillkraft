def next_light(colour: str) -> str:
    moves = {"red": "green", "green": "amber", "amber": "green"}
    if colour not in moves:
        raise ValueError("unknown colour")
    return moves[colour]

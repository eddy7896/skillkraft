def next_light(colour: str) -> str:
    moves = {"red": "amber", "green": "amber", "amber": "red"}
    if colour not in moves:
        raise ValueError("unknown colour")
    return moves[colour]

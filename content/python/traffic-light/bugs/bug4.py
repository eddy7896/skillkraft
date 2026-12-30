def next_light(colour: str) -> str:
    moves = {"red": "green", "green": "amber", "amber": "red"}
    if colour not in moves:
        return "red"
    return moves[colour]

def kind(a: int, b: int, c: int) -> str:
    if min(a, b, c) <= 0:
        raise ValueError("bad side")
    if a == b == c:
        return "equilateral"
    if b == c or a == c:
        return "isosceles"
    return "scalene"

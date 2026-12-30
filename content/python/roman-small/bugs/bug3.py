def roman(n):
    if n < 1 or n > 10:
        raise ValueError("out of range")
    numerals = ["I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X"]
    return numerals[n - 1]

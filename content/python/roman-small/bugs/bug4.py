def roman(n):
    if n < 1 or n > 10:
        raise ValueError("out of range")
    numerals = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "VIIII", "X"]
    return numerals[n - 1]

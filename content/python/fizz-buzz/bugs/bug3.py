def say(number: int) -> str:
    if number % 15 == 0:
        return "fizzbuzz"
    if number % 3 == 0:
        return "fizz"
    if number % 10 == 0:
        return "buzz"
    return str(number)

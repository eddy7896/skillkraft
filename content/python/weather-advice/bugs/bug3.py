def advise(sensor):
    degrees = sensor.temperature()
    if degrees < 0:
        return "stay in"
    if degrees < 14:
        return "coat"
    return "shirt"

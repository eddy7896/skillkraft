def advise(sensor):
    degrees = sensor.temperature()
    if degrees < 0:
        return "coat"
    if degrees < 15:
        return "coat"
    return "shirt"

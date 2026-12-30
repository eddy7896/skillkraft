def alert(readings, mailer):
    sent = 0
    for value in readings:
        if value > 100:
            mailer.send("High")
            sent += 1
    return sent

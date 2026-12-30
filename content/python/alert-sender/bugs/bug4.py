def alert(readings, mailer):
    sent = 0
    for value in readings:
        if value > 100:
            sent += 1
    return sent

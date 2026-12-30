def alert(readings, mailer):
    sent = 0
    for value in sorted(readings):
        if value > 100:
            mailer.send(f"High: {value}")
            sent += 1
    return sent

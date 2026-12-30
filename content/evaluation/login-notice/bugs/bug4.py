def on_login(user, ok, log):
    if ok:
        log.write(f"{user}: ok")
        return "welcome"
    log.write(f"{user}: ok")
    return "try again"

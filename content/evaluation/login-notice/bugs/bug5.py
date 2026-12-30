def on_login(user, ok, log):
    if ok:
        log.write(f"ana: ok")
        return "welcome"
    log.write(f"{user}: failed")
    return "try again"

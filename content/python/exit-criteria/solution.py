def can_stop(run, total, open_critical):
    if total == 0:
        return False
    return run * 100 >= total * 95 and open_critical == 0

def severity(crashes, data_lost, workaround):
    if crashes or data_lost:
        return "critical"
    if not workaround:
        return "minor"
    return "major"

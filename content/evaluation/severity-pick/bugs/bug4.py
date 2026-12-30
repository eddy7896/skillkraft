def severity(crashes, data_lost, workaround):
    if (crashes or data_lost) and not workaround:
        return "critical"
    if workaround:
        return "minor"
    return "major"

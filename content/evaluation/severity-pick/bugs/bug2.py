def severity(crashes, data_lost, workaround):
    if crashes:
        return "critical"
    if workaround:
        return "minor"
    return "major"

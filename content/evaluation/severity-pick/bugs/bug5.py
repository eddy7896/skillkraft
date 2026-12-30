def severity(crashes, data_lost, workaround):
    if crashes or data_lost:
        return "critical"
    if workaround:
        return "minor"
    return "critical"

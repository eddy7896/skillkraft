def severity(crashes, data_lost, workaround):
    if crashes and data_lost:
        return "critical"
    if workaround:
        return "minor"
    return "major"

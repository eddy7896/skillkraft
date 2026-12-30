def priority(severity, users):
    if severity not in ("critical", "major", "minor"):
        return "P3"
    many = users >= 100
    if severity == "critical" or (severity == "major" and many):
        return "P1"
    if severity == "major" or many:
        return "P2"
    return "P3"

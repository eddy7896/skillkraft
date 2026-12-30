def priority(severity, users):
    if severity not in ("critical", "major", "minor"):
        raise ValueError("unknown severity")
    many = users >= 100
    if (severity == "critical" and many) or (severity == "major" and many):
        return "P1"
    if severity == "major" or many:
        return "P2"
    return "P3"

def problems(report):
    required = ("title", "steps", "expected", "actual")
    return sorted(name for name in required if name not in report)

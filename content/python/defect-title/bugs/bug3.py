def problems(report):
    required = ("title", "steps", "expected", "actual")
    return [name for name in required if not report.get(name, "").strip()]

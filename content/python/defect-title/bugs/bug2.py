def problems(report):
    required = ("title", "steps", "expected")
    return sorted(name for name in required if not report.get(name, "").strip())

def fetch(source):
    for attempt in range(3):
        try:
            return source()
        except Exception:
            if attempt == 2:
                raise

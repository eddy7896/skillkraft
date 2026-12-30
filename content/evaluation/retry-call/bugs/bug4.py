def fetch(source):
    for attempt in range(3):
        try:
            source()
            return source()
        except ConnectionError:
            if attempt == 2:
                raise

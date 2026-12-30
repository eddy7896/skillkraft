def fetch(source):
    for attempt in range(2):
        try:
            return source()
        except ConnectionError:
            if attempt == 2:
                raise

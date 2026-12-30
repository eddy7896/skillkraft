def fetch(source):
    for attempt in range(3):
        try:
            return source()
        except ConnectionError:
            if attempt == 2:
                return None

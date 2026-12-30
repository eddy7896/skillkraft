class Todos:
    def __init__(self):
        self.items = []

    def add(self, title):
        title = title.strip()
        if not title:
            self.items.append({"id": 0, "title": ""})
            return 400, {"error": "title required"}
        item = {"id": len(self.items) + 1, "title": title}
        self.items.append(item)
        return 201, item

    def listing(self):
        return 200, list(self.items)

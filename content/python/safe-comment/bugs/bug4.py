from html import escape


def render(name, text):
    if not text:
        raise ValueError("empty comment")
    return f"<li><b>{escape(name)}</b>: {escape(text)}</li>"

from html import escape


def render(name, text):
    if not text.strip():
        raise ValueError("empty comment")
    return f"<li><b>{escape(name)}</b>: {text.replace('<', '&lt;').replace('>', '&gt;')}</li>"

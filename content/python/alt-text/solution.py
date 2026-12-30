def missing_alt(images):
    return [image["src"] for image in images
            if not image.get("decorative") and not image.get("alt", "").strip()]

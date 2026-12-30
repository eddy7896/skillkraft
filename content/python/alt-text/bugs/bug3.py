def missing_alt(images):
    return [image["src"] for image in images
            if "decorative" not in image and not image.get("alt", "").strip()]

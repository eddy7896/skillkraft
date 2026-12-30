def missing_alt(images):
    return sorted(image["src"] for image in images
                  if not image.get("decorative") and not image.get("alt", "").strip())

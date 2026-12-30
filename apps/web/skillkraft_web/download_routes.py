"""The practice app as a zip for signed-in users (ADR-0016). Only files under the app's folder go in."""

import io
import zipfile
from pathlib import Path

from fastapi import APIRouter, Request, Response

router = APIRouter()

NAME = "skillkraft-drive"
# Build output, environments and caches that a developer's copy may hold.
LEFT_OUT = {"build", "__pycache__", ".venv", ".DS_Store", ".pytest_cache"}


def pack(folder: Path) -> bytes:
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            inside = path.relative_to(folder)
            if path.is_file() and not path.is_symlink() and not LEFT_OUT.intersection(inside.parts):
                archive.write(path, f"{NAME}/{inside.as_posix()}")
    return held.getvalue()


@router.get(f"/downloads/{NAME}.zip")
def practice_app(request: Request) -> Response:
    content = pack(request.app.state.settings.practice_app_dir)
    disposition = f'attachment; filename="{NAME}.zip"'
    return Response(content, media_type="application/zip", headers={"Content-Disposition": disposition})

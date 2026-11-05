"""Inspect local images using the system file utility and Pillow."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .validation import ImageRecord

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
SUPPORTED_MIME_TYPES = {"image/png", "image/jpeg"}
THUMBNAIL_LIMIT = (128, 128)


class ImageProcessingError(Exception):
    """An input file could not be treated as a supported image."""


def require_file_utility() -> None:
    if shutil.which("file") is None:
        raise ImageProcessingError("The 'file' command is not installed; follow the README's Linux setup instructions")


def detect_mime_type(path: Path) -> str:
    result = subprocess.run(
        ["file", "--mime-type", "-b", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def create_thumbnail(image_path: Path, output_dir: Path, relative_name: str) -> ImageRecord:
    mime = detect_mime_type(image_path)
    if mime not in SUPPORTED_MIME_TYPES:
        raise ImageProcessingError(f"unsupported MIME type: {mime}")
    try:
        with Image.open(image_path) as original:
            original.load()  # Reject truncated or damaged files.
            width, height = original.size
            source_format = (original.format or "").upper()
            if source_format not in {"PNG", "JPEG"}:
                raise ImageProcessingError(f"unsupported image format: {source_format}")
            thumb = original.convert("RGB")
            thumb.thumbnail(THUMBNAIL_LIMIT)
            thumbnail_dir = output_dir / "thumbnails"
            thumbnail_dir.mkdir(parents=True, exist_ok=True)
            target = thumbnail_dir / relative_name
            thumb.save(target, format="PNG")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageProcessingError(f"cannot decode image: {exc}") from exc
    return ImageRecord(
        filename=image_path.name,
        width=width,
        height=height,
        format=source_format,
        mime_type=mime,
        thumbnail_path=f"thumbnails/{relative_name}",
    )

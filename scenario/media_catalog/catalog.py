"""Build a deterministic catalogue of local images."""

from __future__ import annotations

import logging
from pathlib import Path

from .export import export_json
from .images import (
    SUPPORTED_EXTENSIONS,
    ImageProcessingError,
    create_thumbnail,
    require_file_utility,
)

LOG = logging.getLogger(__name__)


class CatalogueError(Exception):
    """The catalogue could not be generated."""


def build_catalog(input_dir: Path, output_dir: Path) -> dict:
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    if not input_dir.is_dir():
        raise CatalogueError(f"input directory does not exist: {input_dir}")
    try:
        require_file_utility()
    except ImageProcessingError as exc:
        raise CatalogueError(str(exc)) from exc

    images = []
    skipped = []
    for path in sorted(input_dir.iterdir(), key=lambda item: item.name):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        # Include the complete source filename to avoid colliding stems.
        thumbnail_name = f"{path.name}.thumb.png"
        try:
            record = create_thumbnail(path, output_dir, thumbnail_name)
        except (ImageProcessingError, OSError) as exc:
            LOG.warning("Skipping %s: %s", path.name, exc)
            skipped.append({"filename": path.name, "reason": str(exc)})
            continue
        images.append(record.model_dump())

    if not images:
        raise CatalogueError("no usable images found in the input directory")
    catalogue = {"schema_version": 1, "total": len(images), "images": images}
    export_json(catalogue, output_dir / "catalog.json")
    return {**catalogue, "skipped": skipped}

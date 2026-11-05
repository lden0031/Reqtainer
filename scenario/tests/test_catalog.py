"""Functional checks for local photo catalogue operations."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from PIL import Image
from pydantic import ValidationError

from media_catalog.catalog import CatalogueError, build_catalog
from media_catalog.images import create_thumbnail
from media_catalog.validation import ImageRecord


def _require_file() -> None:
    if shutil.which("file") is None:
        pytest.skip("Linux file utility is not available")


def test_image_metadata_rejects_nonpositive_dimensions() -> None:
    with pytest.raises(ValidationError):
        ImageRecord(
            filename="invalid.png", width=0, height=10, format="PNG",
            mime_type="image/png", thumbnail_path="thumbnails/invalid.png",
        )


def test_thumbnail_preserves_image_aspect_ratio(tmp_path: Path) -> None:
    _require_file()
    source = tmp_path / "wide.png"
    Image.new("RGB", (320, 180), "#4477aa").save(source)
    record = create_thumbnail(source, tmp_path / "out", "wide.png")
    with Image.open(tmp_path / "out" / record.thumbnail_path) as thumb:
        assert thumb.size == (128, 72)
    assert (record.width, record.height) == (320, 180)


def test_build_catalog_exports_sorted_json_and_relative_paths(tmp_path: Path) -> None:
    _require_file()
    source = tmp_path / "photos"
    source.mkdir()
    Image.new("RGB", (256, 256), "#eeaa55").save(source / "z.png")
    Image.new("RGB", (180, 320), "#4477aa").save(source / "a.png")
    dest = tmp_path / "output"
    result = build_catalog(source, dest)
    payload = json.loads((dest / "catalog.json").read_text(encoding="utf-8"))
    assert result["total"] == payload["total"] == 2
    assert [item["filename"] for item in payload["images"]] == ["a.png", "z.png"]
    assert [item["thumbnail_path"] for item in payload["images"]] == [
        "thumbnails/a.png.thumb.png", "thumbnails/z.png.thumb.png",
    ]
    assert (dest / "thumbnails" / "a.png.thumb.png").is_file()


def test_non_image_and_corrupt_image_are_skipped(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    _require_file()
    source = tmp_path / "photos"
    source.mkdir()
    Image.new("RGB", (180, 120), "#dd7766").save(source / "valid.png")
    # The MIME utility still identifies the PNG header, but Pillow cannot decode it.
    (source / "broken.png").write_bytes((source / "valid.png").read_bytes()[:24])
    (source / "notes.txt").write_text("not an image", encoding="utf-8")
    (source / "fake.png").write_text("not an image", encoding="utf-8")
    result = build_catalog(source, tmp_path / "out")
    assert result["total"] == 1
    assert [item["filename"] for item in result["skipped"]] == ["broken.png", "fake.png"]
    assert "Skipping broken.png" in caplog.text
    assert "Skipping fake.png" in caplog.text


def test_empty_input_does_not_create_catalogue(tmp_path: Path) -> None:
    _require_file()
    source = tmp_path / "empty"
    source.mkdir()
    output = tmp_path / "out"
    with pytest.raises(CatalogueError, match="no usable images"):
        build_catalog(source, output)
    assert not (output / "catalog.json").exists()


def test_missing_file_utility_reports_clear_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from media_catalog import images

    source = tmp_path / "photos"
    source.mkdir()
    monkeypatch.setattr(images.shutil, "which", lambda name: None)
    with pytest.raises(CatalogueError, match="'file' command is not installed"):
        build_catalog(source, tmp_path / "out")


def test_same_stem_different_extensions_keep_distinct_thumbnails(tmp_path: Path) -> None:
    _require_file()
    source = tmp_path / "photos"
    source.mkdir()
    Image.new("RGB", (200, 120), "#446688").save(source / "shared.png")
    Image.new("RGB", (120, 200), "#aa7733").save(source / "shared.jpg")
    dest = tmp_path / "out"

    result = build_catalog(source, dest)
    paths = {item["filename"]: item["thumbnail_path"] for item in result["images"]}
    assert paths == {
        "shared.jpg": "thumbnails/shared.jpg.thumb.png",
        "shared.png": "thumbnails/shared.png.thumb.png",
    }
    assert result["total"] == 2
    assert len(set(paths.values())) == 2
    for relative in paths.values():
        assert (dest / relative).is_file()

"""Validate metadata before it is exported."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ImageRecord(BaseModel):
    filename: str = Field(min_length=1)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    format: str = Field(min_length=1)
    mime_type: str = Field(pattern=r"^image/(png|jpeg)$")
    thumbnail_path: str = Field(min_length=1)

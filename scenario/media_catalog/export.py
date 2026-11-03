"""Export the catalogue with a JSON backend loaded at export time."""

from __future__ import annotations

import importlib
from pathlib import Path


def export_json(data: dict, output_file: Path) -> None:
    # Load the JSON writer only when a catalogue needs to be exported.
    json_backend = importlib.import_module("orjson")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_bytes(json_backend.dumps(data, option=json_backend.OPT_INDENT_2) + b"\n")

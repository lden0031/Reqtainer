"""Command-line entry point for the media catalogue."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console

from .catalog import CatalogueError, build_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a local photo catalogue")
    parser.add_argument("--input", type=Path, default=Path("samples"), help="Photo directory")
    parser.add_argument("--output", type=Path, default=Path("output"), help="Generated files directory")
    args = parser.parse_args(argv)
    console = Console()
    try:
        summary = build_catalog(args.input, args.output)
    except (CatalogueError, OSError) as exc:
        console.print(f"[red]error:[/red] {exc}", highlight=False)
        return 1
    console.print(f"Catalogued {summary['total']} image(s) into {args.output / 'catalog.json'}")
    if summary["skipped"]:
        console.print(f"Skipped {len(summary['skipped'])} invalid or unsupported file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

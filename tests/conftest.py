from pathlib import Path

import pytest

from reqtainer.records import ImportRecord


@pytest.fixture
def make_repo(tmp_path):
    """Create a small repository from a {relative path: file content} dict."""

    def _make(files: dict[str, str]) -> Path:
        for rel, content in files.items():
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return tmp_path

    return _make


@pytest.fixture
def fake_collector():
    """Stand-in for the import visitor, so the scanner rules can be tested on their own.

    Takes {relative file path: [(module, level, lineno, kind), ...]} and returns
    a collector that hands back exactly those records for each file; files not
    in the table have no imports. Files listed in ``bad`` raise SyntaxError,
    as the real visitor does for unparsable code. It never parses the source.
    """

    def _make(table: dict[str, list[tuple]], bad: tuple[str, ...] = ()):
        def collect(source: str, filename: str) -> list[ImportRecord]:
            if filename in bad:
                raise SyntaxError("invalid syntax", (filename, 1, 1, source))
            return [ImportRecord(*row) for row in table.get(filename, [])]
        return collect

    return _make

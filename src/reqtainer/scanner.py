"""Scan a repository and decide which imports are external dependencies.

This module holds the team-designed scanner rules:

* walk the repository, skipping virtual environments, caches and build output
* tag every file as "runtime" or "test" scope
* work out which top-level names belong to the repository itself
* drop relative imports, ``__future__``, standard-library modules and the
  repository's own modules; everything left is an external dependency

Collecting raw imports from a single file is delegated to the import
visitor (visitor.py, AI-assisted activity 2), passed in as ``collect``.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .records import ImportRecord

Collector = Callable[[str, str], list[ImportRecord]]

# Directory names never scanned. Hidden directories (".git", ".tox", ...) are
# skipped as well, see _skip_dir().
SKIP_DIRS = frozenset({
    "venv", "env", "__pycache__", "site-packages", "build", "dist",
    "node_modules",
})

STDLIB = frozenset(sys.stdlib_module_names)


@dataclass
class Location:
    file: str   # path relative to the repository root, with "/" separators
    line: int
    scope: str  # "runtime" or "test"
    kind: str   # "import", "from", "importlib" or "__import__"


@dataclass
class ScanResult:
    root: str
    files_scanned: int = 0
    local_modules: list[str] = field(default_factory=list)
    # top-level external module name -> every place it is imported
    external: dict[str, list[Location]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def scopes(self, name: str) -> set[str]:
        return {loc.scope for loc in self.external.get(name, [])}


def _skip_dir(name: str) -> bool:
    return name in SKIP_DIRS or name.startswith(".") or name.endswith(".egg-info")


def iter_python_files(root: Path):
    """Yield every .py file under root, in a stable (sorted) order."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not _skip_dir(d))
        for name in sorted(filenames):
            if name.endswith(".py"):
                yield Path(dirpath) / name


def file_scope(rel_path: Path) -> str:
    """'test' for test code, 'runtime' for everything else."""
    name = rel_path.name
    if any(part in ("tests", "test") for part in rel_path.parts[:-1]):
        return "test"
    if name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py":
        return "test"
    return "runtime"


def find_local_modules(root: Path, files: list[Path]) -> set[str]:
    """Top-level names that resolve to the repository's own code.

    Every .py file contributes its stem, and every directory that directly
    contains .py files (a package, a namespace package or a src/ folder's
    child) contributes its own name.
    """
    names: set[str] = set()
    for path in files:
        if path.stem != "__init__":
            names.add(path.stem)
        rel_parent = path.parent.relative_to(root)
        for part in rel_parent.parts:
            names.add(part)
    return names


def top_level(record: ImportRecord) -> str | None:
    """The top-level module name of an absolute import, or None to ignore it."""
    if record.level > 0 or not record.module:
        return None  # relative import: always the repository's own code
    if record.module.startswith("."):
        return None  # importlib.import_module(".x", package=...)
    return record.module.split(".")[0]


def is_external(name: str, local: set[str]) -> bool:
    if name == "__future__" or name in STDLIB:
        return False
    return name not in local


def _read(path: Path, rel: str, warnings: list[str]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        warnings.append(f"{rel}: skipped, not valid UTF-8")
    except OSError as exc:
        warnings.append(f"{rel}: skipped, cannot read ({exc.strerror})")
    return None


def default_collector() -> Collector:
    """The project's import visitor; ImportError until visitor.py exists."""
    from .visitor import collect_imports
    return collect_imports


def scan_repository(root: str | os.PathLike, collect: Collector | None = None) -> ScanResult:
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        raise NotADirectoryError(str(root))
    if collect is None:
        collect = default_collector()

    files = list(iter_python_files(root_path))
    result = ScanResult(root=str(root_path))
    local = find_local_modules(root_path, files)
    result.local_modules = sorted(local)

    for path in files:
        rel_path = path.relative_to(root_path)
        rel = rel_path.as_posix()
        source = _read(path, rel, result.warnings)
        if source is None:
            continue
        try:
            records = collect(source, rel)
        except SyntaxError as exc:
            result.warnings.append(f"{rel}: skipped, syntax error on line {exc.lineno}")
            continue
        result.files_scanned += 1
        scope = file_scope(rel_path)
        for record in records:
            name = top_level(record)
            if name is None or not is_external(name, local):
                continue
            result.external.setdefault(name, []).append(
                Location(rel, record.lineno, scope, record.kind))

    if not files:
        result.warnings.append("no .py files found")
    result.external = dict(sorted(result.external.items(), key=lambda kv: kv[0].lower()))
    return result

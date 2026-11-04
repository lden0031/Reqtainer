"""Read the dependencies a repository already declares.

Supported sources (see the proposal's limitations for what is not):

* requirements.txt  - one requirement per line
* pyproject.toml    - only the [project].dependencies list

Anything that cannot be understood offline (``-r`` includes, ``-e``
editables, bare URLs, index options) is skipped with a warning rather than
guessed at.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .names import normalize

# name, optional [extras], then the rest (version specifier and/or marker)
_REQ = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(.*)$")


@dataclass
class Declared:
    name: str        # as written, e.g. "PyYAML"
    requirement: str  # the full requirement text, e.g. "PyYAML>=6.0; python_version>'3.8'"
    source: str      # file name it came from
    line: int        # 1-based line in requirements.txt, 0 for pyproject.toml

    @property
    def key(self) -> str:
        return normalize(self.name)


def parse_requirement(text: str) -> tuple[str, str] | None:
    """Return (name, cleaned requirement) or None if text is not a requirement."""
    text = text.strip()
    if not text:
        return None
    # "name @ https://..." direct reference: the name is still usable
    if " @ " in text:
        name_part = text.split(" @ ", 1)[0]
        match = _REQ.match(name_part)
        return (match.group(1), text) if match else None
    if "://" in text:
        return None
    match = _REQ.match(text)
    if not match:
        return None
    rest = match.group(3).strip()
    if rest and rest[0] not in "<>=!~;":
        return None  # trailing junk such as "pkg something"
    return match.group(1), text


def _logical_lines(raw: str):
    """Yield (line_number, text) with comments removed and '\\' continuations joined."""
    buffer, start = "", 0
    for number, line in enumerate(raw.splitlines(), start=1):
        if not buffer:
            start = number
        line = re.sub(r"(^|\s)#.*$", "", line)  # comment: '#' at start or after space
        if line.rstrip().endswith("\\"):
            buffer += line.rstrip()[:-1].strip() + " "
            continue
        yield start, (buffer + line.strip()).strip()
        buffer = ""
    if buffer.strip():
        yield start, buffer.strip()


def read_requirements(path: Path, warnings: list[str],
                      sources: list[Path] | None = None) -> list[Declared]:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        warnings.append(f"{path.name}: cannot read ({exc})")
        return []

    if sources is not None:
        sources.append(path)

    found: list[Declared] = []
    for number, text in _logical_lines(raw):
        if not text:
            continue
        if text.startswith("-"):
            warnings.append(f"{path.name}:{number}: skipped option line '{text}'")
            continue
        parsed = parse_requirement(text)
        if parsed is None:
            warnings.append(f"{path.name}:{number}: skipped unrecognised line '{text}'")
            continue
        found.append(Declared(parsed[0], parsed[1], path.name, number))
    return found


def read_pyproject(path: Path, warnings: list[str],
                   sources: list[Path] | None = None) -> list[Declared]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        warnings.append(f"{path.name}: cannot read ({exc})")
        return []
    except tomllib.TOMLDecodeError as exc:
        warnings.append(f"{path.name}: invalid TOML, ignored ({exc})")
        return []

    if sources is not None:
        sources.append(path)

    deps = data.get("project", {}).get("dependencies", [])
    if not isinstance(deps, list):
        warnings.append(f"{path.name}: [project].dependencies is not a list, ignored")
        return []
    found: list[Declared] = []
    for item in deps:
        parsed = parse_requirement(item) if isinstance(item, str) else None
        if parsed is None:
            warnings.append(f"{path.name}: skipped unrecognised dependency {item!r}")
            continue
        found.append(Declared(parsed[0], parsed[1], path.name, 0))
    return found


def read_declared(requirements: Path | None, pyproject: Path | None,
                  warnings: list[str],
                  sources: list[Path] | None = None) -> list[Declared]:
    """Read both declaration files; add each file actually read to sources.

    A file that cannot be read or is not valid TOML only produces a warning
    and is not added to sources.
    """
    declared: list[Declared] = []
    if requirements is not None:
        declared += read_requirements(requirements, warnings, sources)
    if pyproject is not None:
        declared += read_pyproject(pyproject, warnings, sources)
    warn_conflicts(declared, warnings)
    return declared


def _where(dep: Declared) -> str:
    return f"{dep.source}:{dep.line}" if dep.line else dep.source


def warn_conflicts(declared: list[Declared], warnings: list[str]) -> None:
    """Warn when one package is declared more than once with different text.

    The first declaration is the one used later (requirements.txt is read
    before pyproject.toml); this only makes the disagreement visible.
    """
    first: dict[str, Declared] = {}
    for dep in declared:
        kept = first.setdefault(dep.key, dep)
        if kept is dep:
            continue
        if "".join(kept.requirement.split()) != "".join(dep.requirement.split()):
            warnings.append(
                f"{dep.name} is declared differently: {kept.requirement} ({_where(kept)}) "
                f"vs {dep.requirement} ({_where(dep)}); using {kept.requirement}")

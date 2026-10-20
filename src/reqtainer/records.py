"""The record that the import visitor hands to the scanner.

The visitor itself (src/reqtainer/visitor.py) is drafted in AI-assisted
activity 2, after its unit tests exist. It must provide:

    collect_imports(source: str, filename: str) -> list[ImportRecord]

returning every import in one file as raw records, and letting SyntaxError
propagate. Deciding which of those imports are external dependencies
(standard library, the repository's own modules, relative imports) is not the
visitor's job: scanner.py does that.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ImportRecord:
    """One import found in a file, before any filtering.

    module: dotted name as written, e.g. "os.path"; "" for ``from . import x``
    level:  0 for an absolute import, N for N leading dots (relative import)
    lineno: 1-based line number of the statement or call
    kind:   "import", "from", "importlib" or "__import__"
    """

    module: str
    level: int
    lineno: int
    kind: str

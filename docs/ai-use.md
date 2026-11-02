# AI use and verification log

One entry per AI-assisted activity. The checker must be a different member
from the owner. Decision is one of Accepted / Modified / Rejected.

---

## Entry: AI-assisted activity 2 - Build: drafting the import visitor

| Field | Value |
|---|---|
| Date | 2026-11-02 |
| Stage | Build |
| Task | Draft src/reqtainer/visitor.py (collect_imports) from the team's specification |
| Owner | Yang Li Shen |
| Checker | Deng Lingsha |
| Tool | Gemini (Monash) - https://gemini.google.com/share/d/1m-3lT3XQ2DMHKmJy-L3ygrqrVlS4i8XJ?usp=sharing |
| Instruction | Write src/reqtainer/visitor.py with collect_imports(source, filename) returning ImportRecord(module, level, lineno, kind) for every import, using ast.NodeVisitor: find imports at any depth (functions, classes, if, ``try/except)``; one record per name for "import a, b" and one per module for "from x import y, z"; record importlib.import_module, import_module (after from importlib import import_module) and ``__import__`` only when the first positional argument is a string literal, with leading dots setting the level; do not record calls through an alias or with a keyword argument; sort by line number; let SyntaxError propagate; do not filter stdlib or local modules. The full prompt is in the shared conversation. |
| Output | An ast.NodeVisitor-based collect_imports, used without modification |
| How it was checked | Deng Lingsha wrote tests/test_visitor.py (21 tests) before the AI code was produced and committed it first (commit deac8a0). The Gemini draft passed all 21 tests on the first run (full suite: 77 passed, 2 skipped). [Lingsha: your line-by-line review.] |
| Decision | [Accepted / Modified] |
| Risk left over | Order-dependent and file-wide recognition of import_module; aliases and keyword arguments not recorded (limitations). |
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
| Instruction | Write `src/reqtainer/visitor.py` with `collect_imports(source, filename)` returning `ImportRecord(module, level, lineno, kind)` for every import, using `ast.NodeVisitor`. Find imports at any depth (functions, classes, if blocks and try/except blocks). Generate one record per name for `import a, b` and one per module for `from x import y, z`. Record calls to `importlib.import_module()`, directly imported `import_module()` (after `from importlib import import_module`) and `__import__()`, only when the first positional argument is a string literal. For `importlib.import_module()` and directly imported `import_module()`, interpret leading dots in the module string as the relative import level. `__import__()` calls do not use this rule. Do not record calls through aliases or calls using keyword arguments for the module name. Sort records by line number, let `SyntaxError` propagate and do not filter standard-library or local modules. The full prompt is in the shared conversation. |
| Output | An ast.NodeVisitor-based collect_imports, used without modification |
| How it was checked | Deng Lingsha wrote tests/test_visitor.py (21 tests) before the AI code was produced and committed it first (commit deac8a0). The Gemini draft passed all 21 tests on the first run (full suite: 77 passed, 2 skipped). Deng Lingsha reviewed visitor.py line by line against the team's specification and all 21 visitor tests. She confirmed the implementation correctly handles AST traversal at different nesting depths, import records, aliases, relative imports, dynamic import detection, line-number sorting and SyntaxError propagation. She also identified the order-dependent and file-wide import_module recognition as known limitations. No changes were required. |
| Decision | Accepted |
| Risk left over | Recognition of directly imported import_module is order-dependent and uses file-wide state rather than function-level scope. Calls through aliases of importlib or import_module, and calls using keyword arguments for the module name, are not recorded (limitations). |
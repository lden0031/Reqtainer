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

## Entry: AI-assisted activity 3 - Verify: additional test fixtures
| Field | Value |
|---|---|
| Date | 2026-11-06 |
| Stage | Verify |
| Task | Generate additional test fixtures (small, realistic Python project folders, different from the demo scenario) to check ReqTainer's import scanning, dependency comparison, README extraction and Dockerfile generation |
| Owner | Edwin Chuah |
| Checker | Yang Li Shen |
| Tool | Gemini (Monash) - https://gemini.google.com/share/d/1b0YwWtLnV61AsmbJ855wdFuTboxPxcYW?usp=sharing |
| Instruction (summary) | Three prompts in one conversation. (1) Described what ReqTainer does (static analysis of Python files, comparison with existing requirements.txt/pyproject.toml, apt extraction from README, generation of requirements.txt/Dockerfile). Asked for drafts of fixtures without expected output. (2) Asked for 6 fixtures, with specified constraints: each a small realistic project in a different domain with README.md and Python scripts, with realistic, awkward variations between fixtures, using real package names and no secrets. Asked for understanding about contents of fixtures. (3) Provided output format for fixtures asked: a heading, a short description of what it is, and a file tree of the fixture. |
| Output (brief) | 6 fixtures have been provided. Gemini explicitly stated the 6th one will likely challenge ReqTainer's scope. Output contained minor structural problems, especially for README with ending code blocks being missing. 6th fixture had comments stating what static analysis will or will not detect, partly violating the instruction (to not mention expected output). |
| How it was checked | Owner reviewed each fixture before any expected output was written, looking for actual PyPI/Debian package existence, realism and difference from the demo scenario. Missing ending code blocks in README were manually corrected. The expected output was written by the checker based on the fixture files without running the tool. Actual tool's output was then compared with expected output. Mismatches are attributed to either a tool bug (limitation), fixture bug or expected output mistake. |
| Decision | Whether fixtures were accepted, modified or rejected. |
| Fixture 1 (simple-calculator) | **Modified.** README was manually corrected in structure. Other files were left as is. |
| Fixture 2 (media-transcoder) | **Modified.** README was manually corrected in structure. |
| Fixture 3 (raw-log-parser) | **Modified.** README was manually corrected in structure. |
| Fixture 4 (legacy-data-pipeline) | **Modified.** README was manually corrected in structure. |
| Fixture 5 (web-scraper-bot) | **Modified.** README was manually corrected in structure. |
| Fixture 6 (edge-case-zoo) | **Modified.** README manually corrected. This fixture went against multiple instructions (e.g. non-PyPI package name). However as it was stated to "challenge ReqTainer's scope", we decided to use this as an opportunity to clarify the tool's limitations, rather than outright reject. |
| Risk left over | Gemini chose awkward cases itself, so fixtures reflect what it considers typical and may miss cases real repositories have. README construction was also manually intervened by the owner, although this is only minor considering it's filling in code blocks. However comments in fixtures could sway the checker's expected output, making it potentially biased. [Tool bugs found but unfixed are listed in limitations.] |
| Plan vs actual | The proposal planned for this activity to be done by week 13 (26-30 Oct). However, due to delays with previous targets (Bash script) this has been significantly pushed back. |

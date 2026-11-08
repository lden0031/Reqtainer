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

---

## Entry: AI-assisted activity 1, Discover: survey of existing tools

| Field | Value |
|---|---|
| Date | 2026-11-04 |
| Stage | Discover |
| Task | List existing tools for Python dependency detection and Dockerfile / container generation, with their inputs, outputs, documented limitations and documentation links |
| Owner | Deng Lingsha |
| Checker | Edwin Chuah |
| Tool | Gemini (Monash). Shared conversation: https://share.gemini.google/PixryccwwbTK |
| Instruction (summary) | Four prompts in one conversation. (1) Described the workflow problem without naming any tool and requested at least six tools, including their purpose, inputs, outputs, dynamic import detection, README and system package handling, network requirements and documented limitations, using only official documentation links, writing "unsure" rather than guessing, and not inventing options. (2) Requested exact documentation supporting the claims about dynamic imports, README handling and network access, or "not documented" where evidence was unavailable. (3) Requested Dockerfile and container generation tools omitted from the first response. (4) Pointed out that responses 1 and 2 contradicted each other about deptry, and asked for a corrected table and exact documentation URLs for pip-check-reqs, requirements-detector and ImportNinja. |
| Output (brief) | Gemini proposed six dependency-analysis tools: FawltyDeps, deptry, pipreqs, pip-check-reqs, requirements-detector and ImportNinja. It also proposed three container-related tools: new-dockerfile, pycontainer-build and Cog. After the fourth prompt, Gemini produced a revised comparison table addressing the identified contradictions. |
| How it was checked | The checker goes to to the official documentation of the tool (GitHub, PyPI) and verifies that the claims made by AI can be substantiated. A tool is considered "accepted" if the claim matches the documentation, "corrected" if there is a minor discrepancy, or "rejected" if the claim either largely deviates from the documentation, or the tool is out-of-scope in regards to our project. |
| Decision | The next rows will be the checker's assessment of the viability of each existing tool (as baseline) with respect to our scenario, with 5 accepted, 2 corrected, 2 rejected. This assessment was used to evaluate tool suitability for the scenario and inform the baseline comparison. |
| FawltyDeps | **Accepted.** Information is accurate according to documentation. Source code indicates AST is indeed used (https://github.com/tweag/FawltyDeps). |
| deptry | **Accepted.** Corrected information is accurate with partial support for string literal imports (https://deptry.com/usage). Note: deptry doesn't write requirements.txt, so you may consider alternatives. |
| pipreqs | **Corrected.** Technically pipreqs can find unused dependencies using --diff (https://pypi.org/project/pipreqs/). |
| pip-check-reqs | **Corrected.** Information is accurate according to documentation, though the "extra" mentioned means the "pip-extra-reqs" command (https://pypi.org/project/pip-check-reqs/). |
| requirements-detector | **Rejected.** Only deals with existing requirements, which in our scenario is known to be inaccurate (https://pypi.org/project/requirements-detector/).|
| ImportNinja | **Accepted.** Information is accurate according to documentation (https://pypi.org/project/ImportNinja/). |
| new-dockerfile | **Accepted.** Documentation does mention about creating Dockerfiles but does not handle Linux packages (https://github.com/flexstack/new-dockerfile). |
| pycontainer-build | **Accepted.** Documentation does mention about creating Dockerfiles but does not handle Linux packages (https://github.com/spboyer/pycontainer-build). |
| Cog | **Rejected.** Our project will not cover cog.yaml (https://github.com/replicate/cog). |
| Risk left over | The survey was not exhaustive. Gemini omitted repo2docker and docker init, both of which had already been considered in the team's proposal. Additionally, a few suggestions of tools were largely unrelated to our scenario (requirements-detector / Cog) and is unsuitable to form a baseline. Therefore, human assessment and verification is imperative. |
| Plan vs actual | The original plan was to use AI during the Discover stage to survey existing tools. In practice, the team first completed the initial comparison through independent research for the proposal. The Gemini survey was subsequently conducted on 4 November 2026 as an additional verification step. It helped identify and correct an earlier assumption about deptry's support for string-based dynamic imports. This finding will be reflected in the evaluation to ensure a fair and accurate comparison. |

---

## Entry: AI-assisted activity 3 - Verify: additional test fixtures

| Field | Value |
|---|---|
| Date | 2026-11-06 (fixtures drafted and reviewed, uploaded 22:26); 2026-11-07 (expected outputs written and compared) |
| Stage | Verify |
| Task | Generate additional test fixtures (small, realistic Python project folders, different from the demo scenario) to check ReqTainer's import scanning, dependency comparison, README extraction and Dockerfile generation |
| Owner | Edwin Chuah |
| Checker | Yang Li Shen |
| Tool | Gemini (Monash) - https://gemini.google.com/share/d/1b0YwWtLnV61AsmbJ855wdFuTboxPxcYW?usp=sharing |
| Instruction (summary) | Three prompts in one conversation. (1) Described what ReqTainer does (static analysis of Python files, comparison with existing requirements.txt/pyproject.toml, apt extraction from README, generation of requirements.txt/Dockerfile). Asked for drafts of fixtures without expected output. (2) Asked for 6 fixtures, with specified constraints: each a small realistic project in a different domain with README.md and Python scripts, with realistic, awkward variations between fixtures, using real package names and no secrets. Asked for understanding about contents of fixtures. (3) Provided output format for fixtures asked: a heading, a short description of what it is, and a file tree of the fixture. |
| Output (brief) | 6 fixtures have been provided. Gemini explicitly stated the 6th one will likely challenge ReqTainer's scope. Output contained minor structural problems, especially for README with ending code blocks being missing. 6th fixture had comments stating what static analysis will or will not detect, partly violating the instruction (to not mention expected output). |
| How it was checked | **Owner:** reviewed each fixture before any expected output was written, looking for actual PyPI/Debian package existence, realism and difference from the demo scenario. Missing closing code fences in each README were added by hand. **Checker:** wrote one `expected.json` per fixture (same format as `scenario/expected.json`, plus `expected_readme` for the README extraction) from the fixture files only, without running ReqTainer on any fixture. Work started around 10:00 on 2026-11-07; the six files were complete by 13:39 and committed one per fixture between 14:18 and 15:41 (commits "test(fixtures): add expected output for ..."). The checker prepared empty `expected.json` skeletons and performed format-only checks (valid JSON, required fields present, and internal consistency). After the comparison, Yang Li Shen documented the limitations under "Risk left over". No AI assistance was used to derive the expected values. **Comparison:** `tests/test_expected_outputs.py` runs ReqTainer on a copy of each fixture and compares the `check` JSON (8 fields and the exit code), the generated `requirements.txt`, and the system packages, Python version and run command of the generated Dockerfile. The first test run, conducted after all six commits, resulted in 20 passed and 0 mismatches. After `expected_readme` was added to the scenario, 21 tests passed. Evidence: the six commits and `docs/evidence/activity3-run.txt`. Any mismatch would have been classified as a tool bug, a fixture bug or an expected-output mistake; there were none. |
| Decision | **Modified.** All six fixtures were kept, each with its README corrected (per fixture below), and are now part of the test suite with their expected outputs. Aside from one comment in Fixture 2, code files were kept as is. |
| Fixture 1 (simple-calculator) | **Modified.** README was manually corrected in structure. Other files were left as is. |
| Fixture 2 (media-transcoder) | **Modified.** README was manually corrected in structure. A comment was also added to convert.py (media-transcoder) above an import statement to explicitly state that a package name has been deprecated. |
| Fixture 3 (raw-log-parser) | **Modified.** README was manually corrected in structure. |
| Fixture 4 (legacy-data-pipeline) | **Modified.** README was manually corrected in structure. |
| Fixture 5 (web-scraper-bot) | **Modified.** README was manually corrected in structure. |
| Fixture 6 (edge-case-zoo) | **Modified.** README manually corrected. This fixture went against multiple instructions (e.g. non-PyPI package name). However as it was stated to "challenge ReqTainer's scope", we decided to use this as an opportunity to clarify the tool's limitations, rather than outright reject. |
| Risk left over | Gemini chose the awkward cases itself, so the fixtures reflect what it considers typical and may miss cases real repositories have. The owner corrected the missing closing code fences in each README and added one comment to `media-transcoder/convert.py`. Fixture 6's comments say what static analysis would or would not detect; the checker read them before writing the expected output, so that file is not fully independent. All checks passed, but a pass means ReqTainer behaves as specified, including its documented limitations, not that its output is ideal. Limitations the fixtures hit: (1) import name differs from package name, so the import is reported missing and the declared package possibly unused: `yaml`/`PyYAML` and `dateutil`/`python-dateutil` (edge-case-zoo), `PIL`/`Pillow` (media-transcoder), `bs4`/`beautifulsoup4` (web-scraper-bot); in raw-log-parser `dateutil` is not declared at all, so the generated requirements.txt lists `dateutil` instead of the installable `python-dateutil`; (2) `importlib.import_module(MODULE_NAME)` with a variable (edge-case-zoo `dynamic_imports.py`) is not detected; `yaml` is still reported only because `string_imports.py` imports it with a string literal; (3) commented-out install lines inside a code block are still extracted: in web-scraper-bot, `curl` ("Optional setup") and `phantomjs` ("Deprecated") come from `# apt-get install -y ...` lines, so the generated Dockerfile installs packages the README does not ask for; (4) every README runs a script with `python <file>.py` (none uses `python -m`), so no generated Dockerfile has a `CMD`; (5) apt package names are copied as written and not checked offline against the base image's package index. Fixture problems found while reading the files (left as generated): edge-case-zoo `string_imports.py` calls `importlib.import_module` without importing `importlib`, and `unused-package-demo` is not a real PyPI package; simple-calculator's README says `pip install -r requirements.txt` but the fixture only has `pyproject.toml`. These do not affect static analysis. Cases these fixtures do not cover: test-only dependencies, files with syntax errors or invalid UTF-8, `requirements.txt` option lines, conflicting declarations, and aliased or keyword-argument `importlib` calls (these are covered by the unit and failure-case tests instead). |
| Plan vs actual | The proposal planned this activity for Week 13 (26–30 Oct). It was postponed to 6–7 Nov due to delays in the Bash script. As planned, the checker independently wrote and verified the expected outputs without AI assistance. |

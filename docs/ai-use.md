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
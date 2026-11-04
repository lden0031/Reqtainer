# ReqTainer Python interface (for the Bash CLI)

The Bash `reqtainer` script calls the Python side as:

```bash
PYTHONPATH="$REQTAINER_HOME/src" python3 -m reqtainer <command> <repo> [options]
```

Python 3.12 standard library only; nothing to install at run time.

To run the tests (pytest is test-only, so it is not in requirements.txt):

```bash
python -m pip install pytest==8.3.5
python -m pytest
```

## Commands

| Command | What it does | stdout |
|---|---|---|
| `scan <repo>` | Lists external imports found in the code | JSON (or text) |
| `check <repo>` | `scan`, then compares with declared dependencies | JSON (or text) |
| `requirements <repo>` | Generates a requirements.txt | file text, or a JSON summary with `--out` |

## Options

| Option | Commands | Meaning |
|---|---|---|
| `--format json\|text` | all | default `json`; `text` is for people |
| `--requirements FILE` | check, requirements | declared file; default `<repo>/requirements.txt` if it exists |
| `--pyproject FILE` | check, requirements | default `<repo>/pyproject.toml` if it exists (only `[project].dependencies` is read) |
| `--include-tests` | check, requirements | count packages imported only by test files as required |
| `--out FILE` | requirements | write the file instead of printing it |
| `--force` | requirements | overwrite `--out` without asking |

If `--out` already exists and `--force` is not given: in a terminal the user is
asked `Overwrite? [y/N]`; when not run in a terminal (scripts, tests, CI) the
command refuses and exits 2, so it never waits for input.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success; for `check`, no missing runtime dependency |
| 1 | `check` found a missing dependency (runtime, or test with `--include-tests`) |
| 2 | bad input: repo not a directory, option file not found, output not written |

stdout carries only the result (valid JSON in `json` mode). Every warning
(syntax-error files, skipped requirement lines, invalid TOML) is printed to
stderr as `warning: ...`; JSON output also lists them under `"warnings"`.

## `check` JSON (abridged)

```json
{
  "repo": "/abs/path/to/repo",
  "files_scanned": 3,
  "external": {
    "rich": [{"file": "git_inspector/cli.py", "line": 2, "scope": "runtime", "kind": "from"}]
  },
  "local_modules": ["git_inspector", "cli", "git_ops"],
  "declared_sources": ["/abs/path/to/repo/requirements.txt"],
  "used": [{"package": "click", "requirement": "click==6.7", "source": "requirements.txt", "line": 1}],
  "missing": [{"package": "rich", "scope": "runtime", "locations": [...]}],
  "possibly_unused": [{"package": "numpy", "requirement": "numpy==2.1.3", "source": "requirements.txt", "line": 4}],
  "note": "Import names are compared with declared package names as-is; ...",
  "warnings": []
}
```

`scope` is `"test"` for files under `tests/` or `test/`, `test_*.py`,
`*_test.py` and `conftest.py`; otherwise `"runtime"`.

`declared_sources` lists only the declaration files that were actually read,
as the paths were given (absolute only if the caller passed absolute paths). A
file that cannot be read (for example, not UTF-8) or a `pyproject.toml` that
is not valid TOML is left out and only produces a warning.

`line` in `used` and `possibly_unused` is the line number in
`requirements.txt`. For `pyproject.toml` entries it is always `0`, because
`tomllib` gives no line numbers: treat `0` as "no line number available", not
as a real line.

## Scanner rules

* Skipped directories: hidden ones (`.git`, `.venv`, ...), `venv`, `env`,
  `__pycache__`, `site-packages`, `build`, `dist`, `node_modules`, `*.egg-info`.
* Not external: relative imports, `__future__`, standard library
  (`sys.stdlib_module_names` of the running Python), and the repository's own
  modules (every `.py` file name and every directory containing `.py` files).
* Files with syntax errors or invalid UTF-8 are skipped with a warning.

## Import visitor (AI-assisted activity 2)

`src/reqtainer/visitor.py` (drafted by Gemini in activity 2, checked against
tests written first) provides

```python
from .records import ImportRecord

def collect_imports(source: str, filename: str) -> list[ImportRecord]: ...
```

returning every import in the file (any depth, plus `importlib.import_module`
and `__import__` calls with a string literal) and letting `SyntaxError`
propagate. If the file is missing, every command exits 2 with
`error: import visitor not available`.

```python
from .records import ImportRecord

def collect_imports(source: str, filename: str) -> list[ImportRecord]: ...
```

returning every import in the file (any depth, plus `importlib.import_module`
and `__import__` calls with a string literal) and letting `SyntaxError`
propagate. Until it exists, every command exits 2 with
`error: import visitor not available`, and the CLI tests that need it are skipped.

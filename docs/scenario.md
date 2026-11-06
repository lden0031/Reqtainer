# Scenario design and expected results

> **Baseline integrity:** This file and `scenario/expected.json` contain the ground truth and the expected ReqTainer results. They were kept local and uncommitted until the baseline (`docs/baseline-log.md`) and the ReqTainer run (`docs/reqtainer-log.md`) were recorded. The expected values were written on 2026-11-02 and were not changed after either run; only status notes (C08 and the validation section) were updated.

## The scenario

`scenario/` is a small, newly written Python 3.12 media-catalog application inspired by the team proposal. A new maintainer processes offline photos, extracts metadata, generates thumbnails and exports a deterministic JSON file. Python requirements and a checked-in Dockerfile have become stale. The tests use real application behavior and temporary input data. No uploaded photos, GPS data, API keys or network requests are included.

The three synthetic PNGs are generated without EXIF or personal metadata. The normal run is `python -m media_catalog --input samples --output output` from inside `scenario/`. It should create three records and thumbnails of `128x72`, `72x128`, and `128x128`. `thumbnail_path` is relative to `output/`. A thumbnail keeps the complete original filename and adds `.thumb.png` (for example, `landscape.png` produces `thumbnails/landscape.png.thumb.png`), so `a.jpg` and `a.png` cannot overwrite each other. An invalid `.png` with incorrect MIME is skipped; corrupt images with a valid PNG header are skipped after decoding fails. Unsupported filename extensions are not processed. `file` is called through `subprocess`; ReqTainer does **not** infer executable dependencies from subprocess calls.

## Ground truth

- Runtime Python distributions: **Pillow, pydantic, orjson, rich**.
- Test-only distribution: **pytest**.
- System dependency: **file**, documented as an explicit apt-get installation in the README.
- The current `requirements.txt` fails to declare **pydantic** and **orjson**, and retains **requests** and **colorama** without code usage.
- The exporter deliberately calls `importlib.import_module("orjson")` with a fixed string literal. This is a simulated string-based dynamic-import case required for the evaluation, not a fully configurable plugin system. The exporter has no JSON fallback: `orjson` is required at export time.
- `PIL` is the import namespace of the valid **Pillow** distribution. ReqTainer does not have a mapping table and will treat them as two different dependencies.
- `rich>=13.0` in requirements.txt and `rich>=12.0` in pyproject.toml conflict textually; ReqTainer keeps the former.

## Individual cases

| Case | Source | Genuine issue | Expected ReqTainer result |
|---|---|---|---|
| C01 | `media_catalog/validation.py:5` | pydantic is required at runtime, but was omitted from requirements.txt | Missing `pydantic` (runtime); also recorded in test scope. |
| C02 | `media_catalog/export.py:11` | orjson is required at export time but omitted from requirements.txt | Missing `orjson` (runtime, `importlib` kind). Static baseline behavior must be observed, not assumed. |
| C03 | `media_catalog/images.py:9`, `requirements.txt:1` | Pillow is correctly declared and used; its import namespace is PIL. | **Known false positive:** missing `PIL` + possibly unused `Pillow`; generated `PIL` is not installable as the intended Pillow package. |
| C04 | `requirements.txt:3` | requests is not imported in this offline service | Possibly unused `requests`. |
| C05 | `requirements.txt:4` | colorama is not imported; rich is used for CLI status instead | Possibly unused `colorama`. |
| C06 | `tests/test_catalog.py:9` | pytest is needed for tests, not for production runtime | Missing `pytest` with test scope; default generated list comments it out; `requirements --include-tests` includes it. |
| C07 | `requirements.txt:2`, `pyproject.toml:6` | rich is used by the CLI but the two dependency sources disagree | Warning on different version declarations; `rich>=13.0` wins and is listed once. |
| C08 | `README.md:18` | image MIME detection executes the external file command; README documents Linux installation | README contains `sudo apt-get install -y file` (including `sudo`); the generated Dockerfile should install `file`. Verified in the ReqTainer run on 2026-11-06: README extraction found `file` and the generated Dockerfile installs it. |
| C09 | `Dockerfile:1` | the initial Dockerfile lacks an apt-get installation for file and uses stale Python dependency declarations | Manual old/new Dockerfile comparison only; ReqTainer does not analyse the original Dockerfile. |

## Check expectations

- Run `PYTHONPATH=src python -m reqtainer check scenario --format json` from the parent repository (or use the installed ReqTainer CLI). Expected exit: **1** due to runtime missing dependencies; `--include-tests` still exits 1 here.
- `check` reports four missing import names (`orjson`, `PIL`, `pydantic`, `pytest`), three possibly unused declarations (`Pillow`, `requests`, `colorama`), one used declaration (`rich>=13.0`) and one conflicting-declaration warning.
- It scans **7** Python files; `pytest` is `test` scope, while `PIL` and `pydantic` appear in runtime and test locations and are runtime-scope missing.
- `requirements` emits `orjson`, `PIL`, `pydantic`, `rich>=13.0` as active lines, `pytest` as a test-only comment, and the three possibly unused declarations as comments. With `--include-tests`, `pytest` becomes an active line.
- Compare JSON fields, not the entire raw report: `repo` and `declared_sources` contain absolute or invocation-dependent paths. Each import `file` is relative to scenario root. File locations, kinds and scopes are preserved in `scenario/expected.json`.
- The original Dockerfile is **not** scanned for system packages. It does not have an apt-get installation of `file`. The new Dockerfile needs `file`; the Dockerfile generated in the ReqTainer run on 2026-11-06 installs it with `apt-get install -y --no-install-recommends file` (see `docs/reqtainer-log.md`).

## Fair baseline and evaluation

1. Save the expected answers locally before the baseline; do not give Yang Li Shen `expected.json` or this file until his baseline is complete.
2. Let Yang Li Shen follow the published proposal workflow with pipreqs/deptry, a normal read of README, and normal manual troubleshooting. Do not force a particular order of failures or deny source-code inspection.
3. Record **initial static detection** independently from **eventual successful repair**. A runtime exception may reveal `orjson` even when a static tool does not.
4. Record elapsed wall time, manual commands/steps, Docker build/run iterations, errors and manual corrections on each side. Do not prejudge pipreqs or deptry results.
5. Count the `PIL`/`Pillow` naming mismatch as an actual ReqTainer limitation. A generated requirements file with `PIL` requires manual correction; include that work and time in the evaluation.
6. Use the same unchanged initial scenario for both methods. Only after the baseline is fixed may this file and expected.json be pushed.

## Validation and known limits

- Locally validated with Python 3.13.5 on this authoring environment (Python 3.12 and Docker are **not** installed here). The application processed all 3 samples; 7 scenario tests passed. ReqTainer test suite at that time (2026-11-02): 77 passed, 2 skipped.
- The baseline and ReqTainer runs later built and ran the scenario in `python:3.12-slim` (Python 3.12.16): the program catalogued 3 images and 7 tests passed. The baseline's run 2 showed that `python:3.12-slim` does not include `file`.
- ReqTainer `check scenario` completed with expected exit code 1 and structured missing/unused/warning results. This code does **not** determine Linux command execution dependencies by inspecting subprocess calls.
- `rich` has a declared version conflict; exact installed versions/compatibility are not validated offline. Direct and alias-based dynamic imports have the visitor limitations already documented by the team.

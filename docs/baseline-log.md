# Baseline run log (Yang Li Shen)

Run **before** opening `docs/scenario.md` or any expected output, and before
running ReqTainer on the scenario. Yang Li Shen had not seen the
scenario design, contents or expected answers before this run.

- Date: 2026-11-05
- Scenario: `scenario/` on `master` at commit `44a9a31` (merge of `feature/scenario`; last scenario commit `69b1484`), copied to `~/baseline-run`
- Machine / Python version: Windows 11 + WSL (Ubuntu), host Python 3.12.14; container `python:3.12-slim` (Python 3.12.16)
- Tools and versions: pipreqs 0.4.13, deptry 0.25.1, Docker 29.1.3 (client) / Docker Desktop 4.84.0 (engine 29.6.2)
- Docker cache: Yang Li Shen ran `docker image rm` and `docker builder prune -af` before the recording started (self-reported, not in the recording). The output of build 1 is consistent with this: it downloaded the Python base image layers and ran every application step without cache, so the download is included in the time.
- Start time: 12:29:24
- End time: 13:11:01

End condition (the same for the ReqTainer run): in the container,
`docker run --rm <image>` (the image's default command, which catalogues
`samples`) exits without error, and `python -m pytest tests/` passes. Tests
are mounted from the host with `-v "$PWD/tests:/app/tests"`, not copied into
the image; pytest is installed in the image with a separate
`RUN python -m pip install --no-cache-dir pytest==8.3.5`.

## Steps

Times with seconds come from `log` lines written during the run. Times marked
`~` are read from the terminal recording (`baseline-session.log`, made with
`script`; it holds two sessions, from 12:27:57 and from 12:41:09 to 13:11:04)
and the order of commands in it. Tool output is summarised.

| # | Time | Action (command or manual step) | Result / error seen | Build or run? |
|---|---|---|---|---|
| 1 | 12:32:49 | `pipreqs . --ignore .venv,tests --savepath /tmp/pipreqs-out.txt` | Warnings show Pillow 13.0.0, pydantic 2.14.2, rich 15.0.0 resolved on PyPI; the saved `pipreqs-out.txt` lists exactly these three | - |
| 1b | ~12:32 | `deptry . -rt requirements.txt` | `Error: No such option '-r'` | - |
| 2 | 12:33:08 | `deptry . --requirements-files requirements.txt` | DEP001: `PIL` and `pydantic` imported but not declared; assumed module name for `rich`; no unused packages reported (deptry compared against `pyproject.toml`, not `requirements.txt`; see Follow-up checks) | - |
| 3 | ~12:38 | Read README by hand | Python 3.12, `apt-get install file`, run and test commands | - |
| - | ~12:38 to 12:43:37 | Incident: README pasted into a logging command; the shell tried to run the backquoted words in it and the `script` recording stopped; terminal restarted and recording resumed at 12:41:09. Checked afterwards with `ls -la ~/baseline-run` (no new files; all still timestamped 12:26) and `docker images` (no images), in a separate terminal at 12:39 to 12:40 that was not recorded; the recording shows no `sudo` password prompt and no `pip install` outside Docker | about 5 minutes lost | - |
| 4 | 12:45 to 12:47 | Edit requirements.txt: add `Pillow==13.0.0`, `pydantic==2.14.2`, `rich==15.0.0`; remove `requests`, `colorama` | Only partly saved: build 1 still installed requests and colorama and not pydantic (found at run 1) | - |
| 5 | 12:49:12 | Decide to build with the scenario's own Dockerfile, unchanged | | - |
| 6 | ~12:49 | `docker build -t baseline .` | Build OK, 16.5 s (includes base image download) | Build 1 |
| 7 | ~12:50 | `docker run --rm baseline` | `ModuleNotFoundError: pydantic` (step 4 not saved) | Run 1 |
| 8 | 12:54:18 | Edit requirements.txt again and save | | - |
| 9 | ~12:56 | `docker build -t baseline .` | Build OK, 13.1 s | Build 2 |
| 10 | ~12:58 | `docker run --rm baseline` | Error: the `file` command is not installed | Run 2 |
| 11 | ~12:58 | Edit Dockerfile: `apt-get install -y --no-install-recommends file` | | - |
| 12 | ~12:59 | `docker build -t baseline .` | Build OK, 16.2 s | Build 3 |
| 13 | ~13:00 | `docker run --rm baseline` | `ModuleNotFoundError: orjson`, loaded in `media_catalog/export.py` line 11 by `importlib.import_module("orjson")`; reported by neither pipreqs nor deptry | Run 3 |
| 14 | 13:01:30 | Edit requirements.txt: add `orjson` | | - |
| 15 | 13:01:44 | `docker build -t baseline .` | Build OK, 15.5 s | Build 4 |
| 16 | 13:03:57 | `docker run --rm baseline` | OK: "Catalogued 3 image(s) into output/catalog.json" | Run 4 |
| 17 | ~13:04 | `docker run --rm baseline python -m pytest tests/` | `No module named pytest` | Run 5 |
| 18 | 13:06:19 | Edit Dockerfile: `RUN python -m pip install --no-cache-dir pytest==8.3.5` | | - |
| 19 | 13:07:04 | `docker build -t baseline .` | Build OK, 4.8 s | Build 5 |
| 20 | ~13:08 | `docker run ... python -m pytest` with `tests/`, `./tests/`, `tests` | `file or directory not found`: tests are not in the image | Runs 6 to 8 |
| 21 | ~13:09 | `docker run --rm baseline ls -la /app` | Image holds only `media_catalog/`, `requirements.txt`, `samples/` | Run 9 |
| 22 | 13:10:40 | `docker run --rm -v "$PWD/tests:/app/tests" baseline python -m pytest tests/` | 7 passed | Run 10 |
| 23 | 13:11:01 | END | Both end conditions met | - |

Notes on `baseline-steps.txt`: the line at 13:11:04 is a duplicate of the
12:43:37 INCIDENT line. It was part of commands pasted together at 12:43,
which only ran after `script` exited. Lines that copy whole tool output were
summarised in the table above.

Counting runs: the recording shows the `file` error text more than once, but
only the first (after build 2) is program output. The other copies are the
shell redrawing an earlier multi-line `log` command while it was being
edited from history (they appear in the middle of line-editing sequences and
are not followed by a new prompt).

## Follow-up checks after the run (not timed)

These were done after END to explain the deptry results; they are not part
of the baseline time or step counts.

- Which file deptry read: with the scenario's `pyproject.toml` present, deptry
  0.25.1 used its `[project].dependencies` (only `rich>=12.0`) and ignored
  `--requirements-files requirements.txt`. With `pyproject.toml` removed,
  deptry reported `DEP002` for both `requests` and `colorama` (checked by
  Deng Lingsha on the scenario).
- Why deptry missed `orjson`: on a small test repository, deptry 0.25.1
  reported `importlib.import_module("x")` with a string literal only when the
  call is a statement on its own, at module level or inside a function. When
  the result is assigned (`m = importlib.import_module("x")`) or returned, it
  was not reported. In the scenario the result is assigned:
  `json_backend = importlib.import_module("orjson")` in `export_json()` in
  `media_catalog/export.py`.

## Totals

- Wall-clock time: 41 min 37 s (about 36 min without the incident)
- Manual steps: 8. Definition, used for both runs: each tool run or reading step that produced a decision (pipreqs, deptry, README; the failed deptry attempt not counted) plus each file edit session (requirements.txt 3, Dockerfile 2). Builds, container runs and the incident are counted separately. The first two builds used the scenario's Dockerfile unchanged.
- Build-and-run iterations: 5 builds (66.1 s of build time in total)
- Container runs: 10 (4 of the default command, 5 of pytest, 1 to inspect the image)
- Final test result: 7 passed

## Final outputs

- requirements.txt produced:

```
Pillow==13.0.0
rich==15.0.0
pydantic==2.14.2
orjson
```

- Dockerfile produced (exact file used for build 5):

```
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends \
    file \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir -r requirements.txt
RUN python -m pip install --no-cache-dir pytest==8.3.5
COPY media_catalog/ ./media_catalog/
COPY samples/ ./samples/
CMD ["python", "-m", "media_catalog", "--input", "samples", "--output", "output"]
```

- Packages found by pipreqs: Pillow, pydantic, rich
- Packages found by deptry: PIL (Pillow) and pydantic missing. It reported no unused packages because it checked the imports against `pyproject.toml` (which declares only `rich`), not against `requirements.txt`, despite `--requirements-files`; it did not check `requests` or `colorama` at all (see Follow-up checks).
- Runtime dependency found only by running the program: `orjson` (imported with `importlib.import_module("orjson")`; added unpinned, build 4 installed orjson 3.13.0)
- Test environment issues found when running the tests: the image built up to build 4 had no pytest, so it was added to the Dockerfile for build 5; `tests/` is not copied into the image and was mounted from the host for the final test run
- Non-Python prerequisite stated in the README: the `file` system utility. It was not added at first; run 2 failed because it was missing, and it was then added to the Dockerfile
- Packages removed by hand: `requests`, `colorama`, because they were not in the pipreqs list. Not checked further; the program and the tests then ran without them.

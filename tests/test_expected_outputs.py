"""Compare ReqTainer's output with the expected output of each test repository.

Every ``expected.json`` under ``scenario/`` and ``tests/fixtures/<name>/`` is
picked up automatically, so adding a fixture with its expected.json adds its
tests without changing this file. For each one, ReqTainer is run on a copy
of the repository (never on the original):

* test_check:        ``python -m reqtainer check --format json`` against
                     ``expected_reqtainer_check`` (eight fields and the exit code)
* test_requirements: ``python -m reqtainer requirements`` against
                     ``expected_reqtainer_requirements.default``
* test_readme:       ``src/reqtainer.sh --generate-docker`` against
                     ``expected_readme`` (only for files that have it)

The expected outputs are written by hand from the repository files, before
the tool is run on them (scenario: Deng Lingsha; fixtures: Yang Li Shen, as
the checker of AI-assisted activity 3).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
TOOL = SRC / "reqtainer.sh"

# Fields of `check --format json` that are compared. "repo" and
# "declared_sources" hold invocation-dependent paths and are left out.
CHECK_FIELDS = ["files_scanned", "external", "used", "missing", "possibly_unused",
                "warnings", "note", "local_modules"]

# Known mismatches that cannot be fixed before submission: {(case id, test): reason}.
# A case listed here is marked xfail, so it is still run and reported, and
# master keeps passing. Every entry must also be listed in the README's
# Limitations and in docs/ai-use.md (activity 3). Example:
#   ("edge-case-zoo", "check"): "alias call to importlib is not detected (visitor limitation)",
KNOWN_LIMITATIONS: dict[tuple[str, str], str] = {}


def _cases() -> list[tuple[str, Path]]:
    found = []
    if (ROOT / "scenario" / "expected.json").is_file():
        found.append(("scenario", ROOT / "scenario"))
    fixtures = ROOT / "tests" / "fixtures"
    if fixtures.is_dir():
        for folder in sorted(p for p in fixtures.iterdir() if p.is_dir()):
            if (folder / "expected.json").is_file():
                found.append((folder.name, folder))
    return found


CASES = _cases()


def _load(repo: Path) -> dict:
    return json.loads((repo / "expected.json").read_text(encoding="utf-8"))


def _params(test: str, needs: str):
    """pytest params for every case whose expected.json has the key `needs`."""
    params = []
    for case_id, repo in CASES:
        if needs not in _load(repo):
            continue
        marks = []
        reason = KNOWN_LIMITATIONS.get((case_id, test))
        if reason:
            marks.append(pytest.mark.xfail(reason=reason, strict=True))
        params.append(pytest.param(repo, id=case_id, marks=marks))
    return params


def _copy(repo: Path, tmp_path: Path) -> Path:
    """A fresh copy of the repository, without its expected.json."""
    copy = tmp_path / repo.name
    shutil.copytree(repo, copy, ignore=shutil.ignore_patterns("expected.json", "__pycache__"))
    return copy


def _python(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(SRC))
    return subprocess.run([sys.executable, "-m", "reqtainer", *args], env=env,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True)


def _differences(expected: dict, actual: dict, fields: list[str]) -> list[str]:
    lines = []
    for field in fields:
        if field not in expected:
            continue
        if actual.get(field) != expected[field]:
            lines.append(f"{field}:\n  expected: {json.dumps(expected[field])}\n"
                         f"  actual:   {json.dumps(actual.get(field))}")
    return lines


@pytest.mark.parametrize("repo", _params("check", "expected_reqtainer_check"))
def test_check(repo: Path, tmp_path: Path) -> None:
    expected = _load(repo)["expected_reqtainer_check"]
    result = _python("check", str(_copy(repo, tmp_path)), "--format", "json")
    assert result.returncode in (0, 1), f"check failed:\n{result.stderr}"
    actual = json.loads(result.stdout)

    problems = _differences(expected, actual, CHECK_FIELDS)
    if "expected_check_exit_code_default" in expected:
        if result.returncode != expected["expected_check_exit_code_default"]:
            problems.append(f"exit code:\n  expected: {expected['expected_check_exit_code_default']}\n"
                            f"  actual:   {result.returncode}")
    assert not problems, "check output differs from expected.json:\n" + "\n".join(problems)


@pytest.mark.parametrize("repo", _params("requirements", "expected_reqtainer_requirements"))
def test_requirements(repo: Path, tmp_path: Path) -> None:
    expected = _load(repo)["expected_reqtainer_requirements"]["default"]
    result = _python("requirements", str(_copy(repo, tmp_path)))
    assert result.returncode == 0, f"requirements failed:\n{result.stderr}"
    assert result.stdout == expected, (
        "generated requirements.txt differs from expected.json:\n"
        f"--- expected ---\n{expected}--- actual ---\n{result.stdout}")


def _read_dockerfile(text: str) -> dict:
    """The parts of a generated Dockerfile that come from the README."""
    lines = text.splitlines()
    version = None
    match = re.fullmatch(r"FROM python:(.+)-slim", lines[0].strip()) if lines else None
    if match:
        version = match.group(1)

    packages: list[str] = []
    for i, line in enumerate(lines):
        if line.startswith("RUN apt-get update") and i + 1 < len(lines):
            packages = lines[i + 1].strip().rstrip("\\").split()
            break

    run_command = None
    for line in lines:
        if line.startswith("CMD "):
            cmd = json.loads(line[len("CMD "):])
            assert cmd[:2] == ["python", "-m"], f"unexpected CMD: {line}"
            run_command = " ".join(cmd[2:])
            break
    return {"system_packages": packages, "python_version": version, "run_command": run_command}


@pytest.mark.parametrize("repo", _params("readme", "expected_readme"))
def test_readme(repo: Path, tmp_path: Path) -> None:
    expected = dict(_load(repo)["expected_readme"])
    if isinstance(expected.get("run_command"), str):
        expected["run_command"] = " ".join(expected["run_command"].split())
    copy = _copy(repo, tmp_path)
    result = subprocess.run(["bash", str(TOOL), "--generate-docker", str(copy), "--force"],
                            stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert result.returncode == 0, f"--generate-docker failed:\n{result.stderr}"
    actual = _read_dockerfile((copy / "Dockerfile").read_text(encoding="utf-8"))

    problems = _differences(expected, actual, ["system_packages", "python_version", "run_command"])
    assert not problems, "generated Dockerfile differs from expected_readme:\n" + "\n".join(problems)

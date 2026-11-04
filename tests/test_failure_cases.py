"""CLI regression tests for invalid paths and dependency declaration files.

These exercise the public ``python -m reqtainer`` interface, rather than
calling the declaration parser directly, so they also check exit status,
stderr warnings, and the JSON fields consumed by the Bash wrapper.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


SRC = Path(__file__).resolve().parents[1] / "src"
HAS_VISITOR = importlib.util.find_spec("reqtainer.visitor") is not None
needs_visitor = pytest.mark.skipif(
    not HAS_VISITOR, reason="visitor.py not written yet (AI activity 2)"
)


def run(*args):
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    return subprocess.run(
        [sys.executable, "-m", "reqtainer", *map(str, args)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


@needs_visitor
def test_explicit_missing_pyproject_is_exit_code_2(make_repo):
    repo = make_repo({"main.py": "import click\n"})
    proc = run("check", repo, "--pyproject", repo / "missing.toml")

    assert proc.returncode == 2
    assert "error: file not found" in proc.stderr
    assert proc.stdout == ""


@needs_visitor
def test_requirements_out_with_missing_parent_is_exit_code_2(make_repo):
    repo = make_repo({"main.py": "import click\n"})
    out = repo / "no_such_dir" / "requirements.txt"
    proc = run("requirements", repo, "--out", out)

    assert proc.returncode == 2
    assert "error: cannot write" in proc.stderr
    assert not out.exists()


@needs_visitor
def test_non_list_pyproject_dependencies_warn_and_are_ignored(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "pyproject.toml": '[project]\nname = "example"\ndependencies = "click"\n',
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    warning = "pyproject.toml: [project].dependencies is not a list, ignored"
    assert proc.returncode == 1
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    assert data["declared_sources"] == [str(repo / "pyproject.toml")]
    assert [item["package"] for item in data["missing"]] == ["click"]


@needs_visitor
def test_non_string_pyproject_dependency_warns_but_valid_one_is_used(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "pyproject.toml": '[project]\nname = "example"\ndependencies = [1, "click"]\n',
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    warning = "pyproject.toml: skipped unrecognised dependency 1"
    assert proc.returncode == 0
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    assert [item["package"] for item in data["used"]] == ["click"]
    assert data["missing"] == []


@needs_visitor
def test_non_utf8_requirements_warn_and_are_not_declared_source(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "requirements.txt": "click\n",
    })
    (repo / "requirements.txt").write_bytes(b"cli\xffck\n")
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    assert proc.returncode == 1
    assert "warning: requirements.txt: cannot read" in proc.stderr
    assert any("requirements.txt: cannot read" in warning for warning in data["warnings"])
    assert data["declared_sources"] == []
    assert [item["package"] for item in data["missing"]] == ["click"]


@needs_visitor
def test_invalid_pyproject_warns_and_is_not_declared_source(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "pyproject.toml": "[project\ndependencies = [\n",
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    # The invalid pyproject.toml is ignored, so click is undeclared: exit 1 comes
    # from that missing dependency, not from the invalid TOML itself.
    assert proc.returncode == 1
    assert "warning: pyproject.toml: invalid TOML, ignored" in proc.stderr
    assert any("pyproject.toml: invalid TOML, ignored" in w for w in data["warnings"])
    assert data["declared_sources"] == []
    assert [item["package"] for item in data["missing"]] == ["click"]


def test_repo_file_instead_of_directory_is_exit_code_2(tmp_path):
    repo_file = tmp_path / "not_a_directory.txt"
    repo_file.write_text("not a repository\n", encoding="utf-8")
    proc = run("scan", repo_file)

    assert proc.returncode == 2
    assert "error: not a directory" in proc.stderr
    assert proc.stdout == ""


@needs_visitor
def test_pyproject_declared_dependency_has_line_zero(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "pyproject.toml": '[project]\nname = "example"\ndependencies = ["click"]\n',
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    assert proc.returncode == 0
    assert data["declared_sources"] == [str(repo / "pyproject.toml")]
    assert data["used"] == [{
        "package": "click",
        "requirement": "click",
        "source": "pyproject.toml",
        "line": 0,
    }]
    assert data["missing"] == []

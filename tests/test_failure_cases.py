"""CLI regression tests for invalid inputs and recoverable repository errors.

These exercise ``python -m reqtainer`` end to end, including the exit code,
stdout JSON, stderr warnings, and declaration-file source tracking.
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
    """Run the real command-line interface with the repository source on PYTHONPATH."""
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
    # click is missing: invalid dependency metadata alone does not force exit 1.
    assert proc.returncode == 1
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    # The TOML document was parsed successfully, even though its field was invalid.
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


@needs_visitor
def test_syntax_error_file_does_not_stop_cli_scan(make_repo):
    repo = make_repo({
        "bad.py": "def broken(:\n",
        "good.py": "import click\n",
    })
    proc = run("scan", repo)
    data = json.loads(proc.stdout)

    warning = "bad.py: skipped, syntax error on line 1"
    assert proc.returncode == 0
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    assert data["files_scanned"] == 1
    assert data["external"]["click"] == [{
        "file": "good.py", "line": 1, "scope": "runtime", "kind": "import"
    }]
    assert "bad" in data["local_modules"]


@needs_visitor
def test_non_utf8_python_file_does_not_stop_cli_scan(make_repo):
    repo = make_repo({
        "bad.py": "import rich\n",
        "good.py": "import click\n",
    })
    (repo / "bad.py").write_bytes(b"import rich\n# \xff\n")
    proc = run("scan", repo)
    data = json.loads(proc.stdout)

    warning = "bad.py: skipped, not valid UTF-8"
    assert proc.returncode == 0
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    assert data["files_scanned"] == 1
    assert list(data["external"]) == ["click"]
    assert data["external"]["click"][0]["file"] == "good.py"


@needs_visitor
def test_requirements_include_option_is_ignored_with_warning(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "requirements.txt": "-r extra.txt\n",
        "extra.txt": "click\n",
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    warning = "requirements.txt:1: skipped option line '-r extra.txt'"
    assert proc.returncode == 1
    assert f"warning: {warning}" in proc.stderr
    assert warning in data["warnings"]
    assert data["declared_sources"] == [str(repo / "requirements.txt")]
    assert [item["package"] for item in data["missing"]] == ["click"]
    assert data["used"] == []
    assert data["possibly_unused"] == []


@needs_visitor
def test_invalid_pyproject_does_not_discard_valid_requirements(make_repo):
    repo = make_repo({
        "main.py": "import click\n",
        "requirements.txt": "click==8.1.7\n",
        "pyproject.toml": "[project\ndependencies = [\n",
    })
    proc = run("check", repo)
    data = json.loads(proc.stdout)

    assert proc.returncode == 0
    assert "warning: pyproject.toml: invalid TOML, ignored" in proc.stderr
    assert any("pyproject.toml: invalid TOML, ignored" in w for w in data["warnings"])
    assert data["declared_sources"] == [str(repo / "requirements.txt")]
    assert data["used"] == [{
        "package": "click", "requirement": "click==8.1.7",
        "source": "requirements.txt", "line": 1,
    }]
    assert data["missing"] == []


@needs_visitor
def test_test_only_missing_changes_exit_with_include_tests(make_repo):
    repo = make_repo({
        "main.py": "import os\n",
        "tests/test_feature.py": "import pytest\n",
    })
    normal = run("check", repo)
    included = run("check", repo, "--include-tests")
    normal_data = json.loads(normal.stdout)
    included_data = json.loads(included.stdout)

    assert normal.returncode == 0
    assert included.returncode == 1
    assert normal.stderr == included.stderr == ""
    assert normal_data == included_data  # check's JSON does not depend on this flag
    assert normal_data["missing"] == [{
        "package": "pytest",
        "scope": "test",
        "locations": [{
            "file": "tests/test_feature.py", "line": 1,
            "scope": "test", "kind": "import",
        }],
    }]

    default_req = run("requirements", repo)
    included_req = run("requirements", repo, "--include-tests")
    assert default_req.returncode == included_req.returncode == 0
    assert "\n# pytest\n" in default_req.stdout
    assert "\npytest\n" not in default_req.stdout
    assert "\npytest\n" in included_req.stdout
    assert "\n# pytest\n" not in included_req.stdout
    assert default_req.stderr == included_req.stderr == ""


@needs_visitor
def test_empty_repository_warns_without_crashing(make_repo):
    repo = make_repo({})
    scanned = run("scan", repo)
    checked = run("check", repo)
    scan_data = json.loads(scanned.stdout)
    check_data = json.loads(checked.stdout)

    warning = "no .py files found"
    assert scanned.returncode == checked.returncode == 0
    assert scanned.stderr == checked.stderr == f"warning: {warning}\n"
    assert scan_data["files_scanned"] == 0
    assert scan_data["external"] == {}
    assert scan_data["warnings"] == [warning]
    assert check_data["files_scanned"] == 0
    assert check_data["missing"] == []
    assert check_data["possibly_unused"] == []
    assert check_data["declared_sources"] == []
    assert check_data["warnings"] == [warning]

"""End-to-end tests of `python -m reqtainer` (cli.py): output format and exit codes.

Most of these run the real import visitor, so they are skipped until
src/reqtainer/visitor.py exists (AI-assisted activity 2).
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
needs_visitor = pytest.mark.skipif(not HAS_VISITOR, reason="visitor.py not written yet (AI activity 2)")


def run(*args, stdin=None):
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    return subprocess.run([sys.executable, "-m", "reqtainer", *map(str, args)],
                          capture_output=True, text=True, env=env, input=stdin)


@needs_visitor
def test_scan_json(make_repo):
    repo = make_repo({"main.py": "import os\nimport click\n"})
    proc = run("scan", repo)
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert list(data["external"]) == ["click"]
    assert data["external"]["click"][0]["line"] == 2


@needs_visitor
def test_check_exit_code_1_when_missing(make_repo):
    repo = make_repo({"main.py": "import click\nimport rich\n",
                      "requirements.txt": "click\nnumpy\n"})
    proc = run("check", repo)
    assert proc.returncode == 1
    data = json.loads(proc.stdout)
    assert [m["package"] for m in data["missing"]] == ["rich"]
    assert [d["package"] for d in data["possibly_unused"]] == ["numpy"]


@needs_visitor
def test_check_exit_code_0_when_complete(make_repo):
    repo = make_repo({"main.py": "import click\n", "requirements.txt": "click==8.1.7\n"})
    assert run("check", repo).returncode == 0


@needs_visitor
def test_check_text_format(make_repo):
    repo = make_repo({"main.py": "import rich\n"})
    proc = run("check", repo, "--format", "text")
    assert "Missing (imported but not declared):" in proc.stdout
    assert "rich" in proc.stdout


def test_missing_repo_is_exit_code_2(tmp_path):
    proc = run("scan", tmp_path / "nope")
    assert proc.returncode == 2
    assert "not a directory" in proc.stderr


@needs_visitor
def test_explicit_requirements_file_must_exist(make_repo):
    repo = make_repo({"main.py": "import click\n"})
    proc = run("check", repo, "--requirements", repo / "missing.txt")
    assert proc.returncode == 2


@needs_visitor
def test_requirements_to_stdout(make_repo):
    repo = make_repo({"main.py": "import click\n", "requirements.txt": "click==8.1.7\nnumpy\n"})
    proc = run("requirements", repo)
    assert proc.returncode == 0
    assert "click==8.1.7" in proc.stdout and "# numpy" in proc.stdout


@needs_visitor
def test_requirements_out_refuses_to_overwrite_without_tty(make_repo, tmp_path):
    repo = make_repo({"main.py": "import click\n"})
    out = tmp_path / "out.txt"
    out.write_text("keep me\n")
    proc = run("requirements", repo, "--out", out, stdin="y\n")
    assert proc.returncode == 2
    assert "--force" in proc.stderr
    assert out.read_text() == "keep me\n"


@needs_visitor
def test_requirements_out_force_overwrites(make_repo, tmp_path):
    repo = make_repo({"main.py": "import click\n"})
    out = tmp_path / "out.txt"
    out.write_text("old\n")
    proc = run("requirements", repo, "--out", out, "--force")
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["written"] == str(out)
    assert "click" in out.read_text()


@needs_visitor
def test_warnings_go_to_stderr_not_stdout(make_repo):
    repo = make_repo({"main.py": "import click\n", "bad.py": "def x(:\n"})
    proc = run("scan", repo)
    json.loads(proc.stdout)  # stdout must stay valid JSON
    assert "warning: bad.py" in proc.stderr


@pytest.mark.skipif(HAS_VISITOR, reason="only meaningful before visitor.py exists")
def test_missing_visitor_is_reported_not_a_crash(make_repo):
    proc = run("scan", make_repo({"main.py": "import click\n"}))
    assert proc.returncode == 2
    assert "import visitor not available" in proc.stderr

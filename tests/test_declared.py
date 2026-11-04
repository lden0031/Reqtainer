"""Tests for reading declared dependencies (declared.py)."""

import pytest

from reqtainer.declared import (parse_requirement, read_declared, read_pyproject,
                                read_requirements)
from reqtainer.names import normalize


@pytest.mark.parametrize("text, name", [
    ("click==6.7", "click"),
    ("rich", "rich"),
    ("requests >= 2.0, <3", "requests"),
    ("uvicorn[standard]>=0.20", "uvicorn"),
    ("pywin32; sys_platform == 'win32'", "pywin32"),
    ("mypkg @ https://example.com/mypkg.zip", "mypkg"),
])
def test_parse_requirement(text, name):
    assert parse_requirement(text) == (name, text)


@pytest.mark.parametrize("text", ["", "https://example.com/x.zip", "pkg something", "==1.0"])
def test_parse_requirement_rejects(text):
    assert parse_requirement(text) is None


def test_normalize():
    assert normalize("Typing_Extensions") == normalize("typing-extensions") == "typing-extensions"
    assert normalize("zope.interface") == "zope-interface"


def test_read_requirements_handles_comments_options_and_continuations(tmp_path):
    path = tmp_path / "requirements.txt"
    path.write_text(
        "# runtime deps\n"
        "click==6.7  # old pin\n"
        "\n"
        "-r other.txt\n"
        "-e git+https://example.com/repo.git#egg=thing\n"
        "requests \\\n"
        "    >=2.0\n"
        "git+https://example.com/x.git\n",
        encoding="utf-8")
    warnings = []
    deps = read_requirements(path, warnings)
    assert [(d.name, d.requirement, d.line) for d in deps] == [
        ("click", "click==6.7", 2),
        ("requests", "requests >=2.0", 6),
    ]
    assert len(warnings) == 3  # -r, -e, bare URL


def test_read_pyproject(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "x"\ndependencies = ["PyYAML>=6", "rich"]\n', encoding="utf-8")
    warnings = []
    deps = read_pyproject(path, warnings)
    assert [d.name for d in deps] == ["PyYAML", "rich"]
    assert warnings == []


def test_pyproject_without_project_table(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool.black]\nline-length = 100\n", encoding="utf-8")
    assert read_pyproject(path, []) == []


def test_invalid_toml_is_a_warning_not_a_crash(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text("[project\ndependencies = [", encoding="utf-8")
    warnings = []
    assert read_pyproject(path, warnings) == []
    assert "invalid TOML" in warnings[0]


def _both_files(tmp_path, req_text, deps):
    req = tmp_path / "requirements.txt"
    req.write_text(req_text, encoding="utf-8")
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(f'[project]\nname = "x"\ndependencies = {deps}\n', encoding="utf-8")
    return req, pyproject


def test_conflicting_declarations_are_warned(tmp_path):
    req, pyproject = _both_files(tmp_path, "rich==13.0\n", '["rich>=12"]')
    warnings = []
    read_declared(req, pyproject, warnings)
    assert warnings == ["rich is declared differently: rich==13.0 (requirements.txt:1) "
                        "vs rich>=12 (pyproject.toml); using rich==13.0"]


def test_same_declaration_twice_is_not_warned(tmp_path):
    req, pyproject = _both_files(tmp_path, "rich >= 13\n", '["rich>=13"]')
    warnings = []
    read_declared(req, pyproject, warnings)
    assert warnings == []


def test_sources_lists_only_files_that_were_read(tmp_path):
    req, pyproject = _both_files(tmp_path, "rich\n", '["click"]')
    sources = []
    read_declared(req, pyproject, [], sources)
    assert sources == [req, pyproject]


def test_unreadable_requirements_is_not_a_source(tmp_path):
    req, pyproject = _both_files(tmp_path, "", '["click"]')
    req.write_bytes(b"rich\n\xff\xfe\n")  # not valid UTF-8
    warnings, sources = [], []
    read_declared(req, pyproject, warnings, sources)
    assert sources == [pyproject]
    assert "cannot read" in warnings[0]


def test_invalid_pyproject_is_not_a_source(tmp_path):
    req, pyproject = _both_files(tmp_path, "rich\n", '["click"]')
    pyproject.write_text("[project\ndependencies = [", encoding="utf-8")
    warnings, sources = [], []
    read_declared(req, pyproject, warnings, sources)
    assert sources == [req]
    assert "invalid TOML" in warnings[0]
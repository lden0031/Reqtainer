"""Tests for the scanner rules (scanner.py).

The import visitor is replaced by the fake_collector fixture, so these tests
check only the scanner's own decisions: which directories are walked, which
files are test code, and which imports count as external. Tests for the
visitor itself belong in tests/test_visitor.py (AI-assisted activity 2).
"""

from pathlib import Path

import pytest

from reqtainer.records import ImportRecord
from reqtainer.scanner import file_scope, is_external, scan_repository, top_level


def test_stdlib_and_future_are_not_external():
    assert not is_external("os", set())
    assert not is_external("json", set())
    assert not is_external("tomllib", set())
    assert not is_external("__future__", set())
    assert is_external("requests", set())


def test_local_module_is_not_external():
    assert not is_external("helpers", {"helpers"})


@pytest.mark.parametrize("record, expected", [
    (ImportRecord("rich.console", 0, 1, "from"), "rich"),
    (ImportRecord("yaml", 0, 1, "importlib"), "yaml"),
    (ImportRecord("", 1, 1, "from"), None),               # from . import x
    (ImportRecord("utils", 2, 1, "from"), None),          # from ..utils import x
    (ImportRecord(".plugins", 0, 1, "importlib"), None),  # import_module(".plugins", pkg)
])
def test_top_level(record, expected):
    assert top_level(record) == expected


@pytest.mark.parametrize("path, scope", [
    ("app/main.py", "runtime"),
    ("tests/test_app.py", "test"),
    ("tests/helpers.py", "test"),
    ("app/test_util.py", "test"),
    ("app/util_test.py", "test"),
    ("conftest.py", "test"),
    ("testing_tools.py", "runtime"),
])
def test_file_scope(path, scope):
    assert file_scope(Path(path)) == scope


def test_scan_keeps_external_and_drops_the_rest(make_repo, fake_collector):
    repo = make_repo({"app/__init__.py": "", "app/main.py": "", "app/helpers.py": "",
                      "app/config.py": "", "tools.py": ""})
    collect = fake_collector({
        "app/main.py": [("os", 0, 1, "import"), ("requests", 0, 2, "import"),
                        ("rich.console", 0, 3, "from"), ("app", 0, 4, "from"),
                        ("", 1, 5, "from"), ("__future__", 0, 6, "from")],
        "app/helpers.py": [("json", 0, 1, "import"), ("yaml", 0, 7, "importlib")],
        "tools.py": [("app.main", 0, 1, "import"), ("helpers", 0, 2, "import")],
    })
    result = scan_repository(repo, collect)
    assert list(result.external) == ["requests", "rich", "yaml"]
    loc = result.external["requests"][0]
    assert (loc.file, loc.line, loc.scope, loc.kind) == ("app/main.py", 2, "runtime", "import")
    assert result.files_scanned == 5


def test_scan_skips_virtualenvs_caches_and_hidden_dirs(make_repo, fake_collector):
    repo = make_repo({
        "main.py": "",
        ".venv/lib/site-packages/brotli/__init__.py": "",
        "venv/x.py": "",
        "__pycache__/x.py": "",
        "build/lib/x.py": "",
        ".git/hooks/x.py": "",
        "pkg.egg-info/x.py": "",
    })
    seen = []
    collect = fake_collector({})

    def recording(source, filename):
        seen.append(filename)
        return collect(source, filename)

    scan_repository(repo, recording)
    assert seen == ["main.py"]


def test_local_modules_include_files_and_package_dirs(make_repo, fake_collector):
    repo = make_repo({"src/media/__init__.py": "", "src/media/thumbs.py": "", "run.py": ""})
    result = scan_repository(repo, fake_collector({}))
    assert {"src", "media", "thumbs", "run"} <= set(result.local_modules)
    assert "__init__" not in result.local_modules


def test_test_scope_is_recorded(make_repo, fake_collector):
    repo = make_repo({"main.py": "", "tests/test_main.py": ""})
    collect = fake_collector({
        "main.py": [("click", 0, 1, "import")],
        "tests/test_main.py": [("pytest", 0, 1, "import"), ("click", 0, 2, "import")],
    })
    result = scan_repository(repo, collect)
    assert result.scopes("pytest") == {"test"}
    assert result.scopes("click") == {"runtime", "test"}


def test_syntax_error_file_is_skipped_with_warning(make_repo, fake_collector):
    repo = make_repo({"good.py": "", "bad.py": ""})
    collect = fake_collector({"good.py": [("click", 0, 1, "import")],
                              "bad.py": [("numpy", 0, 1, "import")]}, bad=("bad.py",))
    result = scan_repository(repo, collect)
    assert list(result.external) == ["click"]
    assert result.files_scanned == 1
    assert any("bad.py" in w and "syntax error" in w for w in result.warnings)


def test_non_utf8_file_is_skipped_with_warning(make_repo, tmp_path, fake_collector):
    repo = make_repo({"good.py": ""})
    (tmp_path / "latin.py").write_bytes(b"# caf\xe9\n")
    collect = fake_collector({"good.py": [("click", 0, 1, "import")],
                              "latin.py": [("numpy", 0, 1, "import")]})
    result = scan_repository(repo, collect)
    assert list(result.external) == ["click"]
    assert any("latin.py" in w and "UTF-8" in w for w in result.warnings)


def test_repository_without_python_files(make_repo, fake_collector):
    repo = make_repo({"README.md": "# nothing here\n"})
    result = scan_repository(repo, fake_collector({}))
    assert result.external == {}
    assert result.warnings == ["no .py files found"]


def test_not_a_directory_raises(tmp_path, fake_collector):
    with pytest.raises(NotADirectoryError):
        scan_repository(tmp_path / "missing", fake_collector({}))


def test_without_visitor_the_default_collector_is_missing(make_repo):
    """Until visitor.py exists, scanning without a collector fails clearly."""
    try:
        import reqtainer.visitor  # noqa: F401
    except ModuleNotFoundError:
        with pytest.raises(ModuleNotFoundError):
            scan_repository(make_repo({"main.py": ""}))
    else:
        pytest.skip("visitor.py exists")

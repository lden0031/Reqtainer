"""Tests for reconciliation and requirements.txt generation (reconcile.py)."""

from reqtainer.declared import Declared
from reqtainer.reconcile import reconcile, render_requirements
from reqtainer.scanner import Location, ScanResult


def _scan(**imports):
    """imports: name -> scope ('runtime' or 'test')."""
    scan = ScanResult(root="/repo")
    for name, scope in imports.items():
        scan.external[name] = [Location("main.py", 1, scope, "import")]
    return scan


def _dep(requirement, name=None, source="requirements.txt", line=1):
    return Declared(name or requirement.split("=")[0].split(">")[0], requirement, source, line)


def test_assignment2_case_missing_and_unused():
    """The faults we met in Assignment 2: rich missing, four packages unused."""
    scan = _scan(click="runtime", rich="runtime")
    declared = [_dep("click==6.7"), _dep("colorama==0.4.6"), _dep("requests==2.32.3"),
                _dep("numpy==2.1.3"), _dep("pandas==2.2.3")]
    rec = reconcile(scan, declared)
    assert [m.package for m in rec.missing] == ["rich"]
    assert [d.name for d in rec.possibly_unused] == ["colorama", "requests", "numpy", "pandas"]
    assert [d.name for d in rec.used] == ["click"]
    assert rec.has_missing(include_tests=False)


def test_names_are_normalised():
    rec = reconcile(_scan(typing_extensions="runtime"), [_dep("Typing-Extensions")])
    assert rec.missing == [] and rec.possibly_unused == []


def test_test_only_missing_does_not_fail_by_default():
    rec = reconcile(_scan(pytest="test"), [])
    assert rec.missing[0].scope == "test"
    assert not rec.has_missing(include_tests=False)
    assert rec.has_missing(include_tests=True)


def test_duplicate_declarations_counted_once():
    rec = reconcile(_scan(rich="runtime"),
                    [_dep("rich>=13"), _dep("rich", source="pyproject.toml", line=0)])
    assert len(rec.used) == 1 and rec.possibly_unused == []


def test_name_mismatch_is_reported_both_ways():
    """Limitation (4): yaml vs PyYAML is not resolved, and the report shows both sides."""
    rec = reconcile(_scan(yaml="runtime"), [_dep("PyYAML>=6", name="PyYAML")])
    assert [m.package for m in rec.missing] == ["yaml"]
    assert [d.name for d in rec.possibly_unused] == ["PyYAML"]


def test_render_keeps_declared_specifiers_and_comments_unused():
    scan = _scan(click="runtime", rich="runtime", pytest="test")
    declared = [_dep("click==8.1.7"), _dep("numpy==2.1.3")]
    text = render_requirements(scan, declared)
    body = [l for l in text.splitlines() if l and not l.startswith("#")]
    assert body == ["click==8.1.7", "rich"]
    assert "# pytest" in text                  # listed under "used only by tests"
    assert "# numpy==2.1.3  (requirements.txt)" in text


def test_render_include_tests():
    text = render_requirements(_scan(click="runtime", pytest="test"), [], include_tests=True)
    body = [l for l in text.splitlines() if l and not l.startswith("#")]
    assert body == ["click", "pytest"]

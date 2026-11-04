"""Command-line entry point for the Python side of ReqTainer.

    python3 -m reqtainer scan         <repo> [--format json|text]
    python3 -m reqtainer check        <repo> [--requirements F] [--pyproject F] [--include-tests] [--format ...]
    python3 -m reqtainer requirements <repo> [--requirements F] [--pyproject F] [--include-tests] [--out F] [--force]

Results go to stdout (JSON by default, for the Bash CLI); warnings and
errors go to stderr. Exit codes:

    0  success (for "check": no missing runtime dependency)
    1  "check" found at least one missing dependency
    2  bad input (missing path, unreadable option file) or output not written
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .declared import Declared, read_declared
from .reconcile import NAME_NOTE, reconcile, render_requirements
from .scanner import ScanResult, scan_repository

EXIT_OK, EXIT_MISSING, EXIT_INPUT = 0, 1, 2


class InputError(Exception):
    """Bad user input; reported on stderr with exit code 2."""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reqtainer", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, declared=True):
        p.add_argument("repo", help="path to the target repository")
        p.add_argument("--format", choices=("json", "text"), default="json")
        if declared:
            p.add_argument("--requirements", metavar="FILE",
                           help="declared requirements file (default: <repo>/requirements.txt if present)")
            p.add_argument("--pyproject", metavar="FILE",
                           help="pyproject.toml to read (default: <repo>/pyproject.toml if present)")
            p.add_argument("--include-tests", action="store_true",
                           help="treat packages imported only by tests as required")

    common(sub.add_parser("scan", help="list external imports found in the code"), declared=False)
    common(sub.add_parser("check", help="compare imports with declared dependencies"))
    req = sub.add_parser("requirements", help="generate a requirements.txt")
    common(req)
    req.add_argument("--out", metavar="FILE", help="write here instead of printing to stdout")
    req.add_argument("--force", action="store_true", help="overwrite --out without asking")
    return parser


def _option_file(given: str | None, repo: Path, default_name: str) -> Path | None:
    if given is not None:
        path = Path(given)
        if not path.is_file():
            raise InputError(f"file not found: {given}")
        return path
    path = repo / default_name
    return path if path.is_file() else None


def _scan_json(scan: ScanResult) -> dict:
    return {
        "repo": scan.root,
        "files_scanned": scan.files_scanned,
        "external": {name: [asdict(loc) for loc in locs] for name, locs in scan.external.items()},
        "local_modules": scan.local_modules,
        "warnings": scan.warnings,
    }


def _declared_json(dep: Declared) -> dict:
    return {"package": dep.name, "requirement": dep.requirement, "source": dep.source, "line": dep.line}


def _print_scan_text(scan: ScanResult) -> None:
    print(f"Scanned {scan.files_scanned} Python file(s) in {scan.root}")
    if not scan.external:
        print("No external imports found.")
    for name, locs in scan.external.items():
        where = ", ".join(f"{l.file}:{l.line}" for l in locs)
        tag = "" if "runtime" in scan.scopes(name) else " [test only]"
        print(f"  {name}{tag}  <- {where}")


def _confirm_overwrite(path: Path) -> bool:
    if not sys.stdin.isatty():
        raise InputError(f"{path} already exists; use --force to overwrite")
    print(f"{path} already exists. Overwrite? [y/N] ", end="", file=sys.stderr, flush=True)
    answer = sys.stdin.readline().strip().lower()
    return answer in ("y", "yes")


def run(args: argparse.Namespace) -> int:
    repo = Path(args.repo)
    if not repo.is_dir():
        raise InputError(f"not a directory: {args.repo}")
    try:
        scan = scan_repository(repo)
    except ModuleNotFoundError as exc:
        if exc.name != "reqtainer.visitor":
            raise
        raise InputError("import visitor not available (src/reqtainer/visitor.py is missing)") from exc

    if args.command == "scan":
        if args.format == "json":
            print(json.dumps(_scan_json(scan), indent=2))
        else:
            _print_scan_text(scan)
        _warn(scan.warnings)
        return EXIT_OK

    warnings = list(scan.warnings)
    req_file = _option_file(args.requirements, repo, "requirements.txt")
    pyproject = _option_file(args.pyproject, repo, "pyproject.toml")
    read_files: list[Path] = []
    declared = read_declared(req_file, pyproject, warnings, read_files)
    sources = [str(p) for p in read_files]

    if args.command == "check":
        rec = reconcile(scan, declared)
        if args.format == "json":
            print(json.dumps({
                **_scan_json(scan),
                "declared_sources": sources,
                "used": [_declared_json(d) for d in rec.used],
                "missing": [{"package": m.package, "scope": m.scope,
                             "locations": [asdict(l) for l in m.locations]} for m in rec.missing],
                "possibly_unused": [_declared_json(d) for d in rec.possibly_unused],
                "note": NAME_NOTE,
                "warnings": warnings,
            }, indent=2))
        else:
            _print_check_text(scan, sources, rec)
        _warn(warnings)
        return EXIT_MISSING if rec.has_missing(args.include_tests) else EXIT_OK

    # requirements
    text = render_requirements(scan, declared, args.include_tests)
    if args.out is None:
        sys.stdout.write(text)
        _warn(warnings)
        return EXIT_OK
    out = Path(args.out)
    if out.exists() and not args.force and not _confirm_overwrite(out):
        raise InputError(f"{out} not overwritten")
    try:
        out.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot write {out}: {exc.strerror}") from exc
    if args.format == "json":
        print(json.dumps({"written": str(out), "declared_sources": sources, "warnings": warnings}, indent=2))
    else:
        print(f"Wrote {out}")
    _warn(warnings)
    return EXIT_OK


def _print_check_text(scan, sources, rec) -> None:
    _print_scan_text(scan)
    print(f"Declared in: {', '.join(sources) if sources else '(no requirements.txt or pyproject.toml)'}")
    if rec.missing:
        print("Missing (imported but not declared):")
        for m in rec.missing:
            first = m.locations[0]
            tag = "" if m.scope == "runtime" else " [test only]"
            print(f"  {m.package}{tag}  first used at {first.file}:{first.line}")
    if rec.possibly_unused:
        print("Possibly unused (declared but never imported):")
        for d in rec.possibly_unused:
            print(f"  {d.requirement}  ({d.source})")
    if not rec.missing and not rec.possibly_unused:
        print("Declared dependencies match the imports.")
    print(f"Note: {NAME_NOTE}")


def _warn(warnings: list[str]) -> None:
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return run(args)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INPUT

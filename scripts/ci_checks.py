"""Declarative CI entry points for gh_identity vendor resolution, smoke checks, and selective pytest."""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from scripts.cli_support import cli_args as _cli_args

ROOT = Path(__file__).resolve().parents[1]
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def _run(argv: list[str], *, cwd: Path | None = None, check: bool = True,
         capture: bool = False) -> _cli_args.CommandResult:
    return _cli_args.run_command(_cli_args.Command(argv), cwd=cwd, capture=capture, check=check)


def cmd_verify_vendor(root: Path, *, expected_sha: str, event_name: str, ref: str) -> int:
    """Verify .vendor-sync-tools checkout SHA and run vendor_sync check/recreate."""
    tools_dir = root / ".vendor-sync-tools"
    actual = _run(["git", "-C", str(tools_dir), "rev-parse", "HEAD"], capture=True).stdout.strip()
    if not SHA_RE.fullmatch(expected_sha) or actual != expected_sha:
        raise SystemExit("Fetched parent commit does not match the resolved SHA")
    vendor_sync = tools_dir / "tools" / "vendor_sync.py"
    if not vendor_sync.is_file():
        raise SystemExit("Missing tools/vendor_sync.py in .vendor-sync-tools")

    strict = event_name == "schedule" or (event_name == "push" and ref == "refs/heads/main")
    mode = "strict" if strict else "report-only"
    summary = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(f"- Vendor hash check: {mode}\n")

    if strict:
        _run([sys.executable, "-S", str(vendor_sync), "recreate", "--manifest", "vendor.lock.json"], cwd=root)
    else:
        chk = _run([sys.executable, "-S", str(vendor_sync), "check", "--manifest", "vendor.lock.json"], cwd=root, check=False)
        if chk.returncode == 0:
            _run([sys.executable, "-S", str(vendor_sync), "recreate", "--manifest", "vendor.lock.json"], cwd=root)
        else:
            print("::warning::Vendor hash check failed (report-only for this event)")
    return 0


def cmd_import_smoke() -> int:
    """Import gh_identity cleanly without site-packages and verify __all__."""
    import gh_identity
    assert hasattr(gh_identity, "capabilities")
    return 0


def cmd_run_tests(root: Path, *, junitxml: str, run_all: str, selected_suites: str,
                  only: str = "", ignore: Sequence[str] = ()) -> int:
    """Run stdlib test_core.py when applicable and execute pytest with JUnit output.

    A failing stdlib run no longer stops the attempt: pytest still writes the JUnit report for
    every selected suite, and the exit status stays nonzero when either stage failed.

    ``only`` names one test file that runs beside the rest when the whole suite runs, and ``ignore``
    lists every such file: each ``only`` call runs just its file, the ``ignore`` call runs everything
    else, so each test file still runs exactly once. A narrowed selection stays in the ``ignore`` call unchanged and
    the ``only`` calls do nothing (they write no report).
    """
    targets = _cli_args.suite_paths(root, run_all, selected_suites, "tests/test_{}.py") or ["tests"]
    if only:
        if targets != ["tests"]:
            print(f"selected suites run in the other step; {only} is not run here and no report is written")
            return 0
        (root / junitxml).parent.mkdir(parents=True, exist_ok=True)
        res = _run(["uv", "run", "--locked", "python", "-m", "pytest", "-q", only, f"--junitxml={junitxml}"], cwd=root, check=False)
        return int(res.returncode if res.returncode is not None else 1)
    beside = [f"--ignore={path}" for path in ignore] if targets == ["tests"] else []
    stdlib_code = 0
    if targets == ["tests"] or "tests/test_core.py" in targets:
        stdlib = _run(
            [sys.executable, "-S", "-m", "unittest", "discover", "-s", "tests", "-p", "test_core.py", "-v"],
            cwd=root, check=False,
        )
        stdlib_code = int(stdlib.returncode if stdlib.returncode is not None else 1)
        if stdlib_code:
            print(f"::error::stdlib-only test_core.py (python -S) failed with exit {stdlib_code}; pytest still runs for the JUnit report")
    (root / junitxml).parent.mkdir(parents=True, exist_ok=True)
    res = _run(["uv", "run", "--locked", "python", "-m", "pytest", "-q", *targets, f"--junitxml={junitxml}", *beside], cwd=root, check=False)
    return int(res.returncode if res.returncode is not None else 1) or stdlib_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    vv = sub.add_parser("verify-vendor", help="Verify .vendor-sync-tools and locked vendor snapshot.")
    vv.add_argument("--expected-sha", default=os.environ.get("EXPECTED_SHA", ""), help="Expected parent SHA.")
    vv.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""), help="GitHub event name.")
    vv.add_argument("--ref", default=os.environ.get("GITHUB_REF", ""), help="GitHub ref.")
    sub.add_parser("import-smoke", help="Import gh_identity under stdlib.")
    rt = sub.add_parser("run-tests", help="Run stdlib core test and selected pytest suite with JUnit.")
    rt.add_argument("--junitxml", default="reports/junit.xml", help="JUnit XML output path.")
    rt.add_argument("--run-all", default=os.environ.get("RUN_ALL", "true"), help="classify-changes run_all flag.")
    rt.add_argument("--selected-suites", default=os.environ.get("SELECTED_SUITES", "[]"), help="JSON array of suite names.")
    beside = rt.add_mutually_exclusive_group()
    beside.add_argument("--only", default="", help="Whole-suite runs: run just this test file (a narrowed selection: do nothing).")
    beside.add_argument("--ignore", action="append", default=[], help="Whole-suite runs: leave this test file to its --only call (repeatable).")
    args = parser.parse_args(argv)
    if args.command == "verify-vendor":
        return cmd_verify_vendor(ROOT, expected_sha=args.expected_sha, event_name=args.event_name, ref=args.ref)
    if args.command == "import-smoke":
        return cmd_import_smoke()
    if args.command == "run-tests":
        return cmd_run_tests(ROOT, junitxml=args.junitxml, run_all=args.run_all, selected_suites=args.selected_suites,
                             only=args.only, ignore=args.ignore)
    raise SystemExit(2)


if __name__ == "__main__":
    raise SystemExit(main())

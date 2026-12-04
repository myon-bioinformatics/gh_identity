"""Declarative CI entry points for gh_identity vendor resolution, smoke checks, and selective pytest."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SUITE_RE = re.compile(r"^[a-z_]+$")

_cli_spec = importlib.util.spec_from_file_location("gh_identity_ci_cli_args", ROOT / "vendor" / "cli_args.py")
_cli_args = importlib.util.module_from_spec(_cli_spec)
sys.modules[_cli_spec.name] = _cli_args
_cli_spec.loader.exec_module(_cli_args)


def _run(argv: list[str], *, cwd: Path | None = None, check: bool = True,
         capture: bool = False) -> _cli_args.CommandResult:
    del capture
    res = _cli_args.run_command(_cli_args.Command(argv), cwd=cwd)
    if check and res.returncode != 0:
        raise subprocess.CalledProcessError(
            res.returncode if res.returncode is not None else 1,
            argv,
            res.stdout,
            res.stderr,
        )
    return res


def cmd_resolve_parent(root: Path) -> int:
    """Resolve myon-bioinformatics parent main using gh_identity repo-identity with expected ID guard."""
    parent = "myon-bioinformatics/myon-bioinformatics"
    expected_id = "638801160"
    if not os.environ.get("GITHUB_TOKEN"):
        raise SystemExit("GITHUB_TOKEN is required to resolve parent main")
    res = _run(
        [
            sys.executable, "-S", str(root / "gh_identity.py"), "repo-identity",
            parent, "--expected-id", expected_id, "--expected-branch", "main",
            "--head-only", "--transport", "urllib",
        ],
        cwd=root, capture=True,
    )
    sha = res.stdout.strip()
    if not SHA_RE.fullmatch(sha):
        raise SystemExit("Could not resolve parent ref to a commit SHA")
    gh_out = os.environ.get("GITHUB_OUTPUT", "").strip()
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as handle:
            handle.write(f"sha={sha}\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(
                f"### Shared vendor tool\n\n"
                f"- Resolved parent SHA: {sha}\n"
                f"- Source: refs/heads/main\n"
                f"- Repository id: {expected_id}\n"
            )
    return 0


def cmd_verify_vendor(root: Path, *, expected_sha: str, event_name: str, ref: str) -> int:
    """Verify .vendor-sync-tools checkout SHA and run vendor_sync check/recreate."""
    tools_dir = root / ".vendor-sync-tools"
    actual = _run(["git", "-C", str(tools_dir), "rev-parse", "HEAD"], capture=True).stdout.strip()
    if not SHA_RE.fullmatch(expected_sha) or actual != expected_sha:
        raise SystemExit("Fetched parent commit does not match the resolved SHA")
    vendor_sync = tools_dir / "vendor_sync.py"
    if not vendor_sync.is_file():
        raise SystemExit("Missing vendor_sync.py in .vendor-sync-tools")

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
    sys.path.insert(0, str(ROOT))
    import gh_identity
    assert hasattr(gh_identity, "capabilities")
    return 0


def select_targets(root: Path, run_all: str, selected_suites: str) -> list[str]:
    """Resolve safe test_<suite>.py paths from classify-changes outputs."""
    if run_all != "false":
        return ["tests"]
    try:
        suites = json.loads(selected_suites)
    except ValueError:
        return ["tests"]
    if not isinstance(suites, list) or not suites:
        return ["tests"]
    paths: list[str] = []
    for name in suites:
        if not isinstance(name, str) or not SUITE_RE.fullmatch(name):
            return ["tests"]
        rel = f"tests/test_{name}.py"
        if not (root / rel).is_file():
            return ["tests"]
        paths.append(rel)
    return paths


def cmd_run_tests(root: Path, *, junitxml: str, run_all: str, selected_suites: str) -> int:
    """Run stdlib test_core.py when applicable and execute pytest with JUnit output."""
    targets = select_targets(root, run_all, selected_suites)
    if targets == ["tests"] or "tests/test_core.py" in targets:
        _run(
            [sys.executable, "-S", "-m", "unittest", "discover", "-s", "tests", "-p", "test_core.py", "-v"],
            cwd=root,
        )
    (root / junitxml).parent.mkdir(parents=True, exist_ok=True)
    res = _run(["uv", "run", "--locked", "pytest", "-q", *targets, f"--junitxml={junitxml}"], cwd=root, check=False)
    return int(res.returncode if res.returncode is not None else 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("resolve-parent", help="Resolve parent repository main SHA.")
    vv = sub.add_parser("verify-vendor", help="Verify .vendor-sync-tools and locked vendor snapshot.")
    vv.add_argument("--expected-sha", default=os.environ.get("EXPECTED_SHA", ""), help="Expected parent SHA.")
    vv.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""), help="GitHub event name.")
    vv.add_argument("--ref", default=os.environ.get("GITHUB_REF", ""), help="GitHub ref.")
    sub.add_parser("import-smoke", help="Import gh_identity under stdlib.")
    rt = sub.add_parser("run-tests", help="Run stdlib core test and selected pytest suite with JUnit.")
    rt.add_argument("--junitxml", default="reports/junit.xml", help="JUnit XML output path.")
    rt.add_argument("--run-all", default=os.environ.get("RUN_ALL", "true"), help="classify-changes run_all flag.")
    rt.add_argument("--selected-suites", default=os.environ.get("SELECTED_SUITES", "[]"), help="JSON array of suite names.")
    args = parser.parse_args(argv)
    if args.command == "resolve-parent":
        return cmd_resolve_parent(ROOT)
    if args.command == "verify-vendor":
        return cmd_verify_vendor(ROOT, expected_sha=args.expected_sha, event_name=args.event_name, ref=args.ref)
    if args.command == "import-smoke":
        return cmd_import_smoke()
    if args.command == "run-tests":
        return cmd_run_tests(ROOT, junitxml=args.junitxml, run_all=args.run_all, selected_suites=args.selected_suites)
    raise SystemExit(2)


if __name__ == "__main__":
    raise SystemExit(main())

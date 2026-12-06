"""Bootstrap the locked cli_args provider once for CI and tests."""

import runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_source = ROOT / "vendor/cli_args.py"
_load = getattr(sys.modules.get("gh_identity_cli_args"), "load_vendored", None) or runpy.run_path(str(_source))["load_vendored"]
cli_args = _load("gh_identity_cli_args", _source)  # vendored cli_args loads and source-checks itself (its README bootstrap)

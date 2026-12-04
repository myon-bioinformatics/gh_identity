"""Bootstrap the locked cli_args provider once for CI and tests."""

import importlib.util
import sys
from pathlib import Path

_NAME = "gh_identity_cli_args"
_SOURCE = (Path(__file__).resolve().parents[1] / "vendor/cli_args.py").resolve(strict=True)


def _bootstrap():
    if _NAME in sys.modules:
        module = sys.modules[_NAME]
        origin = getattr(module, "__file__", None)
        if not isinstance(origin, (str, Path)) or Path(origin).resolve() != _SOURCE:
            raise ImportError("gh_identity cli_args name belongs to another source")
        return module
    spec = importlib.util.spec_from_file_location(_NAME, _SOURCE)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load locked cli_args: {_SOURCE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[_NAME] = module
    try:
        spec.loader.exec_module(module)
        if sys.modules.get(_NAME) is not module:
            raise ImportError("cli_args changed its registered identity")
    except BaseException:
        sys.modules.pop(_NAME, None)
        raise
    return module


cli_args = _bootstrap()

"""Resolve the pinned cad-daddy engine from roark without keeping a forked copy in this repo.

Lookup order for SolidWorks COM helpers (Windows only):
  1. CAD_DADDY_ROOT environment variable (path to a cad-daddy checkout)
  2. Sibling ../cad-daddy checkout beside this roark repository
  3. Installed `solidworks.sw_instance` Python module (e.g. `pip install -e <cad-daddy>`)

The pinned repo and commit live in tools/cad/cad_daddy_pin.json.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path
from typing import Any

PIN_PATH = Path(__file__).resolve().parent / "cad_daddy_pin.json"
REPO_ROOT = Path(__file__).resolve().parents[2]


def load_pin(pin_path: Path = PIN_PATH) -> dict[str, Any]:
    data = json.loads(pin_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data.get("repo") or not data.get("commit"):
        raise ValueError(f"{pin_path}: missing required 'repo' or 'commit' field")
    return data


def find_cad_daddy_root(
    *,
    env: dict[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
) -> Path | None:
    environ = os.environ if env is None else env
    candidates: list[Path] = []
    if environ.get("CAD_DADDY_ROOT"):
        candidates.append(Path(environ["CAD_DADDY_ROOT"]).expanduser())
    candidates.append(repo_root.parent / "cad-daddy")
    for cand in candidates:
        if (cand / "solidworks" / "sw_instance.py").is_file():
            return cand.resolve()
    return None


def import_sw_instance(
    *,
    env: dict[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
    pin_path: Path = PIN_PATH,
) -> Any:
    """Import cad-daddy's sw_instance module, failing with actionable pin instructions if absent."""
    root = find_cad_daddy_root(env=env, repo_root=repo_root)
    if root is not None:
        sw_dir = str(root / "solidworks")
        if sw_dir not in sys.path:
            sys.path.insert(0, sw_dir)
        return importlib.import_module("sw_instance")
    try:
        return importlib.import_module("solidworks.sw_instance")
    except ImportError:
        pin = load_pin(pin_path)
        raise SystemExit(
            "cad-daddy SolidWorks adapter (sw_instance) not found.\n"
            f"Clone or install the pinned cad-daddy commit ({pin['repo']} @ {pin['commit'][:12]}):\n"
            "  - Set CAD_DADDY_ROOT=/path/to/cad-daddy (or place cad-daddy beside this repo), OR\n"
            "  - Install it into this Python environment: pip install -e /path/to/cad-daddy"
        ) from None

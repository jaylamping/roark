"""Resolve and pin-verify the cad-daddy engine from roark without keeping a forked copy in this repo.

Lookup order for SolidWorks COM helpers (Windows only):
  1. CAD_DADDY_ROOT environment variable (fails loudly if set to an invalid path)
  2. Sibling ../cad-daddy checkout beside this worktree OR beside the main roark checkout
  3. Installed `solidworks.sw_instance` Python module (`python -m pip install -e "/path/to/cad-daddy[windows]"`)

The pinned repo and 40-char commit SHA live in tools/cad/cad_daddy_pin.json and are verified before import
(set CAD_DADDY_ALLOW_UNPINNED=1 to bypass during local cad-daddy development).
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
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


def _main_checkout_root(repo_root: Path) -> Path | None:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3,
        ).strip()
        if out:
            common = Path(out).resolve()
            return common.parent if common.name == ".git" else None
    except Exception:
        return None
    return None


def _checkout_head_sha(root: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3,
        ).strip()
        if len(out) == 40:
            return out.lower()
    except Exception:
        pass
    dotgit = root / ".git"
    if dotgit.is_file():
        line = dotgit.read_text(encoding="utf-8", errors="ignore").strip()
        if line.startswith("gitdir:"):
            dotgit = (root / line.split(":", 1)[1].strip()).resolve()
    head = dotgit / "HEAD"
    if not head.is_file():
        return None
    ref = head.read_text(encoding="utf-8", errors="ignore").strip()
    if ref.startswith("ref:"):
        ref_name = ref.split(":", 1)[1].strip()
        ref_file = dotgit / ref_name
        if ref_file.is_file():
            sha = ref_file.read_text(encoding="utf-8", errors="ignore").strip()
            return sha.lower() if len(sha) == 40 else None
        packed = dotgit / "packed-refs"
        if packed.is_file():
            for ln in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
                if not ln.startswith("#") and ln.endswith(" " + ref_name):
                    sha = ln.split()[0]
                    return sha.lower() if len(sha) == 40 else None
        return None
    return ref.lower() if len(ref) == 40 else None


def find_cad_daddy_root(
    *,
    env: dict[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
) -> Path | None:
    environ = os.environ if env is None else env
    explicit = environ.get("CAD_DADDY_ROOT", "").strip()
    if explicit:
        cand = Path(explicit).expanduser()
        if not (cand / "solidworks" / "sw_instance.py").is_file():
            raise SystemExit(
                f"CAD_DADDY_ROOT={explicit!r} does not contain solidworks/sw_instance.py."
            )
        return cand.resolve()

    candidates: list[Path] = [repo_root.parent / "cad-daddy"]
    main_root = _main_checkout_root(repo_root)
    if main_root is not None:
        sib = main_root.parent / "cad-daddy"
        if sib not in candidates:
            candidates.append(sib)
    for cand in candidates:
        if (cand / "solidworks" / "sw_instance.py").is_file():
            return cand.resolve()
    return None


def _verify_pin_sha(root: Path, pin: dict[str, Any], environ: dict[str, str]) -> None:
    if environ.get("CAD_DADDY_ALLOW_UNPINNED") == "1":
        return
    want = str(pin["commit"]).strip().lower()
    actual = _checkout_head_sha(root)
    if actual is None:
        raise SystemExit(
            f"Could not verify git commit of cad-daddy at {root} against pinned {want[:12]}.\n"
            "Use a git checkout at the pinned commit, or set CAD_DADDY_ALLOW_UNPINNED=1 to override."
        )
    if actual != want:
        raise SystemExit(
            f"cad-daddy checkout at {root} is at {actual[:12]}, but tools/cad/cad_daddy_pin.json pins {want[:12]}.\n"
            f"Check out {want[:12]} in cad-daddy, update tools/cad/cad_daddy_pin.json, or set CAD_DADDY_ALLOW_UNPINNED=1."
        )


def _verify_loaded_module(
    mod: Any,
    pin: dict[str, Any],
    environ: dict[str, str],
    *,
    expected_root: Path | None = None,
) -> None:
    if environ.get("CAD_DADDY_ALLOW_UNPINNED", "").strip() in ("1", "true", "yes"):
        return
    mod_file = getattr(mod, "__file__", None)
    if not mod_file:
        raise SystemExit(
            "Loaded solidworks.sw_instance has no __file__; cannot verify against "
            f"tools/cad/cad_daddy_pin.json ({str(pin['commit'])[:12]}). "
            "Set CAD_DADDY_ALLOW_UNPINNED=1 to override."
        )
    pkg_root = Path(mod_file).resolve().parents[1]
    if expected_root is not None and pkg_root != expected_root.resolve():
        raise SystemExit(
            f"solidworks.sw_instance was already loaded from {pkg_root}, not pinned root {expected_root.resolve()}. "
            "Restart Python with a clean import path or set CAD_DADDY_ALLOW_UNPINNED=1 to override."
        )
    _verify_pin_sha(pkg_root, pin, environ)


def import_sw_instance(
    *,
    env: dict[str, str] | None = None,
    repo_root: Path = REPO_ROOT,
    pin_path: Path = PIN_PATH,
) -> Any:
    """Import cad-daddy's sw_instance module after verifying it matches tools/cad/cad_daddy_pin.json."""
    environ = os.environ if env is None else env
    pin = load_pin(pin_path)
    root = find_cad_daddy_root(env=environ, repo_root=repo_root)
    if root is not None:
        _verify_pin_sha(root, pin, environ)
        root_str = str(root)
        added = root_str not in sys.path
        if added:
            sys.path.append(root_str)
        try:
            mod = importlib.import_module("solidworks.sw_instance")
        finally:
            if added and root_str in sys.path:
                sys.path.remove(root_str)
        _verify_loaded_module(mod, pin, environ, expected_root=root)
        return mod
    try:
        mod = importlib.import_module("solidworks.sw_instance")
    except ModuleNotFoundError as exc:
        if exc.name not in ("solidworks", "solidworks.sw_instance"):
            raise
        raise SystemExit(
            "cad-daddy SolidWorks adapter (solidworks.sw_instance) not found.\n"
            f"Clone or install the pinned cad-daddy commit ({pin['repo']} @ {pin['commit'][:12]}):\n"
            "  - Set CAD_DADDY_ROOT=/path/to/cad-daddy (or place cad-daddy beside roark), OR\n"
            "  - Install into this Python environment: python -m pip install -e \"/path/to/cad-daddy[windows]\""
        ) from None
    _verify_loaded_module(mod, pin, environ)
    return mod

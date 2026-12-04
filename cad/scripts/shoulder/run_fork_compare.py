"""Build Fork Front + Fork Rear for Option C (268 deg re-clock) and Option A (228 deg open top) side-by-side."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build_parts.py"


def run_variant(tag: str, rev: str) -> None:
    env = os.environ.copy()
    env["LOOK"] = tag
    env["FORK_REV"] = rev
    env["SW_VISIBLE"] = "0"
    env["SW_LOG_NAME"] = f"build_log_{tag}.txt"
    print(f"================ BUILDING {tag} (FORK_REV={rev}) ================", flush=True)
    cmd = [sys.executable, str(BUILD), "fork_front", "fork_rear"]
    res = subprocess.run(cmd, cwd=str(HERE), env=env)
    if res.returncode != 0:
        raise SystemExit(f"{tag} failed with exit code {res.returncode}")


def main() -> int:
    revs = sys.argv[1:] or ["optC", "optA"]
    for rev in revs:
        run_variant(f"fork_{rev}", rev)
    print("ALL FORK COMPARISON BUILDS SUCCEEDED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

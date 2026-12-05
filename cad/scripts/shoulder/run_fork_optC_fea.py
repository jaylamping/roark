"""Run remaining fork_optC FEA cases (F2_MXn, F2_MZ, F2_STOP + bolted J_MX, J_STOP17) using fast Y-component readback."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent.parent / "_sim" / "shoulder"


def run_step(title: str, cmd: list[str], extra_env: dict[str, str]) -> None:
    env = os.environ.copy()
    env.update(extra_env)
    env["SW_VISIBLE"] = "0"
    env["FORK_REV"] = "optC"
    env["FEA_COMPS"] = "y"
    print(f"\n================ {title} ================", flush=True)
    res = subprocess.run(cmd, cwd=str(HERE), env=env)
    if res.returncode != 0:
        raise SystemExit(f"{title} failed with exit code {res.returncode}")


def main() -> int:
    SIM.mkdir(parents=True, exist_ok=True)
    if not (SIM / "fork2_fork_optC_fork_optC.SLDPRT").exists():
        run_step(
            "Combine fork_optC front + rear",
            [sys.executable, "-u", str(HERE / "fork2_fea_part.py"), "fork_optC"],
            {"FORK2_REAR_TAG": "fork_optC"},
        )
    f2_cases = ["F2_MXn", "F2_MZ", "F2_STOP"]
    run_step(
        "FEA combined fork_optC (F2_MXn, F2_MZ, F2_STOP)",
        [sys.executable, "-u", str(HERE / "fea_shoulder.py"), *f2_cases],
        {
            "FEA_FACE_CACHE": "1",
            "FEA_SOLVER": "2",
            "FEA_EL": "2.5",
            "FORK2_FEA_FILE": "fork2_fork_optC_fork_optC.SLDPRT",
        },
    )
    for c in f2_cases:
        for suf in ("", "_u"):
            src = SIM / f"{c}{suf}.npz"
            if src.exists():
                shutil.copy2(src, SIM / f"{c}_optC{suf}.npz")

    run_step(
        "Build two-body forkj_optC",
        [sys.executable, "-u", str(HERE / "fork2_fea_part.py"), "fork_optC"],
        {"FORK2_REAR_TAG": "fork_optC", "FORK2_NOCOMBINE": "1"},
    )
    j_cases = ["J_MX", "J_STOP17"]
    run_step(
        "FEA bolted joint fork_optC (J_MX, J_STOP17)",
        [sys.executable, "-u", str(HERE / "fea_shoulder.py"), *j_cases],
        {
            "FEA_FACE_CACHE": "1",
            "FEA_SOLVER": "7",
            "FEA_EL": "3.5",
            "J_CTRL": "1.5",
            "J_PRE": "400",
            "FORKJ_FEA_FILE": "forkj_fork_optC.SLDPRT",
        },
    )
    for c in j_cases:
        for suf in ("", "_u"):
            src = SIM / f"{c}{suf}.npz"
            if src.exists():
                shutil.copy2(src, SIM / f"{c}_optC{suf}.npz")

    run_step(
        "Post-process F2_* (ff_proper_post)",
        [sys.executable, "-u", str(HERE / "ff_proper_post.py"), "optC"],
        {},
    )
    run_step(
        "Post-process J_* (joint_post)",
        [sys.executable, "-u", str(HERE / "joint_post.py"), "optC"],
        {},
    )
    print("\nALL FORK_OPTC FEA CHECKS COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

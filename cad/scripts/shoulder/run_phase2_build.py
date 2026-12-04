"""Build Phase 2 shoulder parts (Drum Rev C, Rear Cap Rev 2, Flange Ring Rev 2, Pitch Cover Rev 2, Port Caps) + run Drum FEA."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAD = HERE.parent.parent
SIM = CAD / "_sim" / "shoulder"


def run_step(title: str, cmd: list[str], extra_env: dict[str, str]) -> None:
    env = os.environ.copy()
    env.update(extra_env)
    env["SW_VISIBLE"] = "0"
    env["DRUM_REV"] = "C"
    env["FORK_REV"] = "optC"
    print(f"\n================ {title} ================", flush=True)
    res = subprocess.run(cmd, cwd=str(HERE), env=env)
    if res.returncode != 0:
        raise SystemExit(f"{title} failed with exit code {res.returncode}")


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode in ("build", "build_happy_curves", "all"):
        run_step(
            "Build Phase 2 Happy Curves shoulder parts + sleek Fork Option C (OTS 25mm grommet seat)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "drum", "cap", "ring", "cover", "port_cap", "top_port_cap", "fork_front", "fork_rear"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC.txt"},
        )
    elif mode == "build_ring":
        run_step(
            "Rebuild Flange Ring Rev 2 with widened Happy Curves TRUNK_HOLE (ring)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "ring"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC_ring.txt"},
        )
    elif mode == "polish_drum_and_fea":
        run_step(
            "Rebuild sliver-free Happy Curves Drum Rev C2 (drum)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "drum"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC_drum.txt"},
        )
    elif mode == "build_forks":
        run_step(
            "Build Happy Curves sleek Fork Option C (fork_front, fork_rear)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "fork_front", "fork_rear"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC_forks.txt"},
        )
    elif mode == "build_rest":
        run_step(
            "Build remaining Phase 2 caps + sleek ear-free Fork Option C (port_cap, top_port_cap, fork_front, fork_rear)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "port_cap", "top_port_cap", "fork_front", "fork_rear"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC_rest.txt"},
        )
    elif mode == "rebuild_fixed":
        run_step(
            "Rebuild fixed Phase 2 parts (drum, top_port_cap, cover, fork_front, fork_rear)",
            [sys.executable, "-u", str(HERE / "build_parts.py"), "drum", "top_port_cap", "cover", "fork_front", "fork_rear"],
            {"LOOK": "phase2_revC", "SW_LOG_NAME": "build_log_phase2_revC_fix.txt"},
        )
    if mode in ("fea", "fea_all", "polish_drum_and_fea", "all"):
        SIM.mkdir(parents=True, exist_ok=True)
        src_drum = CAD / "_wip" / "look" / "phase2_revC" / "shoulder_roll_drum_left.SLDPRT"
        dst_drum = SIM / "drum_c_fea.SLDPRT"
        shutil.copy2(src_drum, dst_drum)
        cases = ["DRUM_MXf_c", "DRUM_MZf_c", "DRUM_PSTALLf_c", "DRUM_RSTALLf_c"]
        run_step(
            "FEA Drum Rev C (DRUM_MX/MZ/PSTALL/RSTALL)",
            [sys.executable, "-u", str(HERE / "fea_shoulder.py"), *cases],
            {
                "FEA_FACE_CACHE": "1",
                "FEA_SOLVER": "2",
                "FEA_EL": "2.5",
                "FEA_COMPS": "z",
                "DRUM_TAGS": "c",
            },
        )
        run_step(
            "Post-process Drum Rev C single cases",
            [sys.executable, "-u", str(HERE / "drum_post.py"), *cases],
            {"DRUM_TAGS": "c"},
        )
        run_step(
            "Post-process Drum Rev C combined gravity+torque cases",
            [sys.executable, "-u", str(HERE / "drum_combo.py"), "c"],
            {"DRUM_TAGS": "c"},
        )
    if mode in ("fea_fork_joint", "fea_all"):
        SIM.mkdir(parents=True, exist_ok=True)
        run_step(
            "Combine sleek Fork Option C (fork2_fea_part.py)",
            [sys.executable, "-u", str(HERE / "fork2_fea_part.py"), "phase2_revC"],
            {"FORK2_REAR_TAG": "phase2_revC"},
        )
        run_step(
            "FEA Sleek Fork Option C combined stop (F2_STOP)",
            [sys.executable, "-u", str(HERE / "fea_shoulder.py"), "F2_STOP"],
            {
                "FEA_FACE_CACHE": "1",
                "FEA_SOLVER": "2",
                "FEA_EL": "2.5",
                "FEA_COMPS": "y",
                "FORK2_FEA_FILE": "fork2_phase2_revC_phase2_revC.SLDPRT",
            },
        )
        for suf in ("", "_u"):
            src = SIM / f"F2_STOP{suf}.npz"
            if src.exists():
                shutil.copy2(src, SIM / f"F2_STOP_sleek{suf}.npz")
        run_step(
            "Build two-body sleek Fork Option C (forkj_phase2_revC)",
            [sys.executable, "-u", str(HERE / "fork2_fea_part.py"), "phase2_revC"],
            {"FORK2_REAR_TAG": "phase2_revC", "FORK2_NOCOMBINE": "1"},
        )
        j_cases = ["J_MX", "J_STOP17"]
        run_step(
            "FEA Sleek Fork Option C bolted joint (J_MX, J_STOP17)",
            [sys.executable, "-u", str(HERE / "fea_shoulder.py"), *j_cases],
            {
                "FEA_FACE_CACHE": "1",
                "FEA_SOLVER": "7",
                "FEA_EL": "3.5",
                "J_CTRL": "1.5",
                "J_PRE": "400",
                "FEA_COMPS": "y",
                "FORKJ_FEA_FILE": "forkj_phase2_revC.SLDPRT",
            },
        )
        for c in j_cases:
            for suf in ("", "_u"):
                src = SIM / f"{c}{suf}.npz"
                if src.exists():
                    shutil.copy2(src, SIM / f"{c}_sleek{suf}.npz")
        run_step(
            "Post-process Sleek Fork bolted joint (joint_post)",
            [sys.executable, "-u", str(HERE / "joint_post.py"), "sleek"],
            {},
        )
    print("\nPHASE 2 COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

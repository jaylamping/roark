"""Build Phase 3 parts: Hub E2 + Upper Arm Rev 2 (R1g/R1h + Keystone 3568 cradle + Split 6808 stub clamp) + Elbow RS02 Ring Rev 2."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOULDER = HERE / "shoulder"
ARM = HERE / "arm"
CAD = HERE.parent


def run_step(title: str, cmd: list[str], cwd: Path, extra_env: dict[str, str]) -> None:
    env = os.environ.copy()
    env.update(extra_env)
    env["SW_VISIBLE"] = "0"
    print(f"\n================ {title} ================", flush=True)
    res = subprocess.run(cmd, cwd=str(cwd), env=env)
    if res.returncode != 0:
        raise SystemExit(f"{title} failed with exit code {res.returncode}")


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    arm_env = {
        "ARM_REV": "2",
        "ARM_WIP_TAG": "phase3_arm",
        "ARM_R1D": "1",
        "ARM_RIDGE_RING": "1",
        "ARM_FLANK_GAP": "0.0",
        "ARM_RIB_PROUD": "0.0",
        "ARM_END_DROP": "0.70",
        "ARM_SEAM_LEADIN": "0.1,2.0",
        "ARM_LUG_POCKET": "1",
        "ARM_SLOT_CL": "0.6",
        "ARM_TIE_BRIDGE": "1",
    }
    if mode in ("hub", "build", "all"):
        run_step(
            "Build Hub E2 (6.2x14.5 mm loom-sized P12 tunnel cut after TUBE_FILLET, 8.5 mm dish)",
            [sys.executable, "-u", str(SHOULDER / "hub_e2.py")],
            SHOULDER,
            {"LOOK": "hub_E2", "DRUM_REV": "C", "FORK_REV": "optC"},
        )
    if mode in ("arm", "build", "all"):
        try:
            run_step(
                "Build Upper Arm Rev 2 master (R1d/R1g + shifted rib + OTS 25mm grommet stub relief + pilots)",
                [sys.executable, "-u", str(ARM / "organic_master.py"), "upper"],
                ARM,
                arm_env,
            )
            run_step(
                "Build Upper Arm Rev 2 parts (front, back + Keystone 3568 cradle, Elbow RS02 Ring Rev 2, OTS 25mm grommet stub_retainer)",
                [sys.executable, "-u", str(ARM / "organic_parts.py"), "front", "back", "ring", "stub_retainer"],
                ARM,
                arm_env,
            )
        finally:
            # Cleanly shut down the arm SolidWorks instance
            subprocess.run(
                [sys.executable, "-c", "import swlib; swlib.finish()"],
                cwd=str(ARM),
                env=os.environ.copy(),
            )
    if mode == "finish_p3_and_ring":
        run_step(
            "Rebuild Phase 2 Flange Ring (widened TRUNK_HOLE for 0-hit clearance on Happy Curves Drum)",
            [sys.executable, "-u", str(SHOULDER / "build_parts.py"), "ring"],
            SHOULDER,
            {"LOOK": "phase2_revC", "DRUM_REV": "C", "FORK_REV": "optC"},
        )
        try:
            run_step(
                "Build remaining Phase 3 parts (back + Keystone 3568 cradle, Elbow RS02 Ring Rev 2, OTS 25mm grommet stub_retainer)",
                [sys.executable, "-u", str(ARM / "organic_parts.py"), "back", "ring", "stub_retainer"],
                ARM,
                arm_env,
            )
        finally:
            subprocess.run(
                [sys.executable, "-c", "import swlib; swlib.finish()"],
                cwd=str(ARM),
                env=os.environ.copy(),
            )
    if mode in ("fea", "all"):
        # Build Hub E2 FEA (HUBL_*) and Upper Arm / Ring FEA parts
        run_step(
            "Build Upper Arm Rev 2 FEA model (fea_upper)",
            [sys.executable, "-u", str(ARM / "organic_parts.py"), "fea_upper"],
            ARM,
            arm_env,
        )
        subprocess.run(
            [sys.executable, "-c", "import swlib; swlib.finish()"],
            cwd=str(ARM),
            env=os.environ.copy(),
        )
    print("\nPHASE 3 COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

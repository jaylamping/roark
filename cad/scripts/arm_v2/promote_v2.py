"""Promote Clean-Sheet North Star R01-D v2.3 Left Arm into canonical cad/ folders & record in exports.json."""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CAD = REPO / "cad"
WIP_ARM = CAD / "_wip" / "arm_v2"
WIP_PRINTS = CAD / "_wip" / "prints" / "left-arm-v2"

# Mapping: (wip_stem, region_native_dir, region_export_dir, canonical_stem)
PROMOTE_MAP = [
    # Shoulder (8 Matte-Black parts)
    ("arm_v2_shoulder_drum_left",          "shoulder/left", "shoulder",  "shoulder_roll_drum_left"),
    ("arm_v2_shoulder_drum_port_cap_left", "shoulder/left", "shoulder",  "shoulder_roll_drum_port_cap_left"),
    ("arm_v2_shoulder_bezel_ring_left",    "shoulder/left", "shoulder",  "shoulder_roll_bezel_ring_left"),
    ("arm_v2_shoulder_rear_cap_left",      "shoulder/left", "shoulder",  "shoulder_roll_cap_left"),
    ("arm_v2_shoulder_yoke_front_left",    "shoulder/left", "shoulder",  "shoulder_yoke_front_left"),
    ("arm_v2_shoulder_front_cap_left",     "shoulder/left", "shoulder",  "shoulder_yoke_front_cap_left"),
    ("arm_v2_shoulder_yoke_rear_left",     "shoulder/left", "shoulder",  "shoulder_yoke_rear_left"),
    ("arm_v2_yaw_collar_ring_left",        "shoulder/left", "shoulder",  "shoulder_yaw_collar_ring_left"),
    # Upper Arm (4 Dark-Grey parts)
    ("arm_v2_bicep_front_left",            "upper-arm",     "upper-arm", "upper_arm_bicep_front_left"),
    ("arm_v2_bicep_back_left",             "upper-arm",     "upper-arm", "upper_arm_bicep_back_left"),
    ("arm_v2_elbow_rs02_ring_left",        "upper-arm",     "upper-arm", "upper_arm_elbow_rs02_ring_left"),
    ("arm_v2_elbow_stub_retainer_left",    "upper-arm",     "upper-arm", "upper_arm_elbow_stub_retainer_left"),
    # Forearm & Wrist (10 parts)
    ("arm_v2_elbow_disc_inboard_left",     "forearm",       "forearm",   "forearm_elbow_disc_inboard_left"),
    ("arm_v2_elbow_disc_outboard_left",    "forearm",       "forearm",   "forearm_elbow_disc_outboard_left"),
    ("arm_v2_elbow_cap_inboard_left",      "forearm",       "forearm",   "forearm_elbow_cap_inboard_left"),
    ("arm_v2_elbow_cap_outboard_left",     "forearm",       "forearm",   "forearm_elbow_cap_outboard_left"),
    ("arm_v2_forearm_inboard_left",        "forearm",       "forearm",   "forearm_shell_inboard_left"),
    ("arm_v2_forearm_outboard_left",       "forearm",       "forearm",   "forearm_shell_outboard_left"),
    ("arm_v2_wrist_stub_ring_left",        "forearm",       "forearm",   "forearm_wrist_stub_ring_left"),
    ("arm_v2_wrist_collar_left",           "forearm",       "forearm",   "forearm_wrist_collar_left"),
    ("arm_v2_wrist_drive_shaft_left",      "forearm",       "forearm",   "forearm_wrist_drive_shaft_left"),
    ("arm_v2_wrist_stub_retainer_left",    "forearm",       "forearm",   "forearm_wrist_stub_retainer_left"),
]


def main():
    rec = REPO / "tools" / "cad" / "record_export.py"
    for wip_stem, nat_dir, exp_dir, canon in PROMOTE_MAP:
        src_prt = WIP_ARM / "parts" / f"{wip_stem}.SLDPRT"
        src_stl = WIP_ARM / "stl" / f"{wip_stem}.STL"
        src_stp = WIP_ARM / "step" / f"{wip_stem}.STEP"
        for p in (src_prt, src_stl, src_stp):
            if not p.exists():
                raise SystemExit(f"Missing build output: {p}")

        dst_prt = CAD / nat_dir / f"{canon}.SLDPRT"
        dst_stl = CAD / "exports" / exp_dir / f"{canon}.STL"
        dst_stp = CAD / "exports" / exp_dir / f"{canon}.STEP"
        dst_prt.parent.mkdir(parents=True, exist_ok=True)
        dst_stl.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(src_prt, dst_prt)
        shutil.copy2(src_stl, dst_stl)
        shutil.copy2(src_stp, dst_stp)

        for exp_p, fmt in ((dst_stl, "STL binary mm custom 0.01 mm / 3 deg (Stage 1 torso frame)"),
                           (dst_stp, "STEP AP203 (Stage 1 torso frame)")):
            r = subprocess.run(
                [sys.executable, str(rec), str(exp_p), str(dst_prt), "--config", "Default", "--settings", fmt],
                cwd=str(REPO), capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise SystemExit(f"record_export failed for {exp_p}: {r.stdout}\n{r.stderr}")
        print(f"  Promoted {canon} (SLDPRT + STL + STEP)")

    # Promote Bambu Lab P2S .3mf plates into cad/prints/arm/
    dst_prints = CAD / "prints" / "arm"
    dst_prints.mkdir(parents=True, exist_ok=True)
    for f in sorted(WIP_PRINTS.glob("*.3mf")):
        shutil.copy2(f, dst_prints / f.name)
        print(f"  Promoted print plate: cad/prints/arm/{f.name}")
    if (WIP_PRINTS / "slice_summary.json").exists():
        shutil.copy2(WIP_PRINTS / "slice_summary.json", dst_prints / "slice_summary.json")
        print("  Promoted print summary: cad/prints/arm/slice_summary.json")

    print(f"\nPROMOTION COMPLETE: {len(PROMOTE_MAP)} native parts + {2 * len(PROMOTE_MAP)} exports + 7 P2S .3mf plates.")


if __name__ == "__main__":
    main()

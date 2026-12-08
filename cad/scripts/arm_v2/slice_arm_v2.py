"""Slice Complete Clean-Sheet North Star R01-D v2.3 Left Arm into Bambu Lab P2S .3mf plates.

Material: Polymaker Fiberon PET-GF15 (1 kg Matte Black + 1 kg Dark Grey spools)
  - Hardened 0.4 mm steel nozzle @ 295 C, Textured PEI Plate @ 75 C
  - 6 walls, minimal cooling (0-20%) for max Z-layer weld, hardened Tree Hybrid supports, 0 warnings!
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "cad" / "scripts" / "arm"))

import slice_left_arm as SLA  # noqa: E402

STL_DIR = REPO / "cad" / "_wip" / "arm_v2" / "stl"
OUT_DIR = REPO / "cad" / "_wip" / "prints" / "left-arm-v2"
SLA.OUT_DIR = OUT_DIR


def get_plates() -> dict:
    s = lambda name: STL_DIR / f"{name}.STL"
    return {
        "01_shoulder_drum_black": dict(
            color="black",
            parts=[
                (s("arm_v2_shoulder_drum_left"), SLA.R_Z_DOWN, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="25%", enable_support="1", support_threshold_angle="40", brim_type="outer_only", brim_width="5"),
        ),
        "02_shoulder_yoke_black": dict(
            color="black",
            parts=[
                (s("arm_v2_shoulder_yoke_front_left"), SLA.R_Z_DOWN, 1),
                (s("arm_v2_shoulder_yoke_rear_left"), SLA.R_Z_UP, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="25%", enable_support="1", support_threshold_angle="40", brim_type="outer_only", brim_width="5"),
        ),
        "03_shoulder_caps_yaw_black": dict(
            color="black",
            parts=[
                (s("arm_v2_shoulder_rear_cap_left"), SLA.R_Z_DOWN, 1),
                (s("arm_v2_yaw_collar_ring_left"), SLA.R_Y_UP, 1),
                (s("arm_v2_shoulder_bezel_ring_left"), SLA.R_Z_UP, 1),
                (s("arm_v2_shoulder_front_cap_left"), SLA.R_Z_DOWN, 1),
                (s("arm_v2_shoulder_drum_port_cap_left"), SLA.R_X_UP, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="50%", enable_support="1", support_threshold_angle="40", brim_type="no_brim"),
        ),
        "04_elbow_discs_wrist_black": dict(
            color="black",
            parts=[
                (s("arm_v2_elbow_disc_inboard_left"), SLA.R_X_UP, 1),
                (s("arm_v2_elbow_disc_outboard_left"), SLA.R_X_DOWN, 1),
                (s("arm_v2_elbow_cap_inboard_left"), SLA.R_X_UP, 1),
                (s("arm_v2_elbow_cap_outboard_left"), SLA.R_X_DOWN, 1),
                (s("arm_v2_wrist_collar_left"), SLA.R_Y_UP, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="25%", enable_support="1", support_threshold_angle="40", brim_type="outer_only", brim_width="4"),
        ),
        "05_upper_arm_bicep_darkgrey": dict(
            color="darkgrey",
            parts=[
                (s("arm_v2_bicep_front_left"), SLA.R_Z_UP, 1),
                (s("arm_v2_bicep_back_left"), SLA.R_Z_DOWN_FLIPX, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="50%", enable_support="1", support_threshold_angle="35", brim_type="outer_only", brim_width="5"),
        ),
        "06_forearm_shells_darkgrey": dict(
            color="darkgrey",
            parts=[
                (s("arm_v2_forearm_inboard_left"), SLA.R_X_DOWN, 1),
                (s("arm_v2_forearm_outboard_left"), SLA.R_X_UP, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="50%", enable_support="1", support_threshold_angle="35", brim_type="outer_only", brim_width="5"),
        ),
        "07_arm_internals_darkgrey": dict(
            color="darkgrey",
            parts=[
                (s("arm_v2_elbow_rs02_ring_left"), SLA.R_X_DOWN, 1),
                (s("arm_v2_elbow_stub_retainer_left"), SLA.R_X_UP, 1),
                (s("arm_v2_wrist_stub_ring_left"), SLA.R_Y_DOWN, 1),
                (s("arm_v2_wrist_drive_shaft_left"), SLA.R_Y_UP, 1),
                (s("arm_v2_wrist_stub_retainer_left"), SLA.R_Y_UP, 1),
            ],
            process=dict(wall_loops="6", sparse_infill_density="100%", enable_support="1", support_threshold_angle="40", brim_type="no_brim"),
        ),
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seed = SLA._resolve_seed()
    plates = get_plates()
    names = sys.argv[1:] or list(plates.keys())
    summary_path = OUT_DIR / "slice_summary.json"
    results = json.loads(summary_path.read_text()) if (sys.argv[1:] and summary_path.exists()) else {}
    for name in names:
        results[name] = SLA.slice_one(name, plates[name], seed)
    summary_path.write_text(json.dumps(results, indent=2))

    totals = {"black": 0.0, "darkgrey": 0.0}
    total_s = 0
    for k, r in results.items():
        w = r.get("weight_g") or 0.0
        totals[r.get("color", "black")] = round(totals.get(r.get("color", "black"), 0.0) + w, 1)
        total_s += r.get("prediction_s") or 0
    print(f"\nSLICE COMPLETE: {len(results)} plates -> {OUT_DIR}", flush=True)
    print(
        f"SPOOL TOTALS (PET-GF15): Black={totals['black']:.1f} g / 1000 g | "
        f"Dark Grey={totals['darkgrey']:.1f} g / 1000 g | Total time={total_s / 3600:.1f} h",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

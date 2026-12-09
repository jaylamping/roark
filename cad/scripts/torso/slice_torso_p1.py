"""Slice Priority 1 Torso Frame parts (torso_upper_core + modular compute trays + pitch cups)
into ready-to-print Bambu Studio .3mf plates for the Bambu Lab P2S.

Supports two verified P2S filament presets (--material petg_plus | pet_gf15):
  - petg_plus (Inland High Speed PETG+, 0.4 mm nozzle @ 248 C, CryoGrip Glacier High Temp Plate 65 C,
               18 mm^3/s, 1.27 g/cm^3, 15-40% fan, 70% overhang, 0% aux, 0.20 mm Z support release)
  - pet_gf15  (Polymaker Fiberon PET-GF15, hardened 0.4 mm nozzle @ 295 C, Textured PEI 75 C,
               10 mm^3/s, 1.43 g/cm^3, 0-20% fan, 30% overhang, 0% aux, 0.24 mm Z support release)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "cad" / "scripts" / "arm"))

import slice_left_arm as SLA  # noqa: E402

STL_DIR = REPO / "cad" / "exports" / "torso"
OUT_DIR = REPO / "cad" / "_wip" / "prints" / "torso"
SLA.OUT_DIR = OUT_DIR

# Proper right-handed rotation for right pitch cup (-X up -> +Z plate up)
R_X_NEG_UP = np.array([[0, 1, 0], [0, 0, -1], [-1, 0, 0]], float)

FILAMENT_INLAND_PETG_PLUS = {
    "filament_type": ["PETG"],
    "filament_vendor": ["Generic"],
    "filament_settings_id": ["Inland HS PETG+ @BBL P2S (CryoGrip Glacier)"],
    "filament_density": ["1.27"],
    "nozzle_temperature": ["248", "248"],
    "nozzle_temperature_initial_layer": ["248", "248"],
    "hot_plate_temp": ["65"],
    "hot_plate_temp_initial_layer": ["65"],
    "textured_plate_temp": ["65"],
    "textured_plate_temp_initial_layer": ["65"],
    "filament_max_volumetric_speed": ["18", "18"],
    "fan_min_speed": ["15"],
    "fan_max_speed": ["40"],
    "overhang_fan_speed": ["70"],
    "additional_cooling_fan_speed": ["0"],
    "temperature_vitrification": ["70"],
}


def _resolve_seed() -> Path:
    arm_seed = REPO / "cad" / "prints" / "arm" / "01_shoulder_drum_black.3mf"
    if arm_seed.exists():
        return arm_seed
    return SLA._resolve_seed()


def get_plates(material: str) -> dict:
    s = lambda name: STL_DIR / f"{name}.STL"
    suf = "petgplus" if material == "petg_plus" else "petgf15"
    sup_z = "0.2" if material == "petg_plus" else "0.24"
    core_walls = "5" if material == "petg_plus" else "4"
    bed_type = "High Temp Plate" if material == "petg_plus" else "Textured PEI Plate"
    return {
        f"01_torso_upper_core_{suf}": dict(
            color="black",
            parts=[
                (s("torso_upper_core"), SLA.R_Y_UP, 1),
            ],
            process=dict(
                curr_bed_type=bed_type,
                wall_loops=core_walls,
                sparse_infill_density="20%",
                sparse_infill_pattern="gyroid",
                enable_support="1",
                support_type="tree(auto)",
                support_style="tree_slim",
                tree_support_wall_count="1",
                tree_support_branch_angle="45",
                tree_support_branch_distance="8",
                support_speed=["150", "150", "150"],
                support_interface_speed=["80", "80", "80"],
                support_remove_small_overhang="1",
                independent_support_layer_height="0",
                support_on_build_plate_only="0",
                support_threshold_angle="15",
                support_top_z_distance=sup_z,
                support_bottom_z_distance=sup_z,
                support_object_xy_distance="0.6",
                brim_type="outer_only",
                brim_width="6",
            ),
        ),
        f"02_torso_compute_trays_{suf}": dict(
            color="black",
            parts=[
                (s("torso_jetson_tray"), SLA.R_Y_UP, 1),
                (s("torso_pi_tray"), SLA.R_Y_UP, 1),
                (s("torso_imu_adapter"), SLA.R_Y_UP, 1),
            ],
            process=dict(
                curr_bed_type=bed_type,
                wall_loops="4",
                sparse_infill_density="30%",
                sparse_infill_pattern="gyroid",
                enable_support="0",
                brim_type="no_brim",
            ),
        ),
        f"03_torso_pitch_cup_left_{suf}": dict(
            color="black",
            parts=[
                (s("torso_pitch_cup_left"), SLA.R_X_UP, 1),
            ],
            process=dict(
                curr_bed_type=bed_type,
                wall_loops="6",
                sparse_infill_density="100%",
                sparse_infill_pattern="zig-zag",
                enable_support="1",
                support_on_build_plate_only="0",
                support_threshold_angle="40",
                support_top_z_distance=sup_z,
                support_bottom_z_distance=sup_z,
                brim_type="no_brim",
            ),
        ),
        f"04_torso_pitch_cup_right_{suf}": dict(
            color="black",
            parts=[
                (s("torso_pitch_cup_right"), R_X_NEG_UP, 1),
            ],
            process=dict(
                curr_bed_type=bed_type,
                wall_loops="6",
                sparse_infill_density="100%",
                sparse_infill_pattern="zig-zag",
                enable_support="1",
                support_on_build_plate_only="0",
                support_threshold_angle="40",
                support_top_z_distance=sup_z,
                support_bottom_z_distance=sup_z,
                brim_type="no_brim",
            ),
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--material", choices=("petg_plus", "pet_gf15"), default="petg_plus")
    ap.add_argument("plates", nargs="*")
    args = ap.parse_args()

    if args.material == "petg_plus":
        SLA.FILAMENT_PET_GF15.clear()
        SLA.FILAMENT_PET_GF15.update(FILAMENT_INLAND_PETG_PLUS)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seed = _resolve_seed()
    plates = get_plates(args.material)
    names = args.plates or list(plates.keys())
    summary_path = OUT_DIR / f"slice_summary_{args.material}.json"
    results = json.loads(summary_path.read_text()) if (args.plates and summary_path.exists()) else {}
    failed = []
    for name in names:
        res = SLA.slice_one(name, plates[name], seed)
        results[name] = res
        if not res.get("sliced") or res.get("returncode", 0) != 0:
            failed.append((name, res.get("returncode"), res.get("error")))
    summary_path.write_text(json.dumps(results, indent=2))

    if failed:
        raise RuntimeError(f"Slicing failed for {len(failed)} plate(s): {failed}")

    total_g = sum((r.get("weight_g") or 0.0) for r in results.values())
    total_s = sum((r.get("prediction_s") or 0) for r in results.values())
    print(f"\nSLICE COMPLETE ({args.material}): {len(results)} plates -> {OUT_DIR}", flush=True)
    print(f"TOTAL WEIGHT: {total_g:.1f} g | Total time: {total_s / 3600:.2f} h", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

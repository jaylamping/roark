"""Native SolidWorks Simulation static FEA suite for the 2-DOF Hollow U-Joint Wrist.

Uses cad/scripts/arm_v2/run_fea_v2.py's conservative as-printed PET-GF15 material model:
  - EX = 3.5 GPa, NU = 0.36, RHO = 1430 kg/m^3
  - Bulk yield = 50.0 MPa, Interlayer tensile (axis-up Y) = 38.0 MPa
  - Governing load case (hand_requirements.md):
      1.5 kg payload at palm center (14.7 N @ Y = -118 mm, 90 mm past U-joint center)
      + 2.1 N.m peak combined wrist servo stall torque (2x HLS3915M -> 86.9 N/rod).
  - Pass marks: worst-case Bulk SF >= 1.5, Layer SF >= 1.25 (target >= 2.0).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS_DIR = HERE.parent
ARM_V2_DIR = SCRIPTS_DIR / "arm_v2"
for _p in (str(ARM_V2_DIR), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dims as D  # noqa: E402
import run_fea_v2 as FEA  # noqa: E402

REPO = SCRIPTS_DIR.parent.parent
W_WIP = REPO / "cad" / "_wip" / "wrist_2dof"
FEA.PARTS_DIR = W_WIP / "parts"
FEA.SIM_DIR = W_WIP / "fea"
FEA.SIM_DIR.mkdir(parents=True, exist_ok=True)
FEA.OUT_JSON = FEA.SIM_DIR / "fea_wrist_2dof_results.json"

X0 = D.X_ROLL     # 206.0
Y_UJ = -28.0
HAND_PT = (X0, Y_UJ - 90.0, 0.0)  # (206.0, -118.0, 0.0)

CASES = {
    "wrist_base_yoke_stall": dict(
        file="wrist_2dof_base_yoke_left.SLDPRT",
        el=2.4,
        min_el=1.2,
        layer_axis=1,  # Y-up print orientation
        fixtures=[
            # Bolted to forearm_p1_lower_cartridge_left at Y = -15.14
            ("fixed", (X0 - 35, -15.6, -35, X0 + 35, -14.6, 35), "plane"),
        ],
        loads=[
            # 1.5 kg cantilever (14.7 N @ 90 mm = 1.32 N.m Pitch) + 0.78 N.m Pitch + 2.10 N.m Roll = 2.10 N.m combined peak stall!
            ((X0 - 20, Y_UJ - 4, -4, X0 + 20, Y_UJ + 4, 4), "cyl", HAND_PT, (0.0, 0.0, 14.7), (0.78, 0.0, 2.10)),
        ],
    ),
    "wrist_spider_stall": dict(
        file="wrist_2dof_spider_ring.SLDPRT",
        el=1.6,
        min_el=0.8,
        layer_axis=1,
        fixtures=[
            # Supported on +-X Pitch pins
            ("fixed", (X0 - 13, Y_UJ - 3, -2.5, X0 - 5.0, Y_UJ + 3, 2.5), "cyl"),
            ("fixed", (X0 + 5.0, Y_UJ - 3, -2.5, X0 + 13, Y_UJ + 3, 2.5), "cyl"),
        ],
        loads=[
            # Loaded on +-Z Deviation pins under 1.5 kg + 2.10 N.m combined peak stall torque
            ((X0 - 2.5, Y_UJ - 3, -13, X0 + 2.5, Y_UJ + 3, -5.0), "cyl", HAND_PT, (0.0, 0.0, 7.35), (0.39, 0.0, 1.05)),
            ((X0 - 2.5, Y_UJ - 3, 5.0, X0 + 2.5, Y_UJ + 3, 13), "cyl", HAND_PT, (0.0, 0.0, 7.35), (0.39, 0.0, 1.05)),
        ],
    ),
    "wrist_palm_yoke_stall": dict(
        file="wrist_2dof_palm_yoke_left.SLDPRT",
        el=2.4,
        min_el=1.2,
        layer_axis=1,
        fixtures=[
            # Supported at Deviation clevis bores
            ("fixed", (X0 - 4, Y_UJ - 4, -19, X0 + 4, Y_UJ + 4, 19), "cyl"),
        ],
        loads=[
            # 1.5 kg payload + 2.10 N.m combined peak stall torque at 19x56 mm palm root flange (Y = -42)
            ((X0 - 30, -42.5, -11, X0 + 30, -41.5, 11), "plane", HAND_PT, (0.0, 0.0, 14.7), (0.78, 0.0, 2.10)),
        ],
    ),
}


def main():
    sel = sys.argv[1:] or list(CASES.keys())
    results = {}
    try:
        for k in sel:
            FEA.log(f"\n==== FEA WRIST 2-DOF: {k} ====")
            results[k] = FEA.run_case(k, CASES[k])
        FEA.OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf8")
        FEA.log(f"\nFEA WRIST 2-DOF COMPLETE -> {FEA.OUT_JSON}")
    finally:
        FEA.close_sw()


if __name__ == "__main__":
    main()

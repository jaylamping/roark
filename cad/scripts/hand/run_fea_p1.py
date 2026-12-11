"""Native SolidWorks Simulation 5 kg + 14 N.m FEA suite for Option P1 Proximal-RS00 Forearm.

Reuses cad/scripts/arm_v2/run_fea_v2.py's exact solver & conservative as-printed PET-GF15 model:
  - EX = 3.5 GPa, NU = 0.36, RHO = 1430 kg/m^3
  - Bulk yield = 50.0 MPa, Interlayer tensile (axis-up Y) = 38.0 MPa
  - Governing load case (forearm_requirements.md):
      5 kg at hand point (49 N @ Y = -105 mm, 90 mm past wrist face) + RS00 14 N.m peak yaw torque!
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
P1_WIP = REPO / "cad" / "_wip" / "forearm_p1"
FEA.PARTS_DIR = P1_WIP / "parts"
FEA.SIM_DIR = P1_WIP / "fea"
FEA.SIM_DIR.mkdir(parents=True, exist_ok=True)
FEA.OUT_JSON = FEA.SIM_DIR / "fea_p1_results.json"

X0 = D.X_ROLL  # 206.0
HAND_PT = (X0, D.Y_WRIST - 90.0, 0.0)  # (206.0, -105.14, 0.0)

CASES = {
    "p1_sleeve_5kg": dict(
        file="forearm_p1_rs00_sleeve_left.SLDPRT",
        el=4.5,
        min_el=2.5,
        layer_axis=1,  # Y-up print orientation
        fixtures=[
            ("fixed", (X0 - 45, 119.5, -45, X0 + 45, 124.5, 45), "plane"),
        ],
        loads=[
            # 5 kg horizontal cantilever transferred through twin 6713-2RS bearing seats
            ((X0 - 35, 76.5, -35, X0 + 35, 109.5, 35), "cyl", HAND_PT, (0.0, 0.0, 49.0), (0.0, 0.0, 0.0)),
        ],
    ),
    "p1_collar_5kg_torque": dict(
        file="forearm_p1_yaw_collar_left.SLDPRT",
        el=4.5,
        min_el=2.5,
        layer_axis=1,
        fixtures=[
            # Supported radially by twin 6713-2RS outer races
            ("fixed", (X0 - 42, 76.5, -42, X0 + 42, 109.5, 42), "cyl"),
        ],
        loads=[
            # 5 kg cantilever + 14 N.m RS00 peak torque at Y = 64 cartridge flange
            ((X0 - 44, 63.5, -44, X0 + 44, 64.5, 44), "plane", HAND_PT, (0.0, 0.0, 49.0), (0.0, 14.0, 0.0)),
        ],
    ),
    "p1_cartridge_5kg_torque": dict(
        file="forearm_p1_lower_cartridge_left.SLDPRT",
        el=4.5,
        min_el=2.5,
        layer_axis=1,
        fixtures=[
            ("fixed", (X0 - 44, 63.5, -44, X0 + 44, 66.2, 44), "plane"),
        ],
        loads=[
            # 5 kg cantilever + 14 N.m RS00 peak torque at Y = -15.14 wrist face
            ((X0 - 36, -15.6, -36, X0 + 36, -14.6, 36), "plane", HAND_PT, (0.0, 0.0, 49.0), (0.0, 14.0, 0.0)),
        ],
    ),
}


def main():
    sel = sys.argv[1:] or list(CASES.keys())
    results = {}
    try:
        for k in sel:
            FEA.log(f"\n==== FEA P1: {k} ====")
            results[k] = FEA.run_case(k, CASES[k])
        FEA.OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf8")
        FEA.log(f"\nFEA P1 COMPLETE -> {FEA.OUT_JSON}")
    finally:
        FEA.close_sw()


if __name__ == "__main__":
    main()

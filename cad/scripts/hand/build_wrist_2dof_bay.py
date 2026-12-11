"""Build Layout 2A 2-DOF Hollow U-Joint Wrist & 8-Servo Forearm Bay Insert in SolidWorks (Torso Frame, mm).

Drops directly into our FEA-verified Option P1 forearm_p1_lower_cartridge_left (Y = -15.14..64.0 mm,
6x M3 wrist flange on PCD 54.0 mm at Y = -15.14 mm, Ø76 -> Ø62 mm rotating bay):

  - Verified 2-DOF parallel kinematics (solve_wrist_2dof.py):
      U-joint center at Y_UJ = -28.0 mm, X = X_ROLL (206.0), Z = 0.0
      2x HLS3915M crank axes at (X_ROLL +- 18.0, Y_UJ + 34.0 = +6.0, Z = 0.0), R_crank = 16.0 mm
      Palm yoke ball-link ears at (X_ROLL +- 12.0, Y_UJ + 2.0 = -26.0, Z = +12.0), L_rod = 32.80 mm
      -> 100% reachable across +-55 deg Pitch x +-28 deg Deviation (mu_min = 30.4 deg, 2.08 N.m Pitch & Roll!)

Outputs -> cad/_wip/wrist_2dof/{parts,stl,step}/:
  1. bay_servo_cage_left       (Dark Grey: 3-tier internal bay cage — Ø62 PCB shelf + 3x2 HLS3606M + 2x HLS3915M)
  2. wrist_2dof_base_yoke_left (Matte Black: bolts to Y=-15.14 PCD 54, Pitch clevis @ Y_UJ=-28 + pushrod ports)
  3. wrist_2dof_spider_ring    (Matte Black: hollow Ø24/Ø14 mm gimbal ring passing all 6x PTFE Bowden tubes!)
  4. wrist_2dof_palm_yoke_left (Matte Black: Deviation clevis + +-12 mm pushrod ears + 19x56 mm palm root flange)
  5. wrist_2dof_servo_crank    (Dark Grey: 16.0 mm HLS3915M 25T spline crank arm, qty 2)
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS_DIR = HERE.parent
ARM_V2_DIR = SCRIPTS_DIR / "arm_v2"
for _p in (str(ARM_V2_DIR), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dims as D  # noqa: E402
import sw_helpers as H  # noqa: E402
from sw_helpers import (  # noqa: E402
    NX, NY, NZ, X, Y, Z, close_sw, extrude, finish_part, log, new_part,
    pt_y, rect_pts, rev_y, xsk, ysk, zsk,
)

REPO = SCRIPTS_DIR.parent.parent
W_WIP = REPO / "cad" / "_wip" / "wrist_2dof"
H.PARTS_DIR = W_WIP / "parts"
H.STL_DIR = W_WIP / "stl"
H.STEP_DIR = W_WIP / "step"
for _d in (H.PARTS_DIR, H.STL_DIR, H.STEP_DIR):
    _d.mkdir(parents=True, exist_ok=True)
PARTS_DIR = H.PARTS_DIR

X0 = D.X_ROLL           # 206.0
Y_WRIST = D.Y_WRIST     # -15.14
Z0 = D.Z_ARM            # 0.0
Y_UJ = -28.0            # U-joint center (12.86 mm below wrist rim)

WRIST_M3_ANGLES = [60.0 * k for k in range(6)]  # PCD 54.0 (r = 27.0) matching lower_cartridge!
R_MR63 = 3.04           # Ø6.08 mm seat for MR63ZZ (3x6x2.5 mm) bearing
R_PIN3 = 1.54           # Ø3.08 mm bore for Ø3 mm stainless wrist pivot pin
R_PTFE = 0.92           # Ø1.84 mm pocket for Ø1.6 mm PTFE micro-Bowden sheath


def build_bay_servo_cage():
    """3-tier internal forearm bay insert: Ø62 PCB deck (Y=50..56) + 6x HLS3606M (Y=20..49) + 2x HLS3915M (Y=-8..18)."""
    name = "bay_servo_cage_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Outer cylindrical/conical structural spine fitting inside Ø76 -> Ø62 mm lower_cartridge bore (1.0 mm radial slip fit!)
    rev_y(d, "CAGE_BODY", [
        (0.0,  -8.0),
        (29.8, -8.0),
        (33.5, 56.0),
        (0.0,  56.0),
    ], cx=X0, cz=Z0, radii=[0.0, 0.8, 0.8, 0.0])

    # Central Bowden pass-through tunnel (8 x 22 mm slot from Y = -9..+17.5 mm) between the 2x HLS3915M wrist servos!
    extrude(d, ysk(d, -9.0, "BOWDEN_TUNNEL",
                   lambda s: s.rpoly(rect_pts((X0, -9.0, Z0), X, Z, 8.0, 22.0), [2.5] * 4)),
            "BOWDEN_TUNNEL", 26.5, Y, cut=True)

    # Tier 3 (Y = -8..16 mm): 2x Feetech HLS3915M pockets (34.4 x 20.4 mm, height 23.4 mm -> X = X0 +- 15.8 mm, Z = -17.2..+17.2)
    for side, sx in (("L", X0 - 15.8), ("R", X0 + 15.8)):
        extrude(d, ysk(d, -8.5, f"WRIST_SERVO_{side}",
                       lambda s, cx=sx: s.poly(rect_pts((cx, -8.5, Z0), X, Z, 20.4, 34.4))),
                f"WRIST_SERVO_{side}", 24.5, Y, cut=True)
    # Side relief cuts for HLS3915M output shafts & 16 mm crank sweep at Y = +6.0 mm (X = X0 +- 20..36)
    for side, sx, sdir in (("L", X0 - 20.0, NX), ("R", X0 + 20.0, X)):
        extrude(d, xsk(d, sx, f"CRANK_WINDOW_{side}",
                       lambda s, x=sx: s.rpoly(rect_pts((x, 6.0, Z0 + 6.0), Y, Z, 26.0, 28.0), [4.0] * 4)),
                f"CRANK_WINDOW_{side}", 16.0, sdir, cut=True)

    # Tier 2 (Y = 20.5..49.5 mm): 3x2 cluster of 6x Feetech HLS3606M (each 12.4 x 23.4 x 27.8 mm)
    # 3 across X: X = X0 - 14.0, X0, X0 + 14.0 (14.0 mm pitch -> 1.6 mm webs)
    # 2 across Z: Z = -13.0, +13.0 (26.0 mm pitch -> 2.6 mm center web)
    for ix, px in enumerate((X0 - 14.0, X0, X0 + 14.0)):
        for iz, pz in enumerate((-13.0, 13.0)):
            extrude(d, ysk(d, 49.5, f"FINGER_SERVO_{ix}_{iz}",
                           lambda s, cx=px, cz=pz: s.poly(rect_pts((cx, 49.5, cz), X, Z, 12.4, 23.4))),
                    f"FINGER_SERVO_{ix}_{iz}", 29.0, NY, cut=True)

    # 6x Ø1.84 mm PTFE Bowden proximal anchor pockets through the Y = 17.5..20.5 mm septum below the 6 finger servo spools
    extrude(d, ysk(d, 17.0, "PTFE_ANCHORS",
                   lambda s: [s.circle((X0 + dx, 17.0, dz), R_PTFE)
                              for dx in (-2.4, 0.0, 2.4) for dz in (-4.0, 4.0)]),
            "PTFE_ANCHORS", 4.5, Y, cut=True)

    # Tier 1 (Y = 52..56 mm): Top recess & 4x M2.5 PCB mounting standoffs (Ø62 mm CAN + 48V->12/6V board)
    rev_y(d, "PCB_RECESS", [
        (0.0, 52.0), (31.2, 52.0), (31.2, 57.0), (0.0, 57.0),
    ], cx=X0, cz=Z0, cut=True)
    extrude(d, ysk(d, 52.5, "PCB_M25",
                   lambda s: [s.circle((X0 + dx, 52.5, dz), 1.05)
                              for dx, dz in ((-28.0, 0.0), (28.0, 0.0), (0.0, -28.0), (0.0, 28.0))]),
            "PCB_M25", 5.0, NY, cut=True)

    return finish_part(d, name, "Layout 2A 3-tier forearm bay cage: PCB deck + 6x HLS3606M + 2x HLS3915M")


def build_wrist_base_yoke():
    """Matte-Black wrist base yoke: bolts to Y=-15.14 (PCD 54), twin Pitch clevis ears @ Y_UJ=-28, pushrod ports."""
    name = "wrist_2dof_base_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Flush Ø68.0 -> Ø56.0 beveled wrist cap ring (Y = -21.0..-15.14) with Ø28 hollow center for Bowden + pushrods
    rev_y(d, "BASE_RING", [
        (14.0, -21.0),
        (28.0, -21.0),
        (33.6, Y_WRIST - 1.2),
        (33.0, Y_WRIST),
        (14.0, Y_WRIST),
    ], cx=X0, cz=Z0, radii=[0.4, 0.8, 0.8, 0.4, 0.3])

    # Twin Pitch clevis ears at X = X0 - 18.5..-12.5 and X0 + 12.5..+18.5 dropping to Y_UJ = -28.0 (Z = -7.5..+7.5)
    for side, x0 in (("L", X0 - 18.5), ("R", X0 + 12.5)):
        extrude(d, xsk(d, x0, f"PITCH_EAR_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, -26.0, Z0), Y, Z, 18.0, 15.0), [4.5] * 4)),
                f"PITCH_EAR_{side}", 6.0, X)

    # Pitch axis Ø3 mm pin bores + outer MR63ZZ (Ø6.08 x 2.6 mm) pockets at Y_UJ = -28.0, Z = 0.0
    extrude(d, xsk(d, X0 - 19.5, "PITCH_PIN",
                   lambda s: s.circle((X0 - 19.5, Y_UJ, Z0), R_PIN3)),
            "PITCH_PIN", 39.0, X, cut=True)
    extrude(d, xsk(d, X0 - 19.0, "PITCH_BRG_L",
                   lambda s: s.circle((X0 - 19.0, Y_UJ, Z0), R_MR63)),
            "PITCH_BRG_L", 3.1, X, cut=True)
    extrude(d, xsk(d, X0 + 19.0, "PITCH_BRG_R",
                   lambda s: s.circle((X0 + 19.0, Y_UJ, Z0), R_MR63)),
            "PITCH_BRG_R", 3.1, NX, cut=True)

    # 6x M3 clearance holes + counterbores on PCD 54.0 (r = 27.0) bolting up into forearm_p1_lower_cartridge_left
    extrude(d, ysk(d, -22.0, "FLANGE_M3",
                   lambda s: [s.circle(pt_y(27.0, a, -22.0), 1.7) for a in WRIST_M3_ANGLES]),
            "FLANGE_M3", 8.0, Y, cut=True)
    extrude(d, ysk(d, -22.0, "FLANGE_CB",
                   lambda s: [s.circle(pt_y(27.0, a, -22.0), 3.1) for a in WRIST_M3_ANGLES]),
            "FLANGE_CB", 3.8, Y, cut=True)

    # Twin pushrod pass-through slots at (X0 +- 13.5, Z = +13.0, 13.0 x 12.0 mm -> |X|=7..20, Z=7..19)
    # Clears full +-55 deg Pitch x +-28 deg Deviation pushrod sweep without touching PITCH_EAR (Z=-7..+7) or PCD 54 bolts!
    for side, px in (("L", X0 - 13.5), ("R", X0 + 13.5)):
        extrude(d, ysk(d, -22.0, f"ROD_SLOT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -22.0, Z0 + 13.0), X, Z, 13.0, 12.0), [3.0] * 4)),
                f"ROD_SLOT_{side}", 8.0, Y, cut=True)

    return finish_part(d, name, "2-DOF hollow U-joint wrist base yoke (PCD 54 mount, Pitch axis @ Y=-28)")


def build_spider_ring():
    """Hollow Ø24/Ø11 mm x 11 mm gimbal spider ring centered at Y_UJ=-28 (passes all 6x PTFE Bowden sheaths through center!)."""
    name = "wrist_2dof_spider_ring"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    rev_y(d, "SPIDER_RING", [
        (5.5,  Y_UJ - 5.5),
        (12.0, Y_UJ - 5.5),
        (12.0, Y_UJ + 5.5),
        (5.5,  Y_UJ + 5.5),
    ], cx=X0, cz=Z0, radii=[0.6, 1.4, 1.4, 0.6])

    # Orthogonal Ø3 mm radial pin bores: +-X (Pitch) and +-Z (Deviation)
    extrude(d, xsk(d, X0 - 13.0, "SPIDER_PITCH_BORE",
                   lambda s: s.circle((X0 - 13.0, Y_UJ, Z0), R_PIN3)),
            "SPIDER_PITCH_BORE", 26.0, X, cut=True)
    extrude(d, zsk(d, Z0 - 13.0, "SPIDER_DEV_BORE",
                   lambda s: s.circle((X0, Y_UJ, Z0 - 13.0), R_PIN3)),
            "SPIDER_DEV_BORE", 26.0, Z, cut=True)

    return finish_part(d, name, "Hollow Ø24/Ø11 mm x 11 mm 2-DOF gimbal spider ring (neutral-axis Bowden pass-through)")


def build_palm_yoke():
    """Palm output yoke: Deviation clevis @ Y_UJ=-28 + +-12 mm M3 pushrod ears + slim 19x56 mm palm root flange."""
    name = "wrist_2dof_palm_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Slim 19 mm-thick x 56 mm-wide palm root flange (Y = -42.0..-36.0, Z = -9.5..+9.5)
    extrude(d, ysk(d, -42.0, "PALM_FLANGE",
                   lambda s: s.rpoly(rect_pts((X0, -42.0, Z0), X, Z, 56.0, 19.0), [4.5] * 4)),
            "PALM_FLANGE", 6.0, Y)

    # Twin Deviation clevis ears rising up to Y_UJ = -28.0 at Z = -18.0..-12.5 and Z = +12.5..+18.0 (X = X0 +- 7.0)
    for side, z0 in (("REAR", -18.0), ("FRONT", 12.5)):
        extrude(d, zsk(d, z0, f"DEV_EAR_{side}",
                       lambda s, z=z0: s.rpoly(rect_pts((X0, -31.0, z), X, Y, 14.0, 18.0), [4.5] * 4)),
                f"DEV_EAR_{side}", 5.5, Z)

    # Bridge gussets tying Deviation ears into the 19 mm palm flange cleanly (Z = -18..+18 @ Y = -39..-35)
    extrude(d, ysk(d, -39.5, "EAR_BRIDGE",
                   lambda s: s.rpoly(rect_pts((X0, -39.5, Z0), X, Z, 32.0, 36.0), [4.0] * 4)),
            "EAR_BRIDGE", 4.0, Y)

    # Twin M3 ball-link pushrod ears at (X0 +- 12.0, Y_UJ + 2.0 = -26.0, Z = +12.0) — exact solve_wrist_2dof.py coords!
    for side, px in (("L", X0 - 12.0), ("R", X0 + 12.0)):
        extrude(d, zsk(d, 9.0, f"PUSHROD_EAR_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -31.0, 9.0), X, Y, 8.0, 16.0), [3.0] * 4)),
                f"PUSHROD_EAR_{side}", 6.0, Z)
        extrude(d, zsk(d, 8.5, f"PUSHROD_M3_{side}",
                       lambda s, cx=px: s.circle((cx, Y_UJ + 2.0, 8.5), 1.55)),
                f"PUSHROD_M3_{side}", 7.0, Z, cut=True)

    # Central Ø14 mm hollow Bowden tunnel straight down into palm
    rev_y(d, "PALM_BOWDEN_BORE", [
        (0.0, -43.0), (7.0, -43.0), (7.0, -34.0), (0.0, -34.0),
    ], cx=X0, cz=Z0, cut=True)

    # Deviation axis Ø3 mm pin bores + outer MR63ZZ pockets at Y_UJ = -28.0
    extrude(d, zsk(d, -19.0, "DEV_PIN",
                   lambda s: s.circle((X0, Y_UJ, -19.0), R_PIN3)),
            "DEV_PIN", 38.0, Z, cut=True)
    extrude(d, zsk(d, -18.5, "DEV_BRG_R",
                   lambda s: s.circle((X0, Y_UJ, -18.5), R_MR63)),
            "DEV_BRG_R", 3.1, Z, cut=True)
    extrude(d, zsk(d, 18.5, "DEV_BRG_F",
                   lambda s: s.circle((X0, Y_UJ, 18.5), R_MR63)),
            "DEV_BRG_F", 3.1, NZ, cut=True)

    # 4x M3 palm root mounting holes at (X0 +- 21.0, Z = +-4.5)
    extrude(d, ysk(d, -42.5, "PALM_MOUNT_M3",
                   lambda s: [s.circle((X0 + dx, -42.5, dz), 1.7)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "PALM_MOUNT_M3", 7.0, Y, cut=True)

    return finish_part(d, name, "2-DOF hollow U-joint palm output yoke (19x56 mm palm root flange)")


def build_servo_crank():
    """16.0 mm C-to-C HLS3915M wrist servo crank arm (25T Ø4.95 spline pocket + M3 ball-link bore)."""
    name = "wrist_2dof_servo_crank"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Capsule in Y-Z plane extruded along X (thickness 4.5 mm)
    r_end = 4.6
    pts = []
    for i in range(17):
        a = -math.pi / 2 + math.pi * i / 16
        pts.append((0.0, r_end * math.sin(a), 16.0 + r_end * math.cos(a)))
    for i in range(17):
        a = math.pi / 2 + math.pi * i / 16
        pts.append((0.0, r_end * math.sin(a), r_end * math.cos(a)))
    extrude(d, xsk(d, 0.0, "CRANK", lambda s: s.poly(pts)), "CRANK", 4.5, X)
    # 25T spline bore (Ø4.95 -> r=2.48) + M3 ball-link bore at Z = 16.0
    extrude(d, xsk(d, -0.5, "CRANK_BORES",
                   lambda s: [s.circle((-0.5, 0.0, 0.0), 2.48), s.circle((-0.5, 0.0, 16.0), 1.55)]),
            "CRANK_BORES", 5.5, X, cut=True)
    return finish_part(d, name, "2-DOF wrist 16.0 mm servo crank arm (HLS3915M 25T)")


JOBS = {
    "bay_cage": build_bay_servo_cage,
    "base_yoke": build_wrist_base_yoke,
    "spider": build_spider_ring,
    "palm_yoke": build_palm_yoke,
    "crank": build_servo_crank,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    summary = {}
    try:
        for k in sel:
            log(f"\n#### wrist_2dof: {k}")
            v = JOBS[k]()
            summary[k] = round(v * D.PET_GF15, 2)
        (W_WIP / "wrist_2dof_mass_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
        log(f"\nALL 2-DOF WRIST & BAY PARTS COMPLETE (PET-GF15 g): {json.dumps(summary)}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

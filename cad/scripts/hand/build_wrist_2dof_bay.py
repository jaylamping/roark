"""Build Layout 2A 2-DOF Hollow U-Joint Wrist & Open Skeletonized Forearm Bay Carrier (v3, Torso Frame, mm).

Mounts directly to the unmodified forearm_p1_lower_cartridge_left (Y = -15.14..64.0 mm, Ø60.8 mm proximal
throat, Ø48.0 mm distal bore, 6x M3 wrist flange on PCD 54.0 mm at Y = -15.14 mm) with ZERO cartridge clashes:
  - Open skeletonized forearm_bay_carrier_left (r_max = 29.6 mm < 30.4 mm throat) clears all 8 servo bodies
    explicitly and bolts to hand_wrist_base_yoke_left via 2x M3 tie-downs at (X0 +- 14.0, Z = -14.0).
  - Real Y-staggered HLS3915M servos (Y=-3..17 & Y=17.5..37.5, Z=-11.5..+22.5, 23 mm shaft along +-X) +
    stock CNC 25T aluminum horns (R=17.0 mm) + M3 pushrods staying inside r <= 22.4 mm < 24.0 mm P1 bore.
  - Sculpted hollow U-joint at Y_UJ = -36.0 mm with CNC 6061-T6 Ø19/Ø9.5x11 mm spider (4x blind Ø4x4.0 mm
    flat-bottom stub-pin bores, 0.5 mm thrust-washer clearance per side), MR84ZZ bearings, Ø4.8 mm cleared
    inner bores, and beefed-up X-aligned M3 ball-stud palm ears (2.25 mm top wall, 4.5x8.0 mm section).
"""
from __future__ import annotations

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
import solve_wrist_2dof as W  # noqa: E402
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
Y_UJ = W.Y_UJ           # -36.0

WRIST_M3_ANGLES = [60.0 * k for k in range(6)]  # PCD 54.0 (r = 27.0) matching lower_cartridge
R_MR84 = 4.04           # Ø8.08 mm seat for MR84ZZ (4x8x3 mm, C0=180 N) bearing
R_PIN4_CLR = 2.40       # Ø4.80 mm clearance bore so Ø4 stub pin never rubs plastic
R_STUB4 = 2.00          # Ø4.00 mm blind flat-bottom stub-pin bore in 6061-T6 spider
R_PTFE = 0.92           # Ø1.84 mm pocket for Ø1.6 mm PTFE micro-Bowden sheath


def build_bay_carrier():
    """Open skeletonized 3-tier carrier (r_max=29.6 mm < 30.4 mm throat) with zero servo-body overlap."""
    name = "forearm_bay_carrier_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Bottom seating & retention ring (Y = -9.0..-5.0, r = 19.5..29.6) — 2.0 mm below Left HLS3915M (Y=-3..+17)!
    rev_y(d, "BOT_RING", [
        (19.5, -9.0),
        (29.6, -9.0),
        (29.6, -5.0),
        (19.5, -5.0),
    ], cx=X0, cz=Z0, radii=[0.3, 0.5, 0.5, 0.3])

    # Open front pushrod & horn cutouts in bottom ring (|X| = 10.5..22.5, Z = -2.0..+23.0)
    for side, px in (("L", X0 - 16.5), ("R", X0 + 16.5)):
        extrude(d, ysk(d, -9.5, f"BOT_ROD_CUT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -9.5, Z0 + 10.5), X, Z, 12.0, 25.0), [2.5] * 4)),
                f"BOT_ROD_CUT_{side}", 5.5, Y, cut=True)

    # 2x M3 heat-set insert tie-down bosses at (X0 +- 14.0, Z = -14.0 -> r = 19.8 mm < 23.85 mm pilot, 9.5 mm clear of PCD 54!)
    for side, dx in (("L", -14.0), ("R", 14.0)):
        extrude(d, ysk(d, -9.0, f"TIEDOWN_BOSS_{side}",
                       lambda s, x=X0 + dx: s.circle((x, -9.0, Z0 - 14.0), 4.2)),
                f"TIEDOWN_BOSS_{side}", 4.5, Y)
        extrude(d, ysk(d, -9.5, f"TIEDOWN_M3_{side}",
                       lambda s, x=X0 + dx: s.circle((x, -9.5, Z0 - 14.0), 2.1)),
                f"TIEDOWN_M3_{side}", 5.5, Y, cut=True)

    # 2. Rear structural spine (Y = -9.0..+63.5, X = X0 +- 9.0, Z = -28.0..-24.8 -> r_max=29.41 mm, completely behind rear finger servos Z=-24.0!)
    extrude(d, ysk(d, -9.0, "REAR_SPINE",
                   lambda s: s.rpoly(rect_pts((X0, -9.0, Z0 - 26.4), X, Z, 18.0, 3.2), [1.0] * 4)),
            "REAR_SPINE", 72.5, Y)

    # 3. Left/Right HLS3915M mounting posts — strictly OUTSIDE servo Z=[-11.5..+22.5] and INBOARD of |X|=11.5 horns!
    # Rear posts: Z = -17.5..-12.0 (5.5 mm thick -> 1.4 mm walls around M2.5 holes!), |X| = 7.0..11.0
    # Front posts: Z = +23.0..+27.5 (4.5 mm thick, r_max = hypot(10.5, 27.5) = 29.4 mm < 29.6 mm!), |X| = 7.0..10.5
    for side, xr, xf in (("L", X0 - 11.0, X0 - 10.5), ("R", X0 + 7.0, X0 + 7.0)):
        extrude(d, ysk(d, -9.0, f"WRIST_POST_REAR_{side}",
                       lambda s, cx=xr + 2.0: s.rpoly(rect_pts((cx, -9.0, Z0 - 14.75), X, Z, 4.0, 5.5), [0.8] * 4)),
                f"WRIST_POST_REAR_{side}", 49.0, Y)
        extrude(d, ysk(d, -9.0, f"WRIST_POST_FRONT_{side}",
                       lambda s, cx=xf + 1.75: s.rpoly(rect_pts((cx, -9.0, Z0 + 25.25), X, Z, 3.5, 4.5), [0.8] * 4)),
                f"WRIST_POST_FRONT_{side}", 49.0, Y)

    # Tie bottom of rear/front posts into bottom ring via clean ribs at Y = -9.0..-5.0
    extrude(d, ysk(d, -9.0, "BOT_REAR_TIE",
                   lambda s: s.rpoly(rect_pts((X0, -9.0, Z0 - 20.5), X, Z, 28.0, 14.0), [2.0] * 4)),
            "BOT_REAR_TIE", 4.0, Y)

    # 4. Mid shelf (Y = 38.0..40.0) — strictly ABOVE Right HLS3915M (top Y=37.5) & BELOW 6x HLS3606M (bottom Y=40.5)!
    rev_y(d, "MID_RING", [
        (22.0, 38.0),
        (29.6, 38.0),
        (29.6, 40.0),
        (22.0, 40.0),
    ], cx=X0, cz=Z0, radii=[0.3, 0.4, 0.4, 0.3])
    extrude(d, ysk(d, 38.0, "MID_BRIDGE",
                   lambda s: s.rpoly(rect_pts((X0, 38.0, Z0 - 0.25), X, Z, 22.0, 55.5), [3.5] * 4)),
            "MID_BRIDGE", 2.0, Y)
    # Large spool/cord window in mid bridge + rear 6x PTFE anchor holes (Z = -19.5..-16.5)
    extrude(d, ysk(d, 37.5, "MID_WINDOW",
                   lambda s: s.rpoly(rect_pts((X0, 37.5, Z0 + 6.0), X, Z, 15.0, 28.0), [3.0] * 4)),
            "MID_WINDOW", 3.0, Y, cut=True)
    extrude(d, ysk(d, 37.5, "PTFE_ANCHORS",
                   lambda s: [s.circle((X0 + dx, 37.5, Z0 - 18.0 + dz), R_PTFE)
                              for dx in (-4.8, 0.0, 4.8) for dz in (-1.8, 1.8)]),
            "PTFE_ANCHORS", 3.0, Y, cut=True)

    # 5. Open top-loading 3x2 HLS3606M upper frame (Y = 40.0..63.6) — TOP_RING sits at Y=61.8..63.6 (above Y=61.5 servos!)
    rev_y(d, "TOP_RING", [
        (25.0, 61.8),
        (29.6, 61.8),
        (29.6, 63.6),
        (25.0, 63.6),
    ], cx=X0, cz=Z0, radii=[0.3, 0.4, 0.4, 0.3])
    for side, cx in (("L", X0 - 27.2), ("R", X0 + 27.2)):
        extrude(d, ysk(d, 38.0, f"UPPER_COL_{side}",
                       lambda s, x=cx: s.rpoly(rect_pts((x, 38.0, Z0), X, Z, 4.2, 10.0), [1.5] * 4)),
                f"UPPER_COL_{side}", 25.6, Y)

    # 6. 4x raised M2.5 PCB standoffs merged solidly into TOP_RING (r = 26.2 mm @ +-45, +-135 deg, Y = 61.8..64.2)
    for k, ang in enumerate((45.0, 135.0, 225.0, 315.0)):
        px, _, pz = pt_y(26.2, ang, 61.8)
        extrude(d, ysk(d, 61.8, f"PCB_BOSS_{k}",
                       lambda s, x=px, z=pz: s.circle((x, 61.8, z), 2.8)),
                f"PCB_BOSS_{k}", 2.4, Y)
        extrude(d, ysk(d, 64.5, f"PCB_M25_{k}",
                       lambda s, x=px, z=pz: s.circle((x, 64.5, z), 1.05)),
                f"PCB_M25_{k}", 3.0, NY, cut=True)

    # M2.5 wrist-servo lug holes through rear/front posts (Y = +7.0 +- 5.0 and +27.5 +- 5.0)
    extrude(d, xsk(d, X0 - 12.0, "WRIST_SERVO_M25",
                   lambda s: [s.circle((X0 - 12.0, sy, sz), 1.35)
                              for sy in (2.0, 12.0, 22.5, 32.5)
                              for sz in (-14.75, 25.25)]),
            "WRIST_SERVO_M25", 24.0, X, cut=True)

    return finish_part(d, name, "Open skeletonized 3-tier forearm bay carrier (r_max=29.6 mm, zero servo overlap)")


def build_wrist_base_yoke():
    """Sculpted 2-DOF wrist base yoke: PCD 54 mount + Ø47.7 pilot + Pitch fork @ Y_UJ=-36 + clean fastener spacing."""
    name = "hand_wrist_base_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Flush Ø66.4 mm (r=33.2) flange ring (Y = -20.0..-15.14) + Ø47.7 mm centering pilot
    rev_y(d, "BASE_RING", [
        (16.0, -20.0),
        (32.4, -20.0),
        (33.2, Y_WRIST - 1.0),
        (33.2, Y_WRIST),
        (23.85, Y_WRIST),
        (23.85, Y_WRIST + 2.5),
        (16.0, Y_WRIST + 2.5),
    ], cx=X0, cz=Z0, radii=[0.4, 0.8, 0.5, 0.3, 0.2, 0.3, 0.3])

    # 2. Twin sculpted Pitch clevis forks at |X| = 10.0..14.2 mm (0.5 mm thrust-washer gap to r=9.5 spider!)
    # Z = -6.0..+5.3 mm (front trimmed 0.7 mm to clear rod at +44,-25!), Y = -42.0..-16.0 mm
    for side, x0, bx in (("L", X0 - 14.2, X0 - 15.0), ("R", X0 + 10.0, X0 + 15.0)):
        extrude(d, ysk(d, -20.0, f"PITCH_BRIDGE_{side}",
                       lambda s, cx=bx: s.rpoly(rect_pts((cx, -20.0, Z0 - 2.75), X, Z, 10.0, 6.5), [1.5] * 4)),
                f"PITCH_BRIDGE_{side}", 4.86, Y)
        extrude(d, xsk(d, x0, f"PITCH_EAR_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, -29.0, Z0 - 0.35), Y, Z, 26.0, 11.3), [5.4] * 4)),
                f"PITCH_EAR_{side}", 4.2, X)

    # 3. MR84ZZ (Ø8.08 x 3.1 mm) outer bearing pockets + Ø4.8 mm inner pin clearance bore
    extrude(d, xsk(d, X0 - 15.0, "PITCH_PIN_CLR",
                   lambda s: s.circle((X0 - 15.0, Y_UJ, Z0), R_PIN4_CLR)),
            "PITCH_PIN_CLR", 30.0, X, cut=True)
    extrude(d, xsk(d, X0 - 14.7, "PITCH_BRG_L",
                   lambda s: s.circle((X0 - 14.7, Y_UJ, Z0), R_MR84)),
            "PITCH_BRG_L", 3.6, X, cut=True)
    extrude(d, xsk(d, X0 + 14.7, "PITCH_BRG_R",
                   lambda s: s.circle((X0 + 14.7, Y_UJ, Z0), R_MR84)),
            "PITCH_BRG_R", 3.6, NX, cut=True)
    # 2x M2 retainer cap pilot holes per ear at (Y = Y_UJ + 6.0 = -30.0, Z = -3.2 & +0.8 -> clear of +Z relief!)
    extrude(d, xsk(d, X0 - 15.0, "PITCH_CAP_M2",
                   lambda s: [s.circle((X0 - 15.0, Y_UJ + 6.0, dz), 0.90) for dz in (-3.2, 0.8)]),
            "PITCH_CAP_M2", 30.0, X, cut=True)

    # 4. 6x M3 clearance holes + shallow Ø6.0 spotfaces on PCD 54.0 (r = 27.0)
    extrude(d, ysk(d, -21.0, "FLANGE_M3",
                   lambda s: [s.circle(pt_y(27.0, a, -21.0), 1.7) for a in WRIST_M3_ANGLES]),
            "FLANGE_M3", 9.0, Y, cut=True)
    extrude(d, ysk(d, -21.0, "FLANGE_CB",
                   lambda s: [s.circle(pt_y(27.0, a, -21.0), 3.0) for a in WRIST_M3_ANGLES]),
            "FLANGE_CB", 2.8, Y, cut=True)

    # 5. 2x M3 carrier tie-down holes at (X0 +- 14.0, Z = -14.0 -> r = 19.8 mm, 9.5 mm clear of PCD 54!)
    extrude(d, ysk(d, -21.0, "CARRIER_TIEDOWN_M3",
                   lambda s: [s.circle((X0 + dx, -21.0, Z0 - 14.0), 1.7) for dx in (-14.0, 14.0)]),
            "CARRIER_TIEDOWN_M3", 10.0, Y, cut=True)

    # 6. Pushrod & palm-ear pass-through slots (|X| = 9.0..18.5, Z = +0.5..+17.5 -> r_max = 22.8 mm, >=1.2 mm web to PCD 54!)
    for side, px in (("L", X0 - 13.75), ("R", X0 + 13.75)):
        extrude(d, ysk(d, -21.0, f"ROD_SLOT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -21.0, Z0 + 9.0), X, Z, 9.5, 17.0), [2.5] * 4)),
                f"ROD_SLOT_{side}", 9.5, Y, cut=True)

    # 7. Upper-front Pitch-ear relief above M2 cap holes (Y = -28.5..-16.0, Z = +2.2..+7.0)
    extrude(d, xsk(d, X0 - 15.0, "PITCH_UPPER_RELIEF",
                   lambda s: s.rpoly(rect_pts((X0 - 15.0, -22.25, Z0 + 4.6), Y, Z, 12.5, 4.8), [1.2] * 4)),
            "PITCH_UPPER_RELIEF", 30.0, X, cut=True)

    return finish_part(d, name, "2-DOF sculpted wrist base yoke (PCD 54 + Ø47.7 pilot + MR84ZZ Pitch fork @ Y=-36)")


def build_spider_ring():
    """CNC 6061-T6 hollow Ø19/Ø9.5x11 mm gimbal spider ring centered at Y_UJ=-36 with 4x blind Ø4x4.0 flat-bottom bores."""
    name = "hand_wrist_spider_ring"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    rev_y(d, "SPIDER_RING", [
        (4.75, Y_UJ - 5.5),
        (9.5,  Y_UJ - 5.5),
        (9.5,  Y_UJ + 5.5),
        (4.75, Y_UJ + 5.5),
    ], cx=X0, cz=Z0, radii=[0.4, 1.0, 1.0, 0.4])

    # 4x BLIND flat-bottom radial Ø4.0x4.0 mm stub-pin bores (0.75 mm solid wall to Ø9.5 mm Bowden bore!)
    extrude(d, xsk(d, X0 - 10.0, "STUB_PITCH_L",
                   lambda s: s.circle((X0 - 10.0, Y_UJ, Z0), R_STUB4)),
            "STUB_PITCH_L", 4.5, X, cut=True)
    extrude(d, xsk(d, X0 + 10.0, "STUB_PITCH_R",
                   lambda s: s.circle((X0 + 10.0, Y_UJ, Z0), R_STUB4)),
            "STUB_PITCH_R", 4.5, NX, cut=True)
    extrude(d, zsk(d, Z0 - 10.0, "STUB_DEV_REAR",
                   lambda s: s.circle((X0, Y_UJ, Z0 - 10.0), R_STUB4)),
            "STUB_DEV_REAR", 4.5, Z, cut=True)
    extrude(d, zsk(d, Z0 + 10.0, "STUB_DEV_FRONT",
                   lambda s: s.circle((X0, Y_UJ, Z0 + 10.0), R_STUB4)),
            "STUB_DEV_FRONT", 4.5, NZ, cut=True)

    return finish_part(d, name, "CNC 6061-T6 hollow Ø19/Ø9.5x11 mm spider ring (4x blind flat-bottom Ø4x4.0 bores)")


def build_palm_yoke():
    """Sculpted palm output yoke: Deviation fork @ Y_UJ=-36 + beefed X-aligned M3 ball-stud ears + 7 mm palm flange."""
    name = "hand_wrist_palm_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Slim 19x56 mm palm root flange at Y = -58.5..-51.5 (7.0 mm thick)
    extrude(d, ysk(d, -58.5, "PALM_FLANGE",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0), X, Z, 56.0, 19.0), [4.5] * 4)),
            "PALM_FLANGE", 7.0, Y)

    # 2. Central Deviation-fork base bridge (X = X0 +- 6.0, Z = -14.8..+14.8, Y = -58.5..-49.5)
    extrude(d, ysk(d, -58.5, "DEV_BRIDGE",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0), X, Z, 12.0, 29.6), [2.5] * 4)),
            "DEV_BRIDGE", 9.0, Y)

    # 3. Twin sculpted Deviation clevis forks at |Z| = 10.0..14.8 mm (0.5 mm thrust-washer gap to r=9.5 spider!)
    for side, z0 in (("REAR", -14.8), ("FRONT", 10.0)):
        extrude(d, zsk(d, z0, f"DEV_EAR_{side}",
                       lambda s, z=z0: s.rpoly(rect_pts((X0, -42.5, z), X, Y, 12.0, 24.5), [5.8] * 4)),
                f"DEV_EAR_{side}", 4.8, Z)

    # 4. Beefed twin outboard X-aligned M3 ball-stud ears at |X| = 8.0..12.5 (4.5 mm thick), Z = +10.2..+18.2 (8.0 mm wide!)
    # Top at Y = -32.2 mm -> 2.25 mm solid wall ABOVE Ø3.1 mm M3 bore at Y_UJ = -36.0!
    # A 3.0 mm standoff M3 steel ball stud on X = +-12.5 puts ball center at EXACT (+-15.5, 0.0, +14.0)!
    extrude(d, ysk(d, -58.5, "EAR_APRON",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0 + 12.0), X, Z, 25.0, 12.4), [2.5] * 4)),
            "EAR_APRON", 7.0, Y)
    for side, x0 in (("L", X0 - 12.5), ("R", X0 + 8.0)):
        extrude(d, xsk(d, x0, f"PUSHROD_EAR_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, -43.5, Z0 + 14.2), Y, Z, 22.6, 8.0), [3.6] * 4)),
                f"PUSHROD_EAR_{side}", 4.5, X)
    # M3 steel ball-stud clearance bores along +-X at (Y_UJ = -36.0, Z = +14.0) (with inboard M3 locknut!)
    extrude(d, xsk(d, X0 - 13.0, "PUSHROD_STUD_L",
                   lambda s: s.circle((X0 - 13.0, Y_UJ, Z0 + 14.0), 1.55)),
            "PUSHROD_STUD_L", 5.5, X, cut=True)
    extrude(d, xsk(d, X0 + 13.0, "PUSHROD_STUD_R",
                   lambda s: s.circle((X0 + 13.0, Y_UJ, Z0 + 14.0), 1.55)),
            "PUSHROD_STUD_R", 5.5, NX, cut=True)

    # 5. Central Ø9.5 mm hollow Bowden tunnel
    rev_y(d, "PALM_BOWDEN_BORE", [
        (0.0, -59.0), (4.75, -59.0), (4.75, -49.0), (0.0, -49.0),
    ], cx=X0, cz=Z0, cut=True)

    # 6. MR84ZZ (Ø8.08 x 3.1 mm) outer bearing pockets + Ø4.8 mm inner pin clearance bores + M2 cap holes
    extrude(d, zsk(d, -15.5, "DEV_PIN_CLR",
                   lambda s: s.circle((X0, Y_UJ, -15.5), R_PIN4_CLR)),
            "DEV_PIN_CLR", 31.0, Z, cut=True)
    extrude(d, zsk(d, -15.3, "DEV_BRG_REAR",
                   lambda s: s.circle((X0, Y_UJ, -15.3), R_MR84)),
            "DEV_BRG_REAR", 3.6, Z, cut=True)
    extrude(d, zsk(d, 15.3, "DEV_BRG_FRONT",
                   lambda s: s.circle((X0, Y_UJ, 15.3), R_MR84)),
            "DEV_BRG_FRONT", 3.6, NZ, cut=True)
    extrude(d, zsk(d, -15.5, "DEV_CAP_M2",
                   lambda s: [s.circle((X0 + dx, Y_UJ - 6.5, -15.5), 0.90) for dx in (-3.2, 3.2)]),
            "DEV_CAP_M2", 31.0, Z, cut=True)

    # 7. 4x M3 palm root mounting clearance holes at (X0 +- 21.0, Z = +-4.5)
    extrude(d, ysk(d, -59.0, "PALM_MOUNT_M3",
                   lambda s: [s.circle((X0 + dx, -59.0, dz), 1.7)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "PALM_MOUNT_M3", 8.5, Y, cut=True)

    return finish_part(d, name, "2-DOF sculpted palm output yoke (MR84ZZ Deviation fork + beefed X-aligned M3 ears)")


def build_horn_ref():
    """Reference solid for stock CNC 6061-T6 25T aluminum servo horn (R=17.0 mm C-to-C, 3.5 mm thick)."""
    name = "hand_wrist_horn_25t_ref"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    extrude(d, xsk(d, 0.0, "HORN_BODY",
                   lambda s: s.rpoly(rect_pts((0.0, 0.0, W.R_CRANK * 0.5), Y, Z, 8.4, W.R_CRANK + 8.4), [4.0] * 4)),
            "HORN_BODY", 3.5, X)
    extrude(d, xsk(d, -0.5, "SPLINE_HUB",
                   lambda s: s.circle((0.0, 0.0, 0.0), 2.50)),
            "SPLINE_HUB", 4.5, X, cut=True)
    extrude(d, xsk(d, -0.5, "BALL_BORE",
                   lambda s: s.circle((0.0, 0.0, W.R_CRANK), 1.50)),
            "BALL_BORE", 4.5, X, cut=True)
    return finish_part(d, name, "Reference CNC 6061-T6 25T aluminum servo horn (17.0 mm C-to-C)")


JOBS = {
    "bay_carrier": build_bay_carrier,
    "base_yoke": build_wrist_base_yoke,
    "spider": build_spider_ring,
    "palm_yoke": build_palm_yoke,
    "horn": build_horn_ref,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    masses = {}
    try:
        for k in sel:
            log(f"\n==== WRIST 2-DOF v3: {k} ====")
            masses[k] = round(JOBS[k](), 2)
        summary_path = W_WIP / "wrist_2dof_mass_summary.json"
        existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
        existing.update(masses)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL WRIST 2-DOF v3 PARTS DONE: {masses}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

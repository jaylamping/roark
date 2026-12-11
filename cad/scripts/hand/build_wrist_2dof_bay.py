"""Build Layout 2A 2-DOF Hollow U-Joint Wrist & Open Skeletonized Forearm Bay Carrier (v2, Torso Frame, mm).

Mounts directly to forearm_p1_lower_cartridge_left (Y = -15.14..64.0 mm, Ø60.8 mm proximal throat,
Ø48.0 mm distal opening, 6x M3 wrist flange on PCD 54.0 mm at Y = -15.14 mm) with ZERO cartridge edits:
  - Open skeletonized forearm_bay_carrier_left (r_max = 29.6 mm < 30.4 mm throat) loads from top with all
    8 servos + Ø58 mm PCB pre-assembled and bolts directly to hand_wrist_base_yoke_left via 2x M3 tie-downs.
  - Real Y-staggered HLS3915M wrist servos (23 mm shaft axis along +-X) + stock CNC 25T metal horns (R=21 mm).
  - Sculpted hollow U-joint centered at Y_UJ = -36.0 mm with CNC 6061-T6 Ø20/Ø10x11 mm blind-stub-pin spider,
    MR84ZZ (Ø8xØ4x3 mm, C0=180 N) bearings, Ø4.8 mm cleared inner bores, and X-aligned M3 ball-stud palm ears.

Outputs -> cad/_wip/wrist_2dof/{parts,stl,step}/:
  1. forearm_bay_carrier_left   (PET-GF15: open skeletonized 3-tier carrier, ~45 g, loads through Ø60.8 throat)
  2. hand_wrist_base_yoke_left  (PET-GF15: PCD 54 mount + Ø47.7 pilot + sculpted Pitch fork @ Y_UJ=-36 + rod slots)
  3. hand_wrist_spider_ring     (CNC 6061-T6: hollow Ø20/Ø10x11 mm gimbal ring w/ 4x blind Ø4 stub-pin bores)
  4. hand_wrist_palm_yoke_left  (PET-GF15: sculpted Deviation fork + X-aligned M3 ball-stud ears + 19x56 palm root)
  5. hand_wrist_horn_25t_ref    (CNC 6061-T6 ref: stock 21.0 mm 25T aluminum servo horn, qty 2)
"""
from __future__ import annotations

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
R_STUB4 = 2.00          # Ø4.00 mm blind press/threaded stub-pin bore in 6061-T6 spider
R_PTFE = 0.92           # Ø1.84 mm pocket for Ø1.6 mm PTFE micro-Bowden sheath


def build_bay_carrier():
    """Open skeletonized 3-tier carrier (r_max=29.6 mm < 30.4 mm throat) for 2x HLS3915M + 6x HLS3606M + Ø58 PCB."""
    name = "forearm_bay_carrier_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Bottom seating & retention ring (Y = -9.0..-5.0, r = 17.5..29.6) seating on cartridge Y=-9.14 shelf
    rev_y(d, "BOT_RING", [
        (17.5, -9.0),
        (29.6, -9.0),
        (29.6, -5.0),
        (17.5, -5.0),
    ], cx=X0, cz=Z0, radii=[0.3, 0.5, 0.5, 0.3])

    # Open front pushrod & horn cutouts in bottom ring (|X| = 10.8..22.5, Z = 0.0..23.0) so rods and horns pass cleanly
    for side, px in (("L", X0 - 16.65), ("R", X0 + 16.65)):
        extrude(d, ysk(d, -9.5, f"BOT_ROD_CUT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -9.5, Z0 + 12.0), X, Z, 11.7, 23.0), [2.5] * 4)),
                f"BOT_ROD_CUT_{side}", 5.5, Y, cut=True)

    # 2x M3 heat-set insert bosses on rear of bottom ring (X0 +- 10.0, Z = -20.0 -> r=22.36 < 24.0 distal bore)
    extrude(d, ysk(d, -9.0, "BOT_TIEDOWN_PAD",
                   lambda s: s.rpoly(rect_pts((X0, -9.0, Z0 - 20.0), X, Z, 28.0, 8.0), [2.5] * 4)),
            "BOT_TIEDOWN_PAD", 4.5, Y)
    extrude(d, ysk(d, -9.5, "BOT_TIEDOWN_M3",
                   lambda s: [s.circle((X0 + dx, -9.5, Z0 - 20.0), 2.1) for dx in (-10.0, 10.0)]),
            "BOT_TIEDOWN_M3", 5.5, Y, cut=True)

    # 2. Rear structural spine (Y = -9.0..+58.5, X = X0 +- 11.5, Z = -23.5..-19.5) — leaves Z=-19.5..-12.5 open for Bowden!
    extrude(d, ysk(d, -9.0, "REAR_SPINE",
                   lambda s: s.rpoly(rect_pts((X0, -9.0, Z0 - 21.5), X, Z, 23.0, 4.0), [1.2] * 4)),
            "REAR_SPINE", 67.5, Y)

    # 3. Left/Right HLS3915M mounting cradles (Y = -9.0..+32.0, |X| = 8.0..10.5 — strictly inboard of X=+-11.5 horn faces!)
    # Completely open at |X| >= 11.0 around shaft/horn sweep zone so stock CNC 25T horns sweep in free air!
    for side, x0 in (("L", X0 - 10.5), ("R", X0 + 8.0)):
        # Rear mounting ear pillar (Z = -15.5..-11.5)
        extrude(d, ysk(d, -9.0, f"WRIST_POST_REAR_{side}",
                       lambda s, cx=x0 + 1.25: s.rpoly(rect_pts((cx, -9.0, Z0 - 13.5), X, Z, 2.5, 4.0), [0.6] * 4)),
                f"WRIST_POST_REAR_{side}", 42.0, Y)
        # Front mounting ear pillar (Z = +20.0..+24.0 -> r = hypot(10.5, 24) = 26.2 mm < 29.6 mm!)
        extrude(d, ysk(d, -9.0, f"WRIST_POST_FRONT_{side}",
                       lambda s, cx=x0 + 1.25: s.rpoly(rect_pts((cx, -9.0, Z0 + 22.0), X, Z, 2.5, 4.0), [0.6] * 4)),
                f"WRIST_POST_FRONT_{side}", 42.0, Y)

    # Tie rear wrist posts back into rear spine at Y = +30.5..+33.0
    for tag, y0 in (("MID_SHELF", 30.5),):
        rev_y(d, tag, [
            (18.0, y0),
            (29.6, y0),
            (29.6, y0 + 2.5),
            (18.0, y0 + 2.5),
        ], cx=X0, cz=Z0, radii=[0.3, 0.4, 0.4, 0.3])

    # Mid-shelf bridge tying spine + wrist posts + Bowden comb (Y = 30.5..33.0, Z = -23.5..+24.0)
    extrude(d, ysk(d, 30.5, "MID_BRIDGE",
                   lambda s: s.rpoly(rect_pts((X0, 30.5, Z0), X, Z, 22.0, 47.0), [3.5] * 4)),
            "MID_BRIDGE", 2.5, Y)
    # Cut horn clearance slots on left/right of mid shelf & bottom ring (|X| = 11.0..22.0, Z = -8..+24)
    for side, px in (("L", X0 - 16.5), ("R", X0 + 16.5)):
        extrude(d, ysk(d, 30.0, f"MID_HORN_CUT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, 30.0, Z0 + 8.0), X, Z, 11.0, 30.0), [2.5] * 4)),
                f"MID_HORN_CUT_{side}", 3.5, Y, cut=True)
    # Cut large spool/wire lightening window in mid bridge + rear 6x PTFE anchor holes (Z = -16.5..-13.5)
    extrude(d, ysk(d, 30.0, "MID_WINDOW",
                   lambda s: s.rpoly(rect_pts((X0, 30.0, Z0 + 6.0), X, Z, 20.0, 26.0), [3.0] * 4)),
            "MID_WINDOW", 3.5, Y, cut=True)
    extrude(d, ysk(d, 30.0, "PTFE_ANCHORS",
                   lambda s: [s.circle((X0 + dx, 30.0, Z0 - 15.0 + dz), R_PTFE)
                              for dx in (-4.8, 0.0, 4.8) for dz in (-1.8, 1.8)]),
            "PTFE_ANCHORS", 3.5, Y, cut=True)

    # 4. Open top-loading 3x2 HLS3606M upper tray (Y = 33.0..58.5) — outer thin ring + 2x cross-bars
    # Open top so all 6 HLS3606M servos drop straight in from above and bolt to the mid/top rails!
    rev_y(d, "TOP_RING", [
        (25.0, 56.0),
        (29.6, 56.0),
        (29.6, 58.5),
        (25.0, 58.5),
    ], cx=X0, cz=Z0, radii=[0.3, 0.4, 0.4, 0.3])

    # 2x vertical side tie columns (X = X0 +- 26.5, Z = 0, Y = 30.5..58.5) tying mid ring to top ring
    for side, cx in (("L", X0 - 26.8), ("R", X0 + 26.8)):
        extrude(d, ysk(d, 30.5, f"UPPER_COL_{side}",
                       lambda s, x=cx: s.rpoly(rect_pts((x, 30.5, Z0), X, Z, 4.5, 10.0), [1.5] * 4)),
                f"UPPER_COL_{side}", 28.0, Y)

    # 2x horizontal finger-servo mounting cross-bars at Y = 56.0..58.5 (Z = -13.0 and +13.0)
    for tag, cz in (("FINGER_BAR_REAR", -13.0), ("FINGER_BAR_FRONT", 13.0)):
        extrude(d, ysk(d, 56.0, tag,
                       lambda s, z=cz: s.rpoly(rect_pts((X0, 56.0, z), X, Z, 50.0, 3.2), [1.0] * 4)),
                tag, 2.5, Y)

    # 5. 4x raised M2.5 PCB standoffs (r = 23.5 mm @ +-45, +-135 deg, Y = 58.5..61.5 mm) for Ø58 mm PCB
    for k, ang in enumerate((45.0, 135.0, 225.0, 315.0)):
        px, _, pz = pt_y(23.5, ang, 58.5)
        extrude(d, ysk(d, 58.0, f"PCB_BOSS_{k}",
                       lambda s, x=px, z=pz: s.circle((x, 58.0, z), 2.8)),
                f"PCB_BOSS_{k}", 3.5, Y)
        extrude(d, ysk(d, 62.0, f"PCB_M25_{k}",
                       lambda s, x=px, z=pz: s.circle((x, 62.0, z), 1.05)),
                f"PCB_M25_{k}", 5.0, NY, cut=True)

    # Rear BAY_CABLE_IN relief notch in top ring (Z = -30..-24, X = X0 +- 6.0)
    extrude(d, ysk(d, 55.5, "CABLE_NOTCH",
                   lambda s: s.rpoly(rect_pts((X0, 55.5, Z0 - 27.5), X, Z, 12.0, 7.0), [2.0] * 4)),
            "CABLE_NOTCH", 4.0, Y, cut=True)

    # M2.5 mounting holes for both HLS3915M wrist servos (Y = +1.0 and +21.5, Z = -13.5 and +22.0)
    extrude(d, xsk(d, X0 - 15.0, "WRIST_SERVO_M25",
                   lambda s: [s.circle((X0 - 15.0, sy, sz), 1.35)
                              for sy in (1.0 - 6.0, 1.0 + 6.0, 21.5 - 6.0, 21.5 + 6.0)
                              for sz in (-13.5, 22.0)]),
            "WRIST_SERVO_M25", 30.0, X, cut=True)

    return finish_part(d, name, "Open skeletonized 3-tier forearm bay carrier (r_max=29.6 mm, loads through Ø60.8 throat)")


def build_wrist_base_yoke():
    """Sculpted 2-DOF wrist base yoke: PCD 54 mount + Ø47.7 pilot + Pitch fork @ Y_UJ=-36 + wide pushrod slots."""
    name = "hand_wrist_base_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Flush Ø66.4 mm (r=33.2, matches cartridge OD!) flange ring (Y = -20.0..-15.14) + Ø47.7 mm centering pilot
    rev_y(d, "BASE_RING", [
        (16.5, -20.0),
        (32.4, -20.0),
        (33.2, Y_WRIST - 1.0),
        (33.2, Y_WRIST),
        (23.85, Y_WRIST),
        (23.85, Y_WRIST + 2.5),
        (16.5, Y_WRIST + 2.5),
    ], cx=X0, cz=Z0, radii=[0.4, 0.8, 0.5, 0.3, 0.2, 0.3, 0.3])

    # 2. Twin sculpted Pitch clevis forks at |X| = 10.2..14.7 mm (4.5 mm thick -> 1.5 mm backing lip behind 3.0 mm MR84ZZ!)
    # Z = -6.0..+6.0 mm (2.0 mm wall around Ø8.08 MR84ZZ), Y = -42.0..-16.0 mm with R=5.8 mm tip at Y_UJ = -36.0 mm
    # Plus rear shoulder gussets (|X| = 10.2..20.0, Z = -6.0..+0.5, Y = -20.0..-15.14) tying forks solidly into BASE_RING!
    for side, x0, bx in (("L", X0 - 14.7, X0 - 15.1), ("R", X0 + 10.2, X0 + 15.1)):
        extrude(d, ysk(d, -20.0, f"PITCH_BRIDGE_{side}",
                       lambda s, cx=bx: s.rpoly(rect_pts((cx, -20.0, Z0 - 2.75), X, Z, 9.8, 6.5), [1.5] * 4)),
                f"PITCH_BRIDGE_{side}", 4.86, Y)
        extrude(d, xsk(d, x0, f"PITCH_EAR_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, -29.0, Z0), Y, Z, 26.0, 12.0), [5.8] * 4)),
                f"PITCH_EAR_{side}", 4.5, X)

    # 3. MR84ZZ (Ø8.08 x 3.1 mm) outer bearing pockets + Ø4.8 mm inner pin clearance bore (pin never rubs plastic!)
    extrude(d, xsk(d, X0 - 15.5, "PITCH_PIN_CLR",
                   lambda s: s.circle((X0 - 15.5, Y_UJ, Z0), R_PIN4_CLR)),
            "PITCH_PIN_CLR", 31.0, X, cut=True)
    extrude(d, xsk(d, X0 - 15.2, "PITCH_BRG_L",
                   lambda s: s.circle((X0 - 15.2, Y_UJ, Z0), R_MR84)),
            "PITCH_BRG_L", 3.6, X, cut=True)
    extrude(d, xsk(d, X0 + 15.2, "PITCH_BRG_R",
                   lambda s: s.circle((X0 + 15.2, Y_UJ, Z0), R_MR84)),
            "PITCH_BRG_R", 3.6, NX, cut=True)
    # 2x M2 retainer cap pilot holes per ear above bearing seat (Y = Y_UJ + 7.2, Z = +-3.2)
    extrude(d, xsk(d, X0 - 15.5, "PITCH_CAP_M2",
                   lambda s: [s.circle((X0 - 15.5, Y_UJ + 7.2, dz), 0.90) for dz in (-3.2, 3.2)]),
            "PITCH_CAP_M2", 31.0, X, cut=True)

    # 4. 6x M3 clearance holes + shallow Ø6.0 spotfaces on PCD 54.0 (r = 27.0) — strictly inside r = 32.4!
    extrude(d, ysk(d, -21.0, "FLANGE_M3",
                   lambda s: [s.circle(pt_y(27.0, a, -21.0), 1.7) for a in WRIST_M3_ANGLES]),
            "FLANGE_M3", 9.0, Y, cut=True)
    extrude(d, ysk(d, -21.0, "FLANGE_CB",
                   lambda s: [s.circle(pt_y(27.0, a, -21.0), 3.0) for a in WRIST_M3_ANGLES]),
            "FLANGE_CB", 2.8, Y, cut=True)

    # 5. 2x M3 carrier tie-down clearance holes at (X0 +- 10.0, Z = -20.0) bolting up into forearm_bay_carrier_left
    extrude(d, ysk(d, -21.0, "CARRIER_TIEDOWN_M3",
                   lambda s: [s.circle((X0 + dx, -21.0, Z0 - 20.0), 1.7) for dx in (-10.0, 10.0)]),
            "CARRIER_TIEDOWN_M3", 10.0, Y, cut=True)

    # 6. Wide twin pushrod & palm-ear pass-through slots (|X| = 8.5..21.5, Z = +1.5..+21.5) clearing full sweep!
    for side, px in (("L", X0 - 15.0), ("R", X0 + 15.0)):
        extrude(d, ysk(d, -21.0, f"ROD_SLOT_{side}",
                       lambda s, cx=px: s.rpoly(rect_pts((cx, -21.0, Z0 + 11.5), X, Z, 13.0, 20.0), [2.5] * 4)),
                f"ROD_SLOT_{side}", 9.5, Y, cut=True)

    # 7. Upper-front Pitch-ear relief above MR84ZZ bearing (Y = -28.0..-16.0, Z = +1.0..+7.0) so palm ear clears at -55 deg pitch!
    extrude(d, xsk(d, X0 - 16.0, "PITCH_UPPER_RELIEF",
                   lambda s: s.rpoly(rect_pts((X0 - 16.0, -22.0, Z0 + 4.0), Y, Z, 12.0, 6.0), [1.5] * 4)),
            "PITCH_UPPER_RELIEF", 32.0, X, cut=True)

    return finish_part(d, name, "2-DOF sculpted wrist base yoke (PCD 54 + Ø47.7 pilot + MR84ZZ Pitch fork @ Y=-36)")


def build_spider_ring():
    """CNC 6061-T6 hollow Ø20/Ø10x11 mm gimbal spider ring centered at Y_UJ=-36 with 4x blind Ø4 stub-pin bores."""
    name = "hand_wrist_spider_ring"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    rev_y(d, "SPIDER_RING", [
        (5.0,  Y_UJ - 5.5),
        (10.0, Y_UJ - 5.5),
        (10.0, Y_UJ + 5.5),
        (5.0,  Y_UJ + 5.5),
    ], cx=X0, cz=Z0, radii=[0.5, 1.2, 1.2, 0.5])

    # 4x BLIND radial Ø4.0 mm stub-pin bores (4.5 mm deep from r=10.0 -> stop at r=5.5, 0.5 mm short of Ø10 bore!)
    extrude(d, xsk(d, X0 - 10.5, "STUB_PITCH_L",
                   lambda s: s.circle((X0 - 10.5, Y_UJ, Z0), R_STUB4)),
            "STUB_PITCH_L", 5.0, X, cut=True)
    extrude(d, xsk(d, X0 + 10.5, "STUB_PITCH_R",
                   lambda s: s.circle((X0 + 10.5, Y_UJ, Z0), R_STUB4)),
            "STUB_PITCH_R", 5.0, NX, cut=True)
    extrude(d, zsk(d, Z0 - 10.5, "STUB_DEV_REAR",
                   lambda s: s.circle((X0, Y_UJ, Z0 - 10.5), R_STUB4)),
            "STUB_DEV_REAR", 5.0, Z, cut=True)
    extrude(d, zsk(d, Z0 + 10.5, "STUB_DEV_FRONT",
                   lambda s: s.circle((X0, Y_UJ, Z0 + 10.5), R_STUB4)),
            "STUB_DEV_FRONT", 5.0, NZ, cut=True)

    return finish_part(d, name, "CNC 6061-T6 hollow Ø20/Ø10x11 mm spider ring (4x blind Ø4 stub-pin bores)")


def build_palm_yoke():
    """Sculpted palm output yoke: Deviation fork @ Y_UJ=-36 + X-aligned M3 ball-stud ears + 19x56 palm root @ Y=-56."""
    name = "hand_wrist_palm_yoke_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Slim 19x56 mm palm root flange at Y = -58.5..-51.5 (7.0 mm thick, top at -51.5 -> unchanged 0-clash clearance!)
    extrude(d, ysk(d, -58.5, "PALM_FLANGE",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0), X, Z, 56.0, 19.0), [4.5] * 4)),
            "PALM_FLANGE", 7.0, Y)

    # 2. Central Deviation-fork base bridge (X = X0 +- 6.0, Z = -15.0..+15.0, Y = -58.5..-49.5)
    extrude(d, ysk(d, -58.5, "DEV_BRIDGE",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0), X, Z, 12.0, 30.0), [2.5] * 4)),
            "DEV_BRIDGE", 9.0, Y)

    # 3. Twin sculpted Deviation clevis forks rising to Y_UJ = -36.0 at Z = +-10.2..+-15.0 mm (4.8 mm thick, 12 mm wide!)
    for side, z0 in (("REAR", -15.0), ("FRONT", 10.2)):
        extrude(d, zsk(d, z0, f"DEV_EAR_{side}",
                       lambda s, z=z0: s.rpoly(rect_pts((X0, -42.5, z), X, Y, 12.0, 24.5), [5.8] * 4)),
                f"DEV_EAR_{side}", 4.8, Z)

    # 4. Twin outboard X-aligned M3 ball-stud ears at |X| = 10.5..14.8 (4.3 mm thick), Z = +14.0..+21.0 (7.0 mm wide!)
    # A 3.2 mm standoff M3 steel ball stud on the outer X = +-14.8 face puts the ball center at EXACT (+-18.0, 0, +17.0)!
    extrude(d, ysk(d, -58.5, "EAR_APRON",
                   lambda s: s.rpoly(rect_pts((X0, -58.5, Z0 + 14.0), X, Z, 29.6, 14.0), [2.5] * 4)),
            "EAR_APRON", 7.0, Y)
    for side, x0 in (("L", X0 - 14.8), ("R", X0 + 10.5)):
        extrude(d, xsk(d, x0, f"PUSHROD_EAR_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, -44.0, Z0 + 17.5), Y, Z, 21.0, 7.0), [3.2] * 4)),
                f"PUSHROD_EAR_{side}", 4.3, X)
    # M3 threaded/heat-set ball-stud bores along +-X at (Y_UJ = -36.0, Z = +17.0)
    extrude(d, xsk(d, X0 - 15.5, "PUSHROD_STUD_L",
                   lambda s: s.circle((X0 - 15.5, Y_UJ, Z0 + 17.0), 1.55)),
            "PUSHROD_STUD_L", 5.5, X, cut=True)
    extrude(d, xsk(d, X0 + 15.5, "PUSHROD_STUD_R",
                   lambda s: s.circle((X0 + 15.5, Y_UJ, Z0 + 17.0), 1.55)),
            "PUSHROD_STUD_R", 5.5, NX, cut=True)

    # 5. Central Ø10 mm hollow Bowden tunnel + 6x distal PTFE sheath anchor pockets
    rev_y(d, "PALM_BOWDEN_BORE", [
        (0.0, -59.0), (5.0, -59.0), (5.0, -49.0), (0.0, -49.0),
    ], cx=X0, cz=Z0, cut=True)

    # 6. MR84ZZ (Ø8.08 x 3.1 mm) outer bearing pockets + Ø4.8 mm inner pin clearance bores + M2 cap holes
    extrude(d, zsk(d, -16.0, "DEV_PIN_CLR",
                   lambda s: s.circle((X0, Y_UJ, -16.0), R_PIN4_CLR)),
            "DEV_PIN_CLR", 32.0, Z, cut=True)
    extrude(d, zsk(d, -15.5, "DEV_BRG_REAR",
                   lambda s: s.circle((X0, Y_UJ, -15.5), R_MR84)),
            "DEV_BRG_REAR", 3.6, Z, cut=True)
    extrude(d, zsk(d, 15.5, "DEV_BRG_FRONT",
                   lambda s: s.circle((X0, Y_UJ, 15.5), R_MR84)),
            "DEV_BRG_FRONT", 3.6, NZ, cut=True)
    extrude(d, zsk(d, -16.0, "DEV_CAP_M2",
                   lambda s: [s.circle((X0 + dx, Y_UJ - 6.5, -16.0), 0.90) for dx in (-3.2, 3.2)]),
            "DEV_CAP_M2", 32.0, Z, cut=True)

    # 7. 4x M3 palm root mounting clearance holes at (X0 +- 21.0, Z = +-4.5)
    extrude(d, ysk(d, -59.0, "PALM_MOUNT_M3",
                   lambda s: [s.circle((X0 + dx, -59.0, dz), 1.7)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "PALM_MOUNT_M3", 8.5, Y, cut=True)

    return finish_part(d, name, "2-DOF sculpted palm output yoke (MR84ZZ Deviation fork + X-aligned M3 ball-stud ears)")


def build_horn_ref():
    """Reference solid for stock CNC 6061-T6 25T aluminum servo horn (R=21.0 mm C-to-C, M2.5 center screw, M3 ball bore)."""
    name = "hand_wrist_horn_25t_ref"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Clean rounded rectangle capsule (tangent lines & arcs via rpoly) in Y-Z plane at X=0..4.0 mm
    extrude(d, xsk(d, 0.0, "HORN_BODY",
                   lambda s: s.rpoly(rect_pts((0.0, 0.0, W.R_CRANK * 0.5), Y, Z, 9.0, W.R_CRANK + 9.0), [4.3] * 4)),
            "HORN_BODY", 4.0, X)
    # Center M2.5 horn screw clearance bore + 25T spline counterbore (reference)
    extrude(d, xsk(d, -0.5, "SPLINE_HUB",
                   lambda s: s.circle((0.0, 0.0, 0.0), 2.50)),
            "SPLINE_HUB", 5.0, X, cut=True)
    # M3 ball-stud bore at Z = R_CRANK (21.0 mm)
    extrude(d, xsk(d, -0.5, "BALL_BORE",
                   lambda s: s.circle((0.0, 0.0, W.R_CRANK), 1.50)),
            "BALL_BORE", 5.0, X, cut=True)
    return finish_part(d, name, "Reference CNC 6061-T6 25T aluminum servo horn (21.0 mm C-to-C)")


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
            log(f"\n==== WRIST 2-DOF v2: {k} ====")
            masses[k] = round(JOBS[k](), 2)
        summary_path = W_WIP / "wrist_2dof_mass_summary.json"
        existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
        existing.update(masses)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL WRIST 2-DOF v2 PARTS DONE: {masses}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

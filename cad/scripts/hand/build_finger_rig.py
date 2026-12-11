"""Build Phase 1 Single-Finger + 60 deg PTFE Bowden Bench Rig in SolidWorks (mm).

Validates the exact Layout 2A mechanics before building the full 5-finger palm:
  - 78 mm Index finger (38 / 22 / 18 mm) using closed-loop synthesized 4-bar coordinates (solve_4bar.py)
  - Loop 1 (MCP lever -> PIP): A = (-2.50, -6.00), B = r 6.20 @ 150 deg, L_bar1 = 36.29 mm (mu_min = 44.5 deg)
  - Loop 2 (PIP -> DIP):       C = (-0.50, -5.20), D = r 6.30 @ 145 deg, L_bar2 = 19.45 mm (mu_min = 56.2 deg)
  - All finger pivots use MR52ZZ (2x5x2.5 mm) bearings + undersized Ø2 mm stainless pins (McMaster 97049A104)
  - Bench base mounts 1x Feetech HLS3606M (23x12x27.5 mm) + Ø12 mm spool + Ø1.6 mm PTFE Bowden anchor
    + quick-swap 0 deg & 60 deg mock wrist sockets (42 mm span) to prove < 2 mm wrist-bend decoupling!

Outputs -> cad/_wip/finger_rig/{parts,stl,step}/:
  1. rig_base_block
  2. rig_servo_spool
  3. rig_knuckle_mount
  4. rig_mcp_drive_lever
  5. rig_proximal_phalanx
  6. rig_middle_phalanx
  7. rig_distal_phalanx
  8. rig_bar1_36p29
  9. rig_bar2_19p45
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
    rect_pts, rev_y, xsk, ysk, zsk,
)

REPO = SCRIPTS_DIR.parent.parent
RIG_WIP = REPO / "cad" / "_wip" / "finger_rig"
H.PARTS_DIR = RIG_WIP / "parts"
H.STL_DIR = RIG_WIP / "stl"
H.STEP_DIR = RIG_WIP / "step"
for _d in (H.PARTS_DIR, H.STL_DIR, H.STEP_DIR):
    _d.mkdir(parents=True, exist_ok=True)
PARTS_DIR = H.PARTS_DIR

# ---- Exact Kinematic Constants (mm, from solve_4bar.py) ----
L1, L2, L3 = 38.0, 22.0, 18.0
A_XY = (-2.50, -6.00)
B_R, B_PHI_DEG = 6.20, 150.0
L_BAR1 = 36.29
C_XY = (-0.50, -5.20)
D_R, D_PHI_DEG = 6.30, 145.0
L_BAR2 = 19.45

# Hardware bores (FDM PET-GF15 tuned clearances)
R_PIN_SLIP = 1.05       # Ø2.10 mm slip fit for undersized Ø2 mm stainless pin
R_PIN_PRESS = 0.98      # Ø1.96 mm light press fit for fixed pin anchor
R_MR52 = 2.54           # Ø5.08 mm seat for Ø5.0 mm MR52ZZ bearing (2.5 mm wide)
R_PTFE = 0.92           # Ø1.84 mm pocket for Ø1.6 mm OD PTFE micro-Bowden tube
R_CABLE = 0.65          # Ø1.30 mm pass-through for Ø0.6 mm braided Vectran cord


def _capsule_pts_xy(x0, y0, x1, y1, r, z=0.0, n=16):
    """Rounded stadium/capsule polygon in XY plane at z."""
    dx, dy = x1 - x0, y1 - y0
    ang = math.atan2(dy, dx)
    pts = []
    # Semicircle around (x1, y1) from ang - pi/2 to ang + pi/2
    for i in range(n + 1):
        a = ang - math.pi / 2.0 + math.pi * i / n
        pts.append((x1 + r * math.cos(a), y1 + r * math.sin(a), z))
    # Semicircle around (x0, y0) from ang + pi/2 to ang + 3*pi/2
    for i in range(n + 1):
        a = ang + math.pi / 2.0 + math.pi * i / n
        pts.append((x0 + r * math.cos(a), y0 + r * math.sin(a), z))
    return pts


def build_base_block():
    """Desktop bench base: HLS3606M pocket + Bowden anchor + 0 deg / 60 deg quick-swap wrist sockets."""
    name = "rig_base_block"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Main slab: X = 0..100, Y = 0..24, Z = -28..+28 (56 mm wide)
    extrude(d, ysk(d, 0.0, "BASE_SLAB",
                   lambda s: s.rpoly(rect_pts((50.0, 0.0, 0.0), X, Z, 100.0, 56.0), [4.0] * 4)),
            "BASE_SLAB", 24.0, Y)

    # Raised HLS3606M servo tower at X = 6..36, Y = 24..46, Z = -14..+14
    extrude(d, ysk(d, 24.0, "SERVO_TOWER",
                   lambda s: s.rpoly(rect_pts((21.0, 24.0, 0.0), X, Z, 30.0, 28.0), [3.0] * 4)),
            "SERVO_TOWER", 22.0, Y)
    # HLS3606M body pocket (23.4 x 12.4 mm, centered at X=21, Z=0, Y=18..47)
    extrude(d, ysk(d, 47.0, "SERVO_POCKET",
                   lambda s: s.poly(rect_pts((21.0, 47.0, 0.0), X, Z, 23.4, 12.4))),
            "SERVO_POCKET", 29.0, NY, cut=True)
    # 4x M2 servo ear mounting pilots (pitch 28.0 mm along X -> X = 7.0 & 35.0, Z = +-3.0)
    extrude(d, ysk(d, 47.0, "SERVO_M2",
                   lambda s: [s.circle((px, 47.0, pz), 0.9) for px in (7.0, 35.0) for pz in (-3.0, 3.0)]),
            "SERVO_M2", 12.0, NY, cut=True)

    # Bowden proximal anchor post at X = 44..52, Y = 24..44, Z = -8..+8
    extrude(d, ysk(d, 24.0, "BOWDEN_POST",
                   lambda s: s.rpoly(rect_pts((48.0, 24.0, 0.0), X, Z, 8.0, 16.0), [2.0] * 4)),
            "BOWDEN_POST", 20.0, Y)
    # Ø1.84 mm PTFE pocket from +X side (6 mm deep) + Ø1.30 mm cable through-hole at Y = 38, Z = 0
    extrude(d, xsk(d, 52.5, "PTFE_POCKET",
                   lambda s: s.circle((52.5, 38.0, 0.0), R_PTFE)),
            "PTFE_POCKET", 6.0, NX, cut=True)
    extrude(d, xsk(d, 43.5, "CABLE_THRU",
                   lambda s: s.circle((43.5, 38.0, 0.0), R_CABLE)),
            "CABLE_THRU", 10.0, X, cut=True)

    # Dual mock-wrist mounting sockets at X = 84, Z = 0 (0 deg straight) AND X = 76, Z = +18 (60 deg test angle!)
    # Each accepts the 12x12 mm square spigot of rig_knuckle_mount (+0.2 mm slip fit -> 12.4x12.4 mm, 16 mm deep)
    extrude(d, ysk(d, 24.5, "SOCK_0DEG",
                   lambda s: s.poly(rect_pts((86.0, 24.5, -10.0), X, Z, 12.4, 12.4))),
            "SOCK_0DEG", 16.5, NY, cut=True)
    # 60 deg rotated socket at (82, +14): build rotated rectangle in XZ
    ca, sa = math.cos(math.radians(60.0)), math.sin(math.radians(60.0))
    u60 = (ca, 0.0, sa)
    v60 = (-sa, 0.0, ca)
    extrude(d, ysk(d, 24.5, "SOCK_60DEG",
                   lambda s: s.poly(rect_pts((80.0, 24.5, 13.0), u60, v60, 12.4, 12.4))),
            "SOCK_60DEG", 16.5, NY, cut=True)

    return finish_part(d, name, "Phase 1 bench base: HLS3606M mount + PTFE Bowden anchor + 0/60 deg wrist sockets")


def build_servo_spool():
    """Ø12 mm grooved cable spool for HLS3606M 25T spline (r = 6 mm -> ~98 N pull)."""
    name = "rig_servo_spool"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    rev_y(d, "SPOOL", [
        (2.50, 0.0),
        (8.0,  0.0),
        (8.0,  1.6),
        (6.0,  2.2),
        (6.0,  6.2),
        (8.0,  6.8),
        (8.0,  8.4),
        (2.50, 8.4),
    ], cx=0.0, cz=0.0, radii=[0, 0.3, 0.3, 0.4, 0.4, 0.3, 0.3, 0])
    # Center counterbore for M2.3x5 spline screw head (Ø5.2 mm) + knot lock hole at r = 6.8
    rev_y(d, "SCREW_CB", [
        (0.0, 3.6), (2.6, 3.6), (2.6, 9.0), (0.0, 9.0),
    ], cx=0.0, cz=0.0, cut=True)
    extrude(d, ysk(d, -0.5, "KNOT_HOLE",
                   lambda s: s.circle((6.8, -0.5, 0.0), 0.75)),
            "KNOT_HOLE", 10.0, Y, cut=True)
    return finish_part(d, name, "Phase 1 Ø12 mm grooved cable spool for HLS3606M")


def build_knuckle_mount():
    """Palm-side MCP knuckle mount with 12x12 mm quick-swap spigot, 2x MR52ZZ pockets, and distal Bowden anchor."""
    name = "rig_knuckle_mount"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Quick-swap square spigot at Y = -15..0 (12.0 x 12.0 mm, fits 12.4 mm base sockets)
    extrude(d, ysk(d, -15.0, "SPIGOT",
                   lambda s: s.rpoly(rect_pts((-8.0, -15.0, 0.0), X, Z, 12.0, 12.0), [1.0] * 4)),
            "SPIGOT", 15.5, Y)

    # Palm knuckle clevis body: X = -18..+8, Y = 0..24, Z = -9.5..+9.5 (19.0 mm thick palm width!)
    extrude(d, zsk(d, -9.5, "KNUCKLE_BODY",
                   lambda s: s.rpoly(rect_pts((-5.0, 12.0, -9.5), X, Y, 26.0, 24.0), [3.5] * 4)),
            "KNUCKLE_BODY", 19.0, Z)

    # Central clevis slot clearing 14.5 mm proximal finger + 0.5 mm/side -> Z = -7.75..+7.75, X = -6..+10, Y = 5..26
    extrude(d, zsk(d, -7.75, "CLEVIS_SLOT",
                   lambda s: s.poly(rect_pts((2.5, 16.0, -7.75), X, Y, 18.0, 22.0))),
            "CLEVIS_SLOT", 15.5, Z, cut=True)

    # MCP Ø2.0 mm pin bore at (0, 16) through both cheeks
    extrude(d, zsk(d, -10.5, "MCP_PIN_BORE",
                   lambda s: s.circle((0.0, 16.0, -10.5), R_PIN_PRESS)),
            "MCP_PIN_BORE", 21.0, Z, cut=True)

    # Distal PTFE Bowden anchor pocket entering from -X rear at Y = 10.0, Z = 0.0 (aimed at MCP drive lever!)
    extrude(d, xsk(d, -18.5, "PTFE_DISTAL",
                   lambda s: s.circle((-18.5, 10.0, 0.0), R_PTFE)),
            "PTFE_DISTAL", 8.0, X, cut=True)
    extrude(d, xsk(d, -11.0, "CABLE_EXIT",
                   lambda s: s.circle((-11.0, 10.0, 0.0), R_CABLE)),
            "CABLE_EXIT", 8.0, X, cut=True)

    return finish_part(d, name, "Phase 1 19 mm palm knuckle mount with quick-swap spigot & Bowden anchor")


def build_mcp_drive_lever():
    """Floating MCP Bowden drive lever: pivots on MCP MR52ZZ, cable anchor r=8, Bar-1 pin A=(-2.50,-6.00)."""
    name = "rig_mcp_drive_lever"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Lane A (Z = -2.5..0.0, 2.5 mm thick -> runs beside Bar 1 in Lane B Z=+0.3..+2.5 with 0.3 mm gap!)
    # Connects MCP (0,0) -> Pin A (-2.50, -6.00) -> Cable horn (-7.2, -3.5)
    extrude(d, zsk(d, -2.5, "LEVER_A",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, A_XY[0], A_XY[1], 3.4, z=-2.5))),
            "LEVER_A", 2.5, Z)
    extrude(d, zsk(d, -2.5, "LEVER_CABLE",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, -7.2, -3.5, 2.8, z=-2.5))),
            "LEVER_CABLE", 2.5, Z)

    # Central Ø2.1 slip pin bore (rides on MCP stainless pin)
    extrude(d, zsk(d, -3.0, "MCP_THRU",
                   lambda s: s.circle((0.0, 0.0, -3.0), R_PIN_SLIP)),
            "MCP_THRU", 4.0, Z, cut=True)

    # Pin A bore at (-2.50, -6.00) & Cable lock hole at (-7.2, -3.5)
    extrude(d, zsk(d, -3.0, "PIN_A_BORE",
                   lambda s: s.circle((A_XY[0], A_XY[1], -3.0), R_PIN_SLIP)),
            "PIN_A_BORE", 4.0, Z, cut=True)
    extrude(d, zsk(d, -3.0, "CABLE_LOCK",
                   lambda s: s.circle((-7.2, -3.5, -3.0), R_CABLE)),
            "CABLE_LOCK", 4.0, Z, cut=True)

    return finish_part(d, name, "Phase 1 floating MCP Bowden drive lever (Pin A = -2.50, -6.00)")


def build_proximal_phalanx():
    """38.0 mm sculpted proximal phalanx (14.5 mm wide x 14.0 mm tall) with concealed Bar-1 channel & Pin C."""
    name = "rig_proximal_phalanx"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Outer capsule: MCP (0,0) -> PIP (38.0, 0), radius 7.0 mm (14.0 mm tall), width 14.5 mm (Z = -7.25..+7.25)
    extrude(d, zsk(d, -7.25, "PROX_OUTER",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, L1, 0.0, 7.0, z=-7.25))),
            "PROX_OUTER", 14.5, Z)

    # Concealed 2-lane internal linkage slot (5.6 mm wide: Z = -2.8..+2.8 -> Lane A lever/horn + Lane B Bar 1!)
    extrude(d, zsk(d, -2.8, "PROX_SLOT",
                   lambda s: s.poly(rect_pts((19.0, -1.5, -2.8), X, Y, 54.0, 12.5))),
            "PROX_SLOT", 5.6, Z, cut=True)

    # Dual MR52ZZ pockets at MCP (0,0) and PIP (38,0) on both cheeks (2.6 mm deep from outer faces Z = +-7.25)
    for jname, jx in (("MCP", 0.0), ("PIP", L1)):
        extrude(d, zsk(d, -8.0, f"{jname}_PIN",
                       lambda s, x=jx: s.circle((x, 0.0, -8.0), R_PIN_SLIP)),
                f"{jname}_PIN", 16.0, Z, cut=True)
        extrude(d, zsk(d, -7.5, f"{jname}_BRG_L",
                       lambda s, x=jx: s.circle((x, 0.0, -7.5), R_MR52)),
                f"{jname}_BRG_L", 2.85, Z, cut=True)
        extrude(d, zsk(d, 7.5, f"{jname}_BRG_R",
                       lambda s, x=jx: s.circle((x, 0.0, 7.5), R_MR52)),
                f"{jname}_BRG_R", 2.85, NZ, cut=True)

    # Loop-2 ground anchor Pin C at (L1 + C_XY[0], C_XY[1]) = (37.50, -5.20)
    extrude(d, zsk(d, -8.0, "PIN_C_BORE",
                   lambda s: s.circle((L1 + C_XY[0], C_XY[1], -8.0), R_PIN_PRESS)),
            "PIN_C_BORE", 16.0, Z, cut=True)

    return finish_part(d, name, "Phase 1 38 mm proximal phalanx with concealed 4-bar slot & Pin C")


def build_middle_phalanx():
    """22.0 mm sculpted middle phalanx (13.5 mm wide x 13.0 mm tall) with integral Horn B (r=6.2 @ 150 deg)."""
    name = "rig_middle_phalanx"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Outer body: PIP (0,0) -> DIP (22.0, 0), radius 6.4 mm (12.8 mm tall), width 13.5 mm (Z = -6.75..+6.75)
    extrude(d, zsk(d, -6.75, "MID_OUTER",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, L2, 0.0, 6.4, z=-6.75))),
            "MID_OUTER", 13.5, Z)

    # Trim PIP end into Lane-A clevis tongue (Z = -2.5..0.0, 2.5 mm wide -> clears Bar 1 in Lane B Z=+0.3..+2.5!)
    extrude(d, zsk(d, -7.2, "PIP_TONGUE_L",
                   lambda s: s.poly(rect_pts((-1.5, 0.0, -7.2), X, Y, 15.0, 15.0))),
            "PIP_TONGUE_L", 4.7, Z, cut=True)
    extrude(d, zsk(d, 0.0, "PIP_TONGUE_R",
                   lambda s: s.poly(rect_pts((-1.5, 0.0, 0.0), X, Y, 15.0, 15.0))),
            "PIP_TONGUE_R", 7.2, Z, cut=True)

    # Integral Horn B boss in Lane A (Z = -2.5..0.0) reaching B = (r=6.2 @ 150 deg)
    bx = B_R * math.cos(math.radians(B_PHI_DEG))
    by = B_R * math.sin(math.radians(B_PHI_DEG))
    extrude(d, zsk(d, -2.5, "HORN_B",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, bx, by, 2.5, z=-2.5))),
            "HORN_B", 2.5, Z)

    # Concealed 2-lane internal Bar-2 slot from X = 5..30 (5.2 mm wide: Z = -2.6..+2.6)
    extrude(d, zsk(d, -2.6, "MID_SLOT",
                   lambda s: s.poly(rect_pts((18.0, -1.0, -2.6), X, Y, 26.0, 12.0))),
            "MID_SLOT", 5.2, Z, cut=True)

    # Bores: PIP (0,0), Horn B (bx, by), DIP (22.0, 0)
    extrude(d, zsk(d, -8.0, "MID_PINS",
                   lambda s: [
                       s.circle((0.0, 0.0, -8.0), R_PIN_SLIP),
                       s.circle((bx, by, -8.0), R_PIN_SLIP),
                       s.circle((L2, 0.0, -8.0), R_PIN_SLIP),
                   ]),
            "MID_PINS", 16.0, Z, cut=True)
    # MR52ZZ pockets at DIP on both outer cheeks
    extrude(d, zsk(d, -7.0, "DIP_BRG_L",
                   lambda s: s.circle((L2, 0.0, -7.0), R_MR52)),
            "DIP_BRG_L", 2.85, Z, cut=True)
    extrude(d, zsk(d, 7.0, "DIP_BRG_R",
                   lambda s: s.circle((L2, 0.0, 7.0), R_MR52)),
            "DIP_BRG_R", 2.85, NZ, cut=True)

    return finish_part(d, name, "Phase 1 22 mm middle phalanx with integral Horn B (r=6.2 @ 150 deg)")


def build_distal_phalanx():
    """18.0 mm ergonomic fingertip phalanx (12.5 mm wide) with integral Horn D (r=6.3 @ 145 deg) & pad recess."""
    name = "rig_distal_phalanx"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Fingertip body: DIP (0,0) -> Tip (18.0, 0), radius 5.8 mm (11.6 mm tall), width 12.5 mm (Z = -6.25..+6.25)
    extrude(d, zsk(d, -6.25, "DIST_OUTER",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, L3, 0.0, 5.8, z=-6.25))),
            "DIST_OUTER", 12.5, Z)

    # Trim DIP end into Lane-A clevis tongue (Z = -2.3..0.0, 2.3 mm wide -> clears Bar 2 in Lane B Z=+0.3..+2.3!)
    extrude(d, zsk(d, -6.8, "DIP_TONGUE_L",
                   lambda s: s.poly(rect_pts((-1.5, 0.0, -6.8), X, Y, 14.0, 14.0))),
            "DIP_TONGUE_L", 4.5, Z, cut=True)
    extrude(d, zsk(d, 0.0, "DIP_TONGUE_R",
                   lambda s: s.poly(rect_pts((-1.5, 0.0, 0.0), X, Y, 14.0, 14.0))),
            "DIP_TONGUE_R", 6.8, Z, cut=True)

    # Integral Horn D boss in Lane A (Z = -2.3..0.0) reaching D = (r=6.3 @ 145 deg)
    dx = D_R * math.cos(math.radians(D_PHI_DEG))
    dy = D_R * math.sin(math.radians(D_PHI_DEG))
    extrude(d, zsk(d, -2.3, "HORN_D",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, dx, dy, 2.4, z=-2.3))),
            "HORN_D", 2.3, Z)

    # Palmar soft-grip pad recess on -Y face (X = 7..20, Y = -6.5..-4.4, Z = -4.5..+4.5)
    extrude(d, ysk(d, -6.5, "PAD_RECESS",
                   lambda s: s.rpoly(rect_pts((13.5, -6.5, 0.0), X, Z, 13.0, 9.0), [2.5] * 4)),
            "PAD_RECESS", 2.1, Y, cut=True)

    # Bores: DIP (0,0) & Horn D (dx, dy)
    extrude(d, zsk(d, -7.0, "DIST_PINS",
                   lambda s: [
                       s.circle((0.0, 0.0, -7.0), R_PIN_SLIP),
                       s.circle((dx, dy, -7.0), R_PIN_SLIP),
                   ]),
            "DIST_PINS", 14.0, Z, cut=True)

    return finish_part(d, name, "Phase 1 18 mm distal phalanx with Horn D & soft-pad pocket")


def _build_bar(name: str, length: float, width: float, thick: float):
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    extrude(d, zsk(d, -thick / 2.0, "BAR",
                   lambda s: s.poly(_capsule_pts_xy(0.0, 0.0, length, 0.0, width / 2.0, z=-thick / 2.0))),
            "BAR", thick, Z)
    extrude(d, zsk(d, -thick, "PINS",
                   lambda s: [
                       s.circle((0.0, 0.0, -thick), R_PIN_SLIP),
                       s.circle((length, 0.0, -thick), R_PIN_SLIP),
                   ]),
            "PINS", thick * 2.0, Z, cut=True)
    return finish_part(d, name, f"Phase 1 4-bar coupler link L={length:.2f} mm C-to-C")


def build_bar1():
    return _build_bar("rig_bar1_36p29", L_BAR1, width=4.4, thick=2.2)


def build_bar2():
    return _build_bar("rig_bar2_19p45", L_BAR2, width=4.0, thick=2.0)


JOBS = {
    "base": build_base_block,
    "spool": build_servo_spool,
    "knuckle": build_knuckle_mount,
    "lever": build_mcp_drive_lever,
    "proximal": build_proximal_phalanx,
    "middle": build_middle_phalanx,
    "distal": build_distal_phalanx,
    "bar1": build_bar1,
    "bar2": build_bar2,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    summary = {}
    try:
        for k in sel:
            log(f"\n#### finger_rig: {k}")
            v = JOBS[k]()
            summary[k] = round(v * D.PET_GF15, 2)
        (RIG_WIP / "rig_mass_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
        log(f"\nALL PHASE 1 RIG PARTS COMPLETE (PET-GF15 g): {json.dumps(summary)}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

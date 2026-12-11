"""Build North Star Sculpted Layout 2A 19 mm Motor-Free 5-Finger Hand in SolidWorks (Left Hand, Torso Frame, mm).

v2 zero-interference mechanical architecture:
  - 19.0 mm max palm thickness (Z in [-9.5, +9.5]), 76.0 mm max palm width (matches hand_requirements.md).
  - Monolithic structural wrist root on palm_chassis (Y = -58.5..-69.0, full Z thickness) carrying ALL 4x M3
    wrist inserts (X0 +- 21, Z = +-4.5) and the centered Ø9.5 mm Bowden tunnel (Z = 0.0) without crossing the cover split.
  - Removable North Star palmar cover (Y = -123.5..-69.1, Z >= +2.55) with 3 sculpted palmar grip pad zones,
    zero overlap with MCP cheeks or thumb CMC mount.
  - Continuous Bowden bay (X0 - 30..+30, Y = -68.5..-124.0) feeding every finger's PTFE sheath anchor and thumb port.
  - Size-specific phalanges for Index (78), Middle (86), Ring (80), and Pinky (64) with invariant Ø2.06 mm pin bores
    (zero whole-mesh scaling), complementary clevis-fork + inner-tang joints at MCP, PIP, DIP, and Thumb IP,
    flush MR52ZZ pockets, and exact solver-matched 4-bar pin A/B/C/D coordinates.
  - Real 2-part opposable thumb CMC: fixed world-Y turret (hand_thumb_cmc_mount_left) + moving carrier
    (hand_thumb_cmc_carrier_left) matching solve_hand_5finger.py with 0 deg axis discrepancy.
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
import solve_hand_5finger as H5  # noqa: E402
import sw_helpers as H  # noqa: E402
from sw_helpers import (  # noqa: E402
    NX, NY, NZ, X, Y, Z, close_sw, cut_half_space, extrude, finish_part,
    loft_boss, log, new_part, rect_pts, rev_y, superellipse_y, xsk, ysk, zsk,
)

REPO = SCRIPTS_DIR.parent.parent
HAND_WIP = REPO / "cad" / "_wip" / "hand_5finger"
H.PARTS_DIR = HAND_WIP / "parts"
H.STL_DIR = HAND_WIP / "stl"
H.STEP_DIR = HAND_WIP / "step"
for _d in (H.PARTS_DIR, H.STL_DIR, H.STEP_DIR):
    _d.mkdir(parents=True, exist_ok=True)
PARTS_DIR = H.PARTS_DIR

X0 = D.X_ROLL           # 206.0
Y_ROOT = H5.Y_PALM_ROOT # -58.5
Z0 = D.Z_ARM            # 0.0

R_MR52 = 2.53           # Ø5.06 mm seat for MR52ZZ (2x5x2.5 mm) bearing
R_PIN2_CLR = 1.30       # Ø2.60 mm clearance bore so Ø2 undersized dowel pin never rubs plastic
R_PIN2_FIT = 1.03       # Ø2.06 mm bore for Ø2 mm undersized stainless dowel pin (McMaster 97049A104)
R_PTFE = 0.92           # Ø1.84 mm anchor pocket for Ø1.6 mm PTFE micro-Bowden sheath

# 6-station compound-curved North Star palm superellipsoid profile (strictly <= 19.0 mm thick, 76.0 mm wide)
PALM_LOFT = [
    (Y_ROOT,  27.5, 27.5, 9.5, 9.5, 2.5),   # 55.0 x 19.0 mm wrist root mating palm yoke cleanly
    (-72.0,   31.5, 30.0, 9.5, 9.5, 2.3),   # Smooth hourglass flare out of wrist
    (-94.0,   37.5, 34.8, 9.5, 9.5, 2.2),   # Sculpted thenar & hypothenar fullness (19.0 mm max Z)
    (-116.0,  37.4, 37.4, 9.4, 9.4, 2.3),   # 75.2 x 18.8 mm mid-metacarpal palm width (<= 76.0 mm spec)
    (-127.0,  36.2, 36.2, 8.6, 8.6, 2.3),   # Distal knuckle arch taper
    (-132.5,  32.8, 32.8, 7.2, 7.2, 2.1),   # Smooth distal knuckle crest behind MCP clevis roots
]

COVER_Y_MAX = -69.2     # Proximal cover edge (0.2 mm clear of monolithic wrist root collar ending at -69.0)
COVER_Y_MIN = -123.0    # Distal cover edge (clear of all MCP clevis cheeks starting at <= -124.0)
COVER_M25_PTS = [
    (X0 - 22.0, -75.0), (X0 + 21.0, -75.0),
    (X0 - 28.0, -101.0), (X0 + 21.0, -101.0),
    (X0 - 28.0, -118.5), (X0 + 28.0, -118.5),
]


def loft_organic_y(d, profile, name, cx=0.0, cz=0.0, n=40):
    """Loft (y, rx+, rx-, rz+, rz-, exp_n) superellipsoid stations without the 4 mm min-radius clamp."""
    sks = []
    for idx, (y, rxp, rxm, rzp, rzm, exp_n) in enumerate(profile):
        pts = superellipse_y(y, rxp, rxm, rzp, rzm, exp_n=exp_n, cx=cx, cz=cz, n=n)
        sks.append(ysk(d, y, f"{name}_S{idx}", lambda s, p=pts: s.spline(p, closed=True)))
    return loft_boss(d, sks, name)


def build_palm_chassis():
    """Compound-domed North Star palm chassis with monolithic wrist root, continuous Bowden bay, and 4x MCP clevises."""
    name = "hand_palm_chassis_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Compound-curved North Star palm superellipsoid loft
    loft_organic_y(d, PALM_LOFT, "PALM_SHELL", cx=X0, cz=Z0, n=48)

    # 2. Cut palmar cover recess (Z >= +2.5, Y <= -69.0) — leaves monolithic full-thickness wrist root Y in [-69.0, -58.5]!
    extrude(d, zsk(d, 2.5, "COVER_RECESS",
                   lambda s: s.poly([
                       (X0 - 45.0, -69.0, 2.5),
                       (X0 + 45.0, -69.0, 2.5),
                       (X0 + 45.0, -145.0, 2.5),
                       (X0 - 45.0, -145.0, 2.5),
                   ])),
            "COVER_RECESS", 12.0, Z, cut=True)

    # 3. Radial flat mounting step for thumb CMC turret (X >= X0 + 30.5, Y in [-97.5, -74.5])
    extrude(d, xsk(d, X0 + 30.5, "CMC_STEP",
                   lambda s: s.poly([
                       (X0 + 30.5, -74.5, -12.0),
                       (X0 + 30.5, -97.5, -12.0),
                       (X0 + 30.5, -97.5,  12.0),
                       (X0 + 30.5, -74.5,  12.0),
                   ])),
            "CMC_STEP", 15.0, X, cut=True)

    # 4. Continuous internal motor-free Bowden routing bay (Z = -2.5..+2.5, X = X0 - 30..+30, Y = -68.5..-124.0)
    extrude(d, zsk(d, 3.0, "BOWDEN_BAY",
                   lambda s: s.rpoly([
                       (X0 - 19.0, -68.0, 3.0),
                       (X0 + 19.0, -68.0, 3.0),
                       (X0 + 29.5, -124.0, 3.0),
                       (X0 - 29.5, -124.0, 3.0),
                   ], [4.5] * 4)),
            "BOWDEN_BAY", 5.5, NZ, cut=True)

    # 5. Monolithic wrist root interface at Y = -58.5: centered Ø9.5 mm Bowden entry + ALL 4x M3 Ruthex inserts!
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_BOWDEN_IN",
                   lambda s: s.circle((X0, Y_ROOT + 0.5, 0.0), 4.75)),
            "WRIST_BOWDEN_IN", 14.0, NY, cut=True)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_M3_INS",
                   lambda s: [s.circle((X0 + dx, Y_ROOT + 0.5, dz), 2.1)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "WRIST_M3_INS", 7.0, NY, cut=True)

    # 6. 4x Finger MCP knuckle clevis cheeks + flush MR52ZZ seats + solver-matched Loop-1 pin A bores + continuous PTFE ports
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        p4 = H5.finger_4bar_params(fname)
        fx, fy, s = f["x"], f["y_mcp"], f["scale"]
        gap_half = 3.8 * s          # Fits proximal tang width 7.0*s with 0.3*s clearance/side
        cheek_t = 3.0               # Invariant 3.0 mm cheek thickness -> flush 2.55 mm MR52ZZ seat + 0.45 mm step
        y_prox_end = min(-124.0, fy + 9.5)
        y_dist_end = fy - 5.2
        y_mid = 0.5 * (y_prox_end + y_dist_end)
        y_len = y_prox_end - y_dist_end
        z_top = max(8.2, p4["cad_a_dz"] + 2.4)   # >= 1.37 mm solid wall palmar of Pin A
        z_bot = -6.8
        z_mid = 0.5 * (z_top + z_bot)
        z_len = z_top - z_bot

        for side, x_start in (("L", fx - gap_half - cheek_t), ("R", fx + gap_half)):
            extrude(d, xsk(d, x_start, f"MCP_{fname}_{side}",
                           lambda s_, x=x_start, ym=y_mid, zm=z_mid, yl=y_len, zl=z_len:
                           s_.rpoly(rect_pts((x, ym, zm), Y, Z, yl, zl), [3.8] * 4)),
                    f"MCP_{fname}_{side}", cheek_t, X)

        # Clear MCP clevis gap back to fy + 7.6*s when palm loft extends into the 90 deg knuckle swing envelope
        if fy + 7.8 * s > -132.5:
            extrude(d, xsk(d, fx - gap_half, f"MCP_GAP_{fname}",
                           lambda s_, x=fx - gap_half, y=fy:
                           s_.rpoly(rect_pts((x, y + 1.0 * s, 0.0), Y, Z, 13.6 * s, 18.0 * s), [2.5] * 4)),
                    f"MCP_GAP_{fname}", 2.0 * gap_half, X, cut=True)

        # Ø2.60 mm pin clearance bore through both cheeks
        extrude(d, xsk(d, fx - gap_half - cheek_t - 0.5, f"MCP_CLR_{fname}",
                       lambda s_, x=fx - gap_half - cheek_t - 0.5, y=fy: s_.circle((x, y, Z0), R_PIN2_CLR)),
                f"MCP_CLR_{fname}", 2 * (gap_half + cheek_t) + 1.0, X, cut=True)
        # Flush 2.55 mm deep MR52ZZ seats starting exactly at outer cheek faces
        extrude(d, xsk(d, fx - gap_half - cheek_t, f"MCP_BRG_L_{fname}",
                       lambda s_, x=fx - gap_half - cheek_t, y=fy: s_.circle((x, y, Z0), R_MR52)),
                f"MCP_BRG_L_{fname}", 2.55, X, cut=True)
        extrude(d, xsk(d, fx + gap_half + cheek_t, f"MCP_BRG_R_{fname}",
                       lambda s_, x=fx + gap_half + cheek_t, y=fy: s_.circle((x, y, Z0), R_MR52)),
                f"MCP_BRG_R_{fname}", 2.55, NX, cut=True)
        # Solver-matched Loop-1 ground pin A bore (exact CAD Y = y_mcp + cad_a_dy, Z = Z0 + cad_a_dz)
        y_a = fy + p4["cad_a_dy"]
        z_a = Z0 + p4["cad_a_dz"]
        extrude(d, xsk(d, fx - gap_half - cheek_t - 0.5, f"PINA_{fname}",
                       lambda s_, x=fx - gap_half - cheek_t - 0.5, ya=y_a, za=z_a: s_.circle((x, ya, za), R_PIN2_FIT)),
                f"PINA_{fname}", 2 * (gap_half + cheek_t) + 1.0, X, cut=True)
        # Continuous PTFE sheath channel from BOWDEN_BAY (Y=-122) straight to MCP knuckle root (y_mcp + 5.0)
        extrude(d, ysk(d, -121.0, f"PTFE_{fname}",
                       lambda s_, x=fx: s_.circle((x, -121.0, 0.0), R_PTFE)),
                f"PTFE_{fname}", (-121.0) - (fy + 4.5), NY, cut=True)

    # 7. Radial (+X) Thumb CMC 2x M2.5 mounting inserts on flat step (X0 + 30.5) + twin thumb Bowden exit channel
    extrude(d, xsk(d, X0 + 31.0, "THUMB_CMC_M25",
                   lambda s: [s.circle((X0 + 31.0, -80.0, 0.0), 1.8), s.circle((X0 + 31.0, -89.0, 0.0), 1.8)]),
            "THUMB_CMC_M25", 7.0, NX, cut=True)
    extrude(d, xsk(d, X0 + 31.0, "THUMB_BOWDEN_OUT",
                   lambda s: s.circle((X0 + 31.0, -86.0, 0.0), 1.8)),
            "THUMB_BOWDEN_OUT", 12.0, NX, cut=True)

    # 8. 6x M2.5 perimeter cover mounting inserts
    extrude(d, zsk(d, 3.0, "COVER_M25_INS",
                   lambda s: [s.circle((cx, cy, 3.0), 1.8) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_INS", 6.5, NZ, cut=True)

    return finish_part(d, name, "North Star 19 mm motor-free palm chassis (monolithic wrist root, 4x MCP clevises)")


def build_palm_cover():
    """Compound-domed removable palmar cover (Y in [-123.0, -69.2], Z >= +2.55) with 3 sculpted North Star grip pads."""
    name = "hand_palm_cover_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Identical compound-curved North Star palm loft, cleanly trimmed to non-overlapping cover bay
    loft_organic_y(d, PALM_LOFT, "COVER_LOFT", cx=X0, cz=Z0, n=48)
    cut_half_space(d, "Z", 2.55, +1, "SPLIT_DORSAL")
    cut_half_space(d, "Y", COVER_Y_MAX, -1, "TRIM_PROX")
    cut_half_space(d, "Y", COVER_Y_MIN, +1, "TRIM_DIST")

    # 2. Match radial thumb CMC flat step (X <= X0 + 30.2 -> 0.3 mm clearance to CMC mount!)
    extrude(d, xsk(d, X0 + 30.2, "CMC_COVER_STEP",
                   lambda s: s.poly([
                       (X0 + 30.2, -74.0, 0.0),
                       (X0 + 30.2, -98.0, 0.0),
                       (X0 + 30.2, -98.0, 14.0),
                       (X0 + 30.2, -74.0, 14.0),
                   ])),
            "CMC_COVER_STEP", 15.0, X, cut=True)

    # 3. Recessed anatomical palm creases dividing the 3 signature North Star palmar grip pads
    extrude(d, zsk(d, 10.5, "PALM_CREASE_MID",
                   lambda s: s.rpoly([
                       (X0 - 7.0, -76.0, 10.5),
                       (X0 + 6.0, -76.0, 10.5),
                       (X0 + 8.5, -106.0, 10.5),
                       (X0 - 9.5, -106.0, 10.5),
                   ], [4.0] * 4)),
            "PALM_CREASE_MID", 2.2, NZ, cut=True)
    extrude(d, zsk(d, 10.5, "PALM_CREASE_DIST",
                   lambda s: s.rpoly(rect_pts((X0, -109.5, 10.5), X, Y, 62.0, 3.0), [1.2] * 4)),
            "PALM_CREASE_DIST", 2.2, NZ, cut=True)

    # 4. 6x M2.5 counterbored cover mounting screws
    extrude(d, zsk(d, 2.0, "COVER_M25_CLR",
                   lambda s: [s.circle((cx, cy, 2.0), 1.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CLR", 10.0, Z, cut=True)
    extrude(d, zsk(d, 10.5, "COVER_M25_CB",
                   lambda s: [s.circle((cx, cy, 10.5), 2.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CB", 3.8, NZ, cut=True)

    return finish_part(d, name, "North Star compound-domed palmar cover (3 grip pads, 6x M2.5, zero wrist load)")


def build_thumb_cmc_mount():
    """Fixed radial thumb CMC turret mounting flush to palm_chassis step (X = X0 + 30.5) with world-Y MR52ZZ axis."""
    name = "hand_thumb_cmc_mount_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]  # (242.5, -86.0, 4.0)

    # Flat radial mounting flange sitting at X = X0 + 30.6..33.8, Y in [-92.0, -76.0] (clears moving carrier below -93.3!)
    extrude(d, xsk(d, X0 + 30.6, "CMC_FLANGE",
                   lambda s: s.rpoly(rect_pts((X0 + 30.6, cy + 2.0, 0.5), Y, Z, 16.0, 11.0), [3.0] * 4)),
            "CMC_FLANGE", 3.2, X)
    # Gusset web linking flange to turret barrel at (cx, cy, cz) (stops at cy - 5.2 so moving carrier clears 0..95 deg!)
    extrude(d, ysk(d, cy - 5.2, "CMC_WEB",
                   lambda s: s.rpoly([
                       (X0 + 31.0, cy - 5.2, -3.5),
                       (cx,        cy - 5.2,  0.5),
                       (cx,        cy - 5.2,  7.5),
                       (X0 + 31.0, cy - 5.2,  5.5),
                   ], [1.5] * 4)),
            "CMC_WEB", 10.4, Y)
    # World-Y cylindrical turret barrel (radius 5.2 mm, Y = cy - 6.2..cy + 6.2)
    rev_y(d, "CMC_TURRET", [
        (R_PIN2_CLR, cy - 6.2),
        (5.2,        cy - 6.2),
        (5.2,        cy + 6.2),
        (R_PIN2_CLR, cy + 6.2),
    ], cx=cx, cz=cz, radii=[0.2, 1.0, 1.0, 0.2])
    # Flush top & bottom MR52ZZ pockets (2.55 mm deep)
    rev_y(d, "CMC_BRG_TOP", [(0.0, cy + 3.65), (R_MR52, cy + 3.65), (R_MR52, cy + 6.5), (0.0, cy + 6.5)], cx=cx, cz=cz, cut=True)
    rev_y(d, "CMC_BRG_BOT", [(0.0, cy - 6.5), (R_MR52, cy - 6.5), (R_MR52, cy - 3.65), (0.0, cy - 3.65)], cx=cx, cz=cz, cut=True)
    # 2x M2.5 radial mounting bores through flange at Y = -80, -89, Z = 0
    extrude(d, xsk(d, X0 + 30.0, "CMC_M25",
                   lambda s: [s.circle((X0 + 30.0, -80.0, 0.0), 1.4), s.circle((X0 + 30.0, -89.0, 0.0), 1.4)]),
            "CMC_M25", 5.0, X, cut=True)

    return finish_part(d, name, "Fixed radial thumb CMC world-Y MR52ZZ turret (zero chassis/cover clash)")


def build_thumb_cmc_carrier():
    """Moving thumb CMC carrier in local turret frame (origin = cmc_xyz, rotated by rot_y(-opp_deg)).

    Sits cleanly below turret barrel (Y = -9.5..-6.6, 0.4 mm axial clearance) and carries the thumb flexion hub
    at carrier_off = (6.5, -10.5, 0.0).
    """
    name = "hand_thumb_cmc_carrier_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    ox, oy, oz = H5.THUMB["carrier_off"]  # (6.5, -10.5, 0.0)

    # Turret shaft collar sitting cleanly below turret bottom (Y = -6.2) -> Y in [-8.4, -6.6], R=2.6 mm clears thumb_prox @ 55 deg!
    rev_y(d, "CARRIER_HUB", [
        (R_PIN2_FIT, -8.4),
        (2.6,        -8.4),
        (2.6,        -6.6),
        (R_PIN2_FIT, -6.6),
    ], cx=0.0, cz=0.0, radii=[0.2, 0.4, 0.4, 0.2])
    # Offset structural arm connecting turret collar (0, -7.7, 0) to compact flexion hub (ox, oy, oz)
    extrude(d, zsk(d, -1.4, "CARRIER_ARM",
                   lambda s: s.rpoly([
                       (-1.8, -6.9, -1.4),
                       (ox + 1.4, -9.3, -1.4),
                       (ox + 1.4, oy - 1.2, -1.4),
                       (-1.8, -8.6, -1.4),
                   ], [0.4] * 4)),
            "CARRIER_ARM", 2.8, Z)
    # Ø2.06 mm turret shaft pin bore (Y-axis) and flexion hinge bore (X-axis at carrier_off)
    extrude(d, ysk(d, -10.5, "CARRIER_Y_PIN",
                   lambda s: s.circle((0.0, -10.5, 0.0), R_PIN2_FIT)),
            "CARRIER_Y_PIN", 5.0, Y, cut=True)
    extrude(d, xsk(d, ox - 5.0, "CARRIER_FLEX_PIN",
                   lambda s: s.circle((ox - 5.0, oy, oz), R_PIN2_FIT)),
            "CARRIER_FLEX_PIN", 10.0, X, cut=True)

    return finish_part(d, name, "Moving 2-DOF thumb CMC carrier (world-Y shaft collar to flexion hinge)")


def build_finger_prox(fname: str):
    """Size-specific North Star proximal phalanx with MCP tang, PIP clevis fork, and exact Loop-2 pin C boss."""
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, L1, s = f["part_tag"], f["l1"], f["scale"]
    name = f"hand_finger_prox_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    rzp_pip = max(6.4 * s, abs(p4["cad_c_z"]) + 2.3)  # Guarantees >= 1.27 mm palmar wall around Pin C
    loft_organic_y(d, [
        (  4.5 * s, 5.2 * s, 5.2 * s, 4.8 * s, 4.6 * s, 2.0),
        (  0.0,     7.2 * s, 7.2 * s, 6.8 * s, 6.2 * s, 2.1),
        (-L1 * 0.5, 6.6 * s, 6.6 * s, 6.2 * s, 5.7 * s, 2.0),
        ( -L1,      6.5 * s, 6.5 * s, rzp_pip, 5.6 * s, 2.1),
        (-L1 - 4.4 * s, 4.8 * s, 4.8 * s, 4.6 * s, 4.2 * s, 2.0),
    ], "PROX_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Proximal MCP tang (width = 7.0*s, relieved back to Y = -11.5*s so full-width body clears MCP cheeks @ 90 deg!)
    tang_half = 3.5 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"MCP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -2.0 * s, 0.0), Y, Z, 19.5 * s, 18.0 * s), [1.8] * 4)),
                f"MCP_TANG_{side}", 6.0 * s, xdir, cut=True)

    # 2. Distal PIP clevis fork (width = 6.4*s -> fits middle tang 5.8*s + dorsal Pin B horn with 0.3*s/side!)
    fork_w = 6.4 * s
    extrude(d, xsk(d, -fork_w * 0.5, "PIP_FORK",
                   lambda s_: s_.rpoly(rect_pts((-fork_w * 0.5, -L1 + 1.8 * s, 0.0), Y, Z, 15.5 * s, 18.0 * s), [2.5] * 4)),
            "PIP_FORK", fork_w, X, cut=True)

    # 3. Internal Loop-1 coupler slot (3.6 mm wide, cleared past full +/-6.5*s coupler sweep)
    extrude(d, xsk(d, -1.8, "PROX_BAR_SLOT",
                   lambda s_: s_.rpoly(rect_pts((-1.8, -L1 * 0.5, 0.0), Y, Z, L1 - 4.0 * s, 11.5 * s), [2.0] * 4)),
            "PROX_BAR_SLOT", 3.6, X, cut=True)

    # 4. Invariant Ø2.06 mm pin bores: MCP (0,0), PIP (-L1,0), Loop-2 Pin C (cad_c_y, cad_c_z)
    extrude(d, xsk(d, -9.0 * s, "PROX_PINS",
                   lambda s_: [s_.circle((-9.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-9.0 * s, -L1, 0.0), R_PIN2_FIT),
                               s_.circle((-9.0 * s, p4["cad_c_y"], p4["cad_c_z"]), R_PIN2_FIT)]),
            "PROX_PINS", 18.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star {L1:.1f} mm proximal phalanx (MCP tang, PIP fork, exact Pin C)")


def build_finger_mid(fname: str):
    """Size-specific North Star middle phalanx with PIP tang + dorsal Pin B horn and DIP clevis fork."""
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, L2, s = f["part_tag"], f["l2"], f["scale"]
    name = f"hand_finger_mid_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    loft_organic_y(d, [
        (  3.4 * s, 4.4 * s, 4.4 * s, 4.2 * s, 4.0 * s, 2.0),
        (  0.0,     6.2 * s, 6.2 * s, 5.7 * s, 5.3 * s, 2.1),
        (-L2 * 0.5, 5.8 * s, 5.8 * s, 5.3 * s, 4.9 * s, 2.0),
        ( -L2,      5.7 * s, 5.7 * s, 5.1 * s, 4.7 * s, 2.1),
        (-L2 - 3.6 * s, 4.0 * s, 4.0 * s, 3.6 * s, 3.4 * s, 2.0),
    ], "MID_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Cut outer shoulders at proximal PIP end -> leaves 5.8*s wide PIP tang relieved to -8.0*s so PIP@90 clears Pin C boss!
    tang_half = 2.9 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"PIP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -1.0 * s, 0.0), Y, Z, 14.5 * s, 16.0 * s), [2.5] * 4)),
                f"PIP_TANG_{side}", 5.0 * s, xdir, cut=True)

    # 2. Integral 5.8*s wide proximal dorsal Pin B horn (exact solver cad_b_y > 0, cad_b_z < 0!)
    by, bz = p4["cad_b_y"], p4["cad_b_z"]
    extrude(d, xsk(d, -tang_half, "MID_HORN_B",
                   lambda s_: s_.rpoly([
                       (-tang_half, -1.0,    bz - 2.1),
                       (-tang_half, by + 2.3, bz - 2.1),
                       (-tang_half, by + 2.3, bz + 2.3),
                       (-tang_half, -1.0,     3.5 * s),
                   ], [1.2] * 4)),
            "MID_HORN_B", 2.0 * tang_half, X)

    # 3. Distal DIP clevis fork (width = 5.6*s -> fits distal tang 5.0*s + dorsal Pin D horn!)
    fork_w = 5.6 * s
    extrude(d, xsk(d, -fork_w * 0.5, "DIP_FORK",
                   lambda s_: s_.rpoly(rect_pts((-fork_w * 0.5, -L2 + 1.6 * s, 0.0), Y, Z, 14.0 * s, 15.0 * s), [2.2] * 4)),
            "DIP_FORK", fork_w, X, cut=True)

    # 4. Internal Loop-2 coupler slot (3.4 mm wide)
    extrude(d, xsk(d, -1.7, "MID_BAR_SLOT",
                   lambda s_: s_.rpoly(rect_pts((-1.7, -L2 * 0.5, 0.0), Y, Z, L2 - 3.5 * s, 9.8 * s), [1.8] * 4)),
            "MID_BAR_SLOT", 3.4, X, cut=True)

    # 5. Invariant Ø2.06 mm pin bores: PIP (0,0), DIP (-L2,0), Loop-1 Pin B (cad_b_y, cad_b_z)
    extrude(d, xsk(d, -8.0 * s, "MID_PINS",
                   lambda s_: [s_.circle((-8.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-8.0 * s, -L2, 0.0), R_PIN2_FIT),
                               s_.circle((-8.0 * s, by, bz), R_PIN2_FIT)]),
            "MID_PINS", 16.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star {L2:.1f} mm middle phalanx (PIP tang + Pin B horn, DIP fork)")


def build_finger_dist(fname: str):
    """Size-specific North Star bullet-domed fingertip with DIP tang + exact dorsal Pin D horn."""
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, L3, s = f["part_tag"], f["l3"], f["scale"]
    name = f"hand_finger_dist_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    loft_organic_y(d, [
        (  3.0 * s, 3.8 * s, 3.8 * s, 3.6 * s, 3.4 * s, 2.0),
        (  0.0,     5.5 * s, 5.5 * s, 5.1 * s, 4.6 * s, 2.1),
        (-L3 * 0.52, 5.1 * s, 5.1 * s, 4.7 * s, 4.2 * s, 2.0),
        (-L3 * 0.83, 3.7 * s, 3.7 * s, 3.5 * s, 3.0 * s, 2.0),
        ( -L3,      1.2,     1.2,     1.1,     1.0,     2.0),
    ], "DIST_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Cut outer shoulders at proximal DIP end -> leaves 5.0*s wide DIP tang fitting 5.6*s middle DIP fork!
    tang_half = 2.5 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"DIP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, 0.5 * s, 0.0), Y, Z, 11.0 * s, 14.0 * s), [2.2] * 4)),
                f"DIP_TANG_{side}", 5.0 * s, xdir, cut=True)

    # 2. Integral 5.0*s wide proximal dorsal Pin D horn (exact solver cad_d_y > 0, cad_d_z < 0!)
    dy, dz = p4["cad_d_y"], p4["cad_d_z"]
    extrude(d, xsk(d, -tang_half, "DIST_HORN_D",
                   lambda s_: s_.rpoly([
                       (-tang_half, -1.0,     dz - 2.0),
                       (-tang_half, dy + 2.2, dz - 2.0),
                       (-tang_half, dy + 2.2, dz + 2.2),
                       (-tang_half, -1.0,      3.0 * s),
                   ], [1.0] * 4)),
            "DIST_HORN_D", 2.0 * tang_half, X)

    # 3. Invariant Ø2.06 mm pin bores: DIP (0,0) and Loop-2 Pin D (cad_d_y, cad_d_z)
    extrude(d, xsk(d, -7.0 * s, "DIST_PINS",
                   lambda s_: [s_.circle((-7.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-7.0 * s, dy, dz), R_PIN2_FIT)]),
            "DIST_PINS", 14.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star bullet-domed {L3:.1f} mm fingertip (DIP tang + exact Pin D horn)")


def build_thumb_prox():
    """North Star 34 mm opposable thumb proximal phalanx with CMC clevis fork and IP clevis fork."""
    name = "hand_thumb_prox"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L1 = H5.THUMB["l_prox"]

    loft_organic_y(d, [
        (  3.4, 5.2, 5.2, 4.8, 4.4, 2.0),
        (  0.0, 7.6, 7.6, 6.8, 6.2, 2.1),
        (-17.0, 7.1, 7.1, 6.4, 5.9, 2.0),
        ( -L1,  6.8, 6.8, 6.1, 5.6, 2.1),
        (-L1 - 4.2, 5.0, 5.0, 4.6, 4.2, 2.0),
    ], "TPROX_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Proximal CMC clevis fork (width = 9.6 mm, 3.0 mm cheeks, clears canted carrier hub across 0..80 deg flex!)
    extrude(d, xsk(d, -4.8, "TCMC_FORK",
                   lambda s: s.rpoly(rect_pts((-4.8, -1.0, 0.0), Y, Z, 18.0, 18.0), [2.2] * 4)),
            "TCMC_FORK", 9.6, X, cut=True)
    # 2. Distal IP clevis fork (width = 7.0 mm -> fits 6.4 mm thumb_dist tang with 0.3 mm/side!)
    extrude(d, xsk(d, -3.5, "TIP_FORK",
                   lambda s: s.rpoly(rect_pts((-3.5, -L1 + 1.0, 0.0), Y, Z, 14.0, 16.0), [2.5] * 4)),
            "TIP_FORK", 7.0, X, cut=True)
    # 3. Internal tendon slot (3.8 mm wide)
    extrude(d, xsk(d, -1.9, "TPROX_SLOT",
                   lambda s: s.rpoly(rect_pts((-1.9, -L1 * 0.5, 1.0), Y, Z, L1 - 8.0, 8.6), [2.0] * 4)),
            "TPROX_SLOT", 3.8, X, cut=True)
    extrude(d, xsk(d, -9.0, "TPROX_PINS",
                   lambda s: [s.circle((-9.0, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-9.0, -L1, 0.0), R_PIN2_FIT)]),
            "TPROX_PINS", 18.0, X, cut=True)

    return finish_part(d, name, "North Star 34 mm thumb proximal phalanx (CMC fork + IP fork)")


def build_thumb_dist():
    """North Star bullet-domed 28 mm ergonomic thumb tip with complementary 6.4 mm IP tang."""
    name = "hand_thumb_dist"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L2 = H5.THUMB["l_dist"]

    loft_organic_y(d, [
        (  3.8, 4.8, 4.8, 4.4, 4.0, 2.0),
        (  0.0, 6.9, 6.9, 6.2, 5.5, 2.1),
        (-15.0, 6.5, 6.5, 5.8, 4.9, 2.0),
        (-23.5, 4.8, 4.8, 4.2, 3.6, 2.0),
        ( -L2,  1.5, 1.5, 1.3, 1.2, 2.0),
    ], "TDIST_LOFT", cx=0.0, cz=0.0, n=36)

    # Proximal IP tang (width = 6.4 mm -> fits 7.0 mm thumb_prox IP fork with 0.3 mm/side!)
    for side, x0, xdir in (("L", -3.2, NX), ("R", 3.2, X)):
        extrude(d, xsk(d, x0, f"TIP_TANG_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, 0.5, 0.0), Y, Z, 12.0, 16.0), [2.5] * 4)),
                f"TIP_TANG_{side}", 6.0, xdir, cut=True)

    extrude(d, xsk(d, -8.0, "TDIST_PIN",
                   lambda s: s.circle((-8.0, 0.0, 0.0), R_PIN2_FIT)),
            "TDIST_PIN", 16.0, X, cut=True)

    return finish_part(d, name, "North Star bullet-domed 28 mm thumb distal phalanx (6.4 mm IP tang)")


JOBS = {
    "palm_chassis": build_palm_chassis,
    "palm_cover": build_palm_cover,
    "thumb_cmc": build_thumb_cmc_mount,
    "thumb_carrier": build_thumb_cmc_carrier,
    "index_prox": lambda: build_finger_prox("index"),
    "index_mid": lambda: build_finger_mid("index"),
    "index_dist": lambda: build_finger_dist("index"),
    "middle_prox": lambda: build_finger_prox("middle"),
    "middle_mid": lambda: build_finger_mid("middle"),
    "middle_dist": lambda: build_finger_dist("middle"),
    "ring_prox": lambda: build_finger_prox("ring"),
    "ring_mid": lambda: build_finger_mid("ring"),
    "ring_dist": lambda: build_finger_dist("ring"),
    "pinky_prox": lambda: build_finger_prox("pinky"),
    "pinky_mid": lambda: build_finger_mid("pinky"),
    "pinky_dist": lambda: build_finger_dist("pinky"),
    "thumb_prox": build_thumb_prox,
    "thumb_dist": build_thumb_dist,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    vols = {}
    try:
        for k in sel:
            log(f"\n==== NORTH STAR HAND v2: {k} ====")
            vols[k] = round(JOBS[k](), 2)
        summary_path = HAND_WIP / "hand_5finger_vol_summary.json"
        existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
        existing.update(vols)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL NORTH STAR HAND v2 PARTS DONE: {vols}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

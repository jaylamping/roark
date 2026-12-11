"""Build North Star Sculpted Layout 2A 19 mm Motor-Free 5-Finger Hand in SolidWorks (Left Hand, Torso Frame, mm).

Uses compound-curved multi-station superellipsoid lofts (loft_profile_y) matching Roark's North Star
industrial design language:
  - Smooth organic palm flaring from 55 mm wrist root to 76 mm arched knuckles with compound dorsal/palmar
    doming, split cleanly into dorsal chassis (Z <= +2.5) and removable palmar cover (Z >= +2.5) carrying
    the 3 signature North Star palmar grip pads (thenar, hypothenar, and distal metacarpal).
  - True elliptical/pill-shaped compound-lofted phalanges with tapered waists, rounded knuckle domes,
    bullet-domed fingertips, and recessed internal 4-bar linkage slots.

Bolts directly onto hand_wrist_palm_yoke_left at Y = -58.5 mm (4x M3 on X0 +- 21.0, Z = +-4.5 mm,
central Ø9.5 mm hollow Bowden entry). Zero motors in the palm.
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


def loft_organic_y(d, profile, name, cx=0.0, cz=0.0, n=40):
    """Loft (y, rx+, rx-, rz+, rz-, exp_n) superellipsoid stations without the 4 mm min-radius clamp."""
    sks = []
    for idx, (y, rxp, rxm, rzp, rzm, exp_n) in enumerate(profile):
        pts = superellipse_y(y, rxp, rxm, rzp, rzm, exp_n=exp_n, cx=cx, cz=cz, n=n)
        sks.append(ysk(d, y, f"{name}_S{idx}", lambda s, p=pts: s.spline(p, closed=True)))
    return loft_boss(d, sks, name)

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

# 6-station compound-curved North Star palm superellipsoid profile: (y, rxp [+X radial], rxm [-X ulnar], rzp [+Z palmar], rzm [-Z dorsal], exp_n)
PALM_LOFT = [
    (Y_ROOT,  27.5, 27.5,  9.5,  9.5, 2.5),   # Wrist root mating 56x19 mm palm yoke cleanly
    (-72.0,   31.5, 29.5,  9.8,  9.6, 2.3),   # Smooth hourglass flare out of wrist
    (-96.0,   38.5, 34.0, 10.4,  9.8, 2.2),   # Sculpted thenar (thumb) & hypothenar fullness
    (-118.0,  38.0, 35.5,  9.6,  9.4, 2.3),   # Mid-metacarpal palm width (73.5 mm)
    (-133.0,  36.5, 34.0,  8.6,  8.6, 2.3),   # Distal knuckle arch taper
    (-139.5,  31.5, 28.5,  6.5,  6.5, 2.1),   # Smoothly rounded distal knuckle crest
]

COVER_M25_PTS = [
    (X0 - 22.0, -72.0), (X0 + 23.0, -72.0),
    (X0 - 28.0, -104.0), (X0 + 22.0, -104.0),
    (X0 - 26.0, -125.0), (X0 + 28.0, -125.0),
]


def build_palm_chassis():
    """Compound-domed dorsal half of the 19 mm motor-free palm (Z <= +2.5 mm) w/ 4x MCP clevises & Bowden bay."""
    name = "hand_palm_chassis_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Compound-curved North Star palm superellipsoid loft, split cleanly at Z = +2.5 mm (keep dorsal Z <= +2.5)
    loft_organic_y(d, PALM_LOFT, "PALM_SHELL", cx=X0, cz=Z0, n=48)
    cut_half_space(d, "Z", 2.5, -1, "SPLIT_PALMAR")

    # 2. Internal motor-free Bowden & tendon routing bay on palmar split face (Z = -2.5..+2.5 mm, 5.0 mm deep)
    extrude(d, zsk(d, 3.0, "BOWDEN_BAY",
                   lambda s: s.rpoly([
                       (X0 - 17.0, -68.0, 3.0),
                       (X0 + 18.0, -68.0, 3.0),
                       (X0 + 25.0, -120.0, 3.0),
                       (X0 - 22.0, -120.0, 3.0),
                   ], [5.0] * 4)),
            "BOWDEN_BAY", 5.5, NZ, cut=True)

    # 3. Wrist root interface at Y = -58.5: central Ø9.5 mm Bowden entry + dorsal 2x M3 Ruthex inserts @ (X0+-21, Z=-4.5)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_BOWDEN_IN",
                   lambda s: s.circle((X0, Y_ROOT + 0.5, -0.5), 4.75)),
            "WRIST_BOWDEN_IN", 14.0, NY, cut=True)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_M3_INS",
                   lambda s: [s.circle((X0 + dx, Y_ROOT + 0.5, -4.5), 2.1) for dx in (-21.0, 21.0)]),
            "WRIST_M3_INS", 7.0, NY, cut=True)

    # 4. 4x Finger MCP knuckle clevis cheeks + MR52ZZ bearing seats + Loop-1 ground pin A bores
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        fx, fy, fw = f["x"], f["y_mcp"], f["w"]
        gap_half = fw * 0.28
        cheek_t = 2.8
        for side, x_start in (("L", fx - gap_half - cheek_t), ("R", fx + gap_half)):
            extrude(d, xsk(d, x_start, f"MCP_{fname}_{side}",
                           lambda s, x=x_start, y=fy: s.rpoly(rect_pts((x, y + 4.5, Z0 + 0.2), Y, Z, 16.0, 14.5), [4.5] * 4)),
                    f"MCP_{fname}_{side}", cheek_t, X)
        extrude(d, xsk(d, fx - gap_half - cheek_t - 0.5, f"MCP_CLR_{fname}",
                       lambda s, x=fx - gap_half - cheek_t - 0.5, y=fy: s.circle((x, y, Z0), R_PIN2_CLR)),
                f"MCP_CLR_{fname}", 2 * (gap_half + cheek_t) + 1.0, X, cut=True)
        extrude(d, xsk(d, fx - gap_half - cheek_t - 0.3, f"MCP_BRG_L_{fname}",
                       lambda s, x=fx - gap_half - cheek_t - 0.3, y=fy: s.circle((x, y, Z0), R_MR52)),
                f"MCP_BRG_L_{fname}", 2.6, X, cut=True)
        extrude(d, xsk(d, fx + gap_half + cheek_t + 0.3, f"MCP_BRG_R_{fname}",
                       lambda s, x=fx + gap_half + cheek_t + 0.3, y=fy: s.circle((x, y, Z0), R_MR52)),
                f"MCP_BRG_R_{fname}", 2.6, NX, cut=True)
        p4 = H5.finger_4bar_params(fname)
        y_a = fy - p4["ax"]
        z_a = Z0 - p4["ay"]
        extrude(d, xsk(d, fx - gap_half - cheek_t - 0.5, f"PINA_{fname}",
                       lambda s, x=fx - gap_half - cheek_t - 0.5, ya=y_a, za=z_a: s.circle((x, ya, za), R_PIN2_FIT)),
                f"PINA_{fname}", 2 * (gap_half + cheek_t) + 1.0, X, cut=True)
        extrude(d, ysk(d, fy + 16.0, f"PTFE_{fname}",
                       lambda s, x=fx, y=fy + 16.0: s.circle((x, y, Z0), R_PTFE)),
                f"PTFE_{fname}", 8.0, NY, cut=True)

    # 5. Radial (+X) Thumb CMC 2x M2.5 Ruthex insert bores at (X0 + 31, Y = -96 & -108)
    extrude(d, zsk(d, 3.0, "THUMB_CMC_M25",
                   lambda s: [s.circle((X0 + 31.0, -96.0, 3.0), 1.8), s.circle((X0 + 31.0, -108.0, 3.0), 1.8)]),
            "THUMB_CMC_M25", 7.0, NZ, cut=True)

    # 6. 6x M2.5 perimeter cover mounting inserts
    extrude(d, zsk(d, 3.0, "COVER_M25_INS",
                   lambda s: [s.circle((cx, cy, 3.0), 1.8) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_INS", 6.5, NZ, cut=True)

    return finish_part(d, name, "North Star compound-domed 19 mm motor-free palm chassis (dorsal half)")


def build_palm_cover():
    """Compound-domed removable palmar cover (Z >= +2.5 mm) with 3 sculpted North Star palmar grip pads."""
    name = "hand_palm_cover_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Identical compound-curved North Star palm loft, keeping palmar half (Z >= +2.5) and trimming behind MCPs (Y >= -132)
    loft_organic_y(d, PALM_LOFT, "COVER_LOFT", cx=X0, cz=Z0, n=48)
    cut_half_space(d, "Z", 2.5, +1, "SPLIT_DORSAL")
    cut_half_space(d, "Y", -131.5, +1, "TRIM_DISTAL")

    # 2. Recessed anatomical palm creases dividing the 3 signature North Star palmar grip pads (thenar, hypothenar, distal bar)
    # Central palmar hollow crease (Y = -108..-74, X = X0 - 8..+8, shallow ~1.2 mm contoured recess)
    extrude(d, zsk(d, 11.5, "PALM_CREASE_MID",
                   lambda s: s.rpoly([
                       (X0 - 7.0, -76.0, 11.5),
                       (X0 + 6.0, -76.0, 11.5),
                       (X0 + 9.0, -109.0, 11.5),
                       (X0 - 10.0, -109.0, 11.5),
                   ], [4.5] * 4)),
            "PALM_CREASE_MID", 2.7, NZ, cut=True)
    # Transverse distal palmar crease separating metacarpal bar pad from thenar/hypothenar pads (Y = -114..-110)
    extrude(d, zsk(d, 11.5, "PALM_CREASE_DIST",
                   lambda s: s.rpoly(rect_pts((X0 + 1.0, -112.5, 11.5), X, Y, 62.0, 3.2), [1.4] * 4)),
            "PALM_CREASE_DIST", 2.8, NZ, cut=True)

    # 3. Radial thumb CMC relief pocket on +X palmar corner
    extrude(d, zsk(d, 2.0, "THUMB_RELIEF",
                   lambda s: s.circle((X0 + 35.5, -102.0, 2.0), 10.0)),
            "THUMB_RELIEF", 10.0, Z, cut=True)

    # 4. 6x M2.5 counterbored cover mounting screws
    extrude(d, zsk(d, 2.0, "COVER_M25_CLR",
                   lambda s: [s.circle((cx, cy, 2.0), 1.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CLR", 10.0, Z, cut=True)
    extrude(d, zsk(d, 11.5, "COVER_M25_CB",
                   lambda s: [s.circle((cx, cy, 11.5), 2.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CB", 4.5, NZ, cut=True)

    # 5. Wrist root palmar 2x M3 inserts @ (X0+-21, Z=+4.5)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_M3_PALM",
                   lambda s: [s.circle((X0 + dx, Y_ROOT + 0.5, 4.5), 2.1) for dx in (-21.0, 21.0)]),
            "WRIST_M3_PALM", 7.0, NY, cut=True)

    return finish_part(d, name, "North Star compound-domed palmar cover (3 sculpted grip pads, 6x M2.5)")


def build_thumb_cmc_mount():
    """Sculpted 2-DOF opposable thumb CMC rotary turret blending into the radial thenar eminence."""
    name = "hand_thumb_cmc_mount_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]  # (240.0, -102.0, 6.0)

    extrude(d, zsk(d, 2.5, "CMC_BASE",
                   lambda s: s.rpoly(rect_pts((X0 + 32.5, cy, 2.5), X, Y, 12.0, 22.0), [4.5] * 4)),
            "CMC_BASE", 4.2, Z)
    extrude(d, zsk(d, 2.0, "CMC_M25",
                   lambda s: [s.circle((X0 + 31.0, -96.0, 2.0), 1.4), s.circle((X0 + 31.0, -108.0, 2.0), 1.4)]),
            "CMC_M25", 5.5, Z, cut=True)

    rev_y(d, "CMC_TURRET", [
        (1.3, cy - 7.5),
        (7.2, cy - 7.5),
        (7.2, cy + 5.0),
        (1.3, cy + 5.0),
    ], cx=cx, cz=cz, radii=[0.3, 1.5, 1.5, 0.3])
    rev_y(d, "CMC_BRG_TOP", [(0.0, cy + 2.5), (R_MR52, cy + 2.5), (R_MR52, cy + 5.5), (0.0, cy + 5.5)], cx=cx, cz=cz, cut=True)
    rev_y(d, "CMC_BRG_BOT", [(0.0, cy - 8.0), (R_MR52, cy - 8.0), (R_MR52, cy - 5.0), (0.0, cy - 5.0)], cx=cx, cz=cz, cut=True)

    return finish_part(d, name, "North Star sculpted 2-DOF opposable thumb CMC turret")


def build_finger_prox_78():
    """North Star elliptical/pill-shaped compound-lofted 38 mm proximal phalanx w/ internal 4-bar slot."""
    name = "hand_finger_prox_78"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L1 = 38.0

    # Smooth 5-station elliptical/pill superellipsoid loft (organic taper + subtle anatomical waist!)
    loft_organic_y(d, [
        (  4.5, 5.2, 5.2, 4.8, 4.6, 2.0),   # rounded MCP knuckle dome
        (  0.0, 7.2, 7.2, 6.8, 6.2, 2.1),   # MCP base (14.4 x 13.0 mm oval)
        (-19.0, 6.6, 6.6, 6.0, 5.7, 2.0),   # subtle anatomical mid-phalanx waist
        ( -L1,  6.3, 6.3, 5.8, 5.4, 2.1),   # PIP joint barrel
        (-L1 - 4.2, 4.6, 4.6, 4.2, 4.0, 2.0),  # rounded PIP dome
    ], "PROX_LOFT", cx=0.0, cz=0.0, n=36)

    # Central recessed 4-bar linkage slot (3.6 mm wide)
    extrude(d, xsk(d, -1.8, "PROX_BAR_SLOT",
                   lambda s: s.rpoly(rect_pts((-1.8, -L1 * 0.5, 1.4), Y, Z, L1 + 4.0, 8.4), [2.0] * 4)),
            "PROX_BAR_SLOT", 3.6, X, cut=True)

    # MCP clevis clearance shoulders fitting cleanly into palm knuckle cheeks
    for side, x0 in (("L", -8.0), ("R", 4.0)):
        extrude(d, xsk(d, x0, f"MCP_SHOULDER_{side}",
                       lambda s, x=x0: s.rpoly(rect_pts((x, 1.0, 0.0), Y, Z, 12.0, 15.0), [3.0] * 4)),
                f"MCP_SHOULDER_{side}", 4.0, X, cut=True)

    # MCP (0,0), PIP (-38,0), Loop-2 anchor C (-37.5, +5.2) Ø2.06 mm pin bores
    extrude(d, xsk(d, -8.5, "PROX_PINS",
                   lambda s: [s.circle((-8.5, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-8.5, -L1, 0.0), R_PIN2_FIT),
                              s.circle((-8.5, -L1 + 0.5, 5.2), R_PIN2_FIT)]),
            "PROX_PINS", 17.0, X, cut=True)

    return finish_part(d, name, "North Star compound-lofted 38 mm proximal phalanx")


def build_finger_mid_78():
    """North Star elliptical/pill-shaped compound-lofted 22 mm middle phalanx w/ internal 4-bar slot."""
    name = "hand_finger_mid_78"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L2 = 22.0

    loft_organic_y(d, [
        (  3.8, 4.5, 4.5, 4.2, 4.0, 2.0),
        (  0.0, 6.2, 6.2, 5.7, 5.3, 2.1),
        (-11.0, 5.8, 5.8, 5.3, 4.9, 2.0),
        ( -L2,  5.6, 5.6, 5.0, 4.6, 2.1),
        (-L2 - 3.6, 4.0, 4.0, 3.6, 3.4, 2.0),
    ], "MID_LOFT", cx=0.0, cz=0.0, n=36)

    extrude(d, xsk(d, -1.8, "MID_BAR_SLOT",
                   lambda s: s.rpoly(rect_pts((-1.8, -L2 * 0.5, 1.2), Y, Z, L2 + 3.0, 7.6), [1.8] * 4)),
            "MID_BAR_SLOT", 3.6, X, cut=True)

    bx = 6.20 * math.cos(math.radians(150.0))
    bz = -6.20 * math.sin(math.radians(150.0))
    extrude(d, xsk(d, -7.5, "MID_PINS",
                   lambda s: [s.circle((-7.5, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-7.5, -L2, 0.0), R_PIN2_FIT),
                              s.circle((-7.5, -bx, -bz), R_PIN2_FIT)]),
            "MID_PINS", 15.0, X, cut=True)

    return finish_part(d, name, "North Star compound-lofted 22 mm middle phalanx")


def build_finger_dist_78():
    """North Star bullet-domed compound-lofted 18 mm ergonomic fingertip."""
    name = "hand_finger_dist_78"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L3 = 18.0

    # True bullet/ellipsoid fingertip dome (5 smooth superellipse stations!)
    loft_organic_y(d, [
        (  3.5, 4.0, 4.0, 3.8, 3.5, 2.0),
        (  0.0, 5.6, 5.6, 5.2, 4.6, 2.1),
        ( -9.5, 5.2, 5.2, 4.8, 4.2, 2.0),
        (-15.0, 3.8, 3.8, 3.6, 3.0, 2.0),
        ( -L3,  1.2, 1.2, 1.1, 1.0, 2.0),
    ], "DIST_LOFT", cx=0.0, cz=0.0, n=36)

    # Internal 3.0 mm wide Loop-2 lever tang (hides cleanly inside middle phalanx 3.6 mm slot)
    dx = 6.30 * math.cos(math.radians(145.0))
    dz = -6.30 * math.sin(math.radians(145.0))
    extrude(d, xsk(d, -1.5, "DIST_TANG",
                   lambda s: s.rpoly(rect_pts((-1.5, 3.0, 2.0), Y, Z, 8.0, 6.6), [2.0] * 4)),
            "DIST_TANG", 3.0, X)
    extrude(d, xsk(d, -6.5, "DIST_PINS",
                   lambda s: [s.circle((-6.5, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-6.5, -dx, -dz), R_PIN2_FIT)]),
            "DIST_PINS", 13.0, X, cut=True)

    return finish_part(d, name, "North Star bullet-domed 18 mm distal fingertip")


def build_thumb_prox():
    """North Star compound-lofted 34 mm opposable thumb proximal phalanx."""
    name = "hand_thumb_prox"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L1 = 34.0

    loft_organic_y(d, [
        (  4.5, 5.8, 5.8, 5.4, 5.0, 2.0),
        (  0.0, 7.8, 7.8, 7.0, 6.4, 2.1),
        (-17.0, 7.1, 7.1, 6.4, 5.9, 2.0),
        ( -L1,  6.8, 6.8, 6.1, 5.6, 2.1),
        (-L1 - 4.2, 5.0, 5.0, 4.6, 4.2, 2.0),
    ], "TPROX_LOFT", cx=0.0, cz=0.0, n=36)

    extrude(d, xsk(d, -1.9, "TPROX_SLOT",
                   lambda s: s.rpoly(rect_pts((-1.9, -L1 * 0.5, 1.2), Y, Z, L1 + 3.0, 8.6), [2.0] * 4)),
            "TPROX_SLOT", 3.8, X, cut=True)
    extrude(d, xsk(d, -9.0, "TPROX_PINS",
                   lambda s: [s.circle((-9.0, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-9.0, -L1, 0.0), R_PIN2_FIT)]),
            "TPROX_PINS", 18.0, X, cut=True)

    return finish_part(d, name, "North Star compound-lofted 34 mm thumb proximal phalanx")


def build_thumb_dist():
    """North Star bullet-domed compound-lofted 28 mm ergonomic thumb tip."""
    name = "hand_thumb_dist"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L2 = 28.0

    loft_organic_y(d, [
        (  4.0, 5.0, 5.0, 4.6, 4.2, 2.0),
        (  0.0, 6.9, 6.9, 6.2, 5.5, 2.1),
        (-15.0, 6.5, 6.5, 5.8, 4.9, 2.0),
        (-23.5, 4.8, 4.8, 4.2, 3.6, 2.0),
        ( -L2,  1.5, 1.5, 1.3, 1.2, 2.0),
    ], "TDIST_LOFT", cx=0.0, cz=0.0, n=36)

    extrude(d, xsk(d, -8.0, "TDIST_PIN",
                   lambda s: s.circle((-8.0, 0.0, 0.0), R_PIN2_FIT)),
            "TDIST_PIN", 16.0, X, cut=True)

    return finish_part(d, name, "North Star bullet-domed 28 mm thumb distal phalanx")


JOBS = {
    "palm_chassis": build_palm_chassis,
    "palm_cover": build_palm_cover,
    "thumb_cmc": build_thumb_cmc_mount,
    "finger_prox": build_finger_prox_78,
    "finger_mid": build_finger_mid_78,
    "finger_dist": build_finger_dist_78,
    "thumb_prox": build_thumb_prox,
    "thumb_dist": build_thumb_dist,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    vols = {}
    try:
        for k in sel:
            log(f"\n==== NORTH STAR HAND 5-FINGER: {k} ====")
            vols[k] = round(JOBS[k](), 2)
        summary_path = HAND_WIP / "hand_5finger_vol_summary.json"
        existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
        existing.update(vols)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL NORTH STAR HAND PARTS DONE: {vols}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

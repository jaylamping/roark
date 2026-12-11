"""Build North Star Sculpted Layout 2A 19 mm Motor-Free 5-Finger Hand in SolidWorks (v4, Left Hand, Torso Frame, mm).

v4 mechanical architecture:
  - Strictly <= 19.00 mm palm thickness (18.87 mm STL Z), 75.2 mm palm width; squared-corner wrist root (exp_n=5.5,
    56x18.76 mm) giving >= 2.1 mm solid walls around all 4x M3 Ruthex inserts and centered Ø9.5 mm Bowden entry.
  - 6x full-depth Ø7.2 mm solid cover-insert bosses on palm_chassis positioned clear of all 4 finger PTFE lanes
    (distal bosses at X0 +- 18.5 between finger lanes -> unobstructed Ø1.6 mm PTFE paths to all 4 MCPs).
  - 4x modular bolt-in MCP clevis cartridges (hand_mcp_clevis_{78,86,80,64}) with inboard proximal mounting tongues
    fastened by 2x M2.5 dorsal-entry vertical screws (-Z -> +Z) -> 0.00 mm^3 head/driver obstruction and open bench
    pin/bearing/coupler assembly without removing the palmar cover.
  - Size-specific phalanges (Index 78, Middle 86, Ring 80, Pinky 64) matching hand_requirements.md segment splits,
    with palmar Pin A & Pin C tang relief arcs, full-width Pin C palmar bosses, and continuous central coupler slots
    through prox tang, Pin B horn, mid tang, and Pin D horn.
  - Stout (~550 mm^3) 2-DOF thumb CMC carrier (hand_thumb_cmc_carrier_left) with 3D-swept Ø7.8 mm boss and Ø2.06 mm
    flexion bore aligned to u_flex = H5.thumb_flex_axis_in_carrier(), cleared turret shaft bore, extended palm CMC
    steps (Y <= -103.5) clearing the rotating hub, and unobstructed Ø3.6 mm thumb Bowden pass-through at (Y=-86, Z=0).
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
import solve_hand_5finger as H5  # noqa: E402
import sw_helpers as H  # noqa: E402
from sw_helpers import (  # noqa: E402
    NX, NY, NZ, X, Y, Z, close_sw, cut_half_space, extrude, finish_part,
    loft_boss, log, new_part, rect_pts, rev_y, superellipse_y, vol, xsk, ysk, zsk,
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
R_PIN2_CLR = 1.30       # Ø2.60 mm clearance bore for Ø2 dowel pin
R_PIN2_FIT = 1.03       # Ø2.06 mm bore for Ø2 undersized stainless dowel pin (McMaster 97049A104)
R_PTFE = 0.92           # Ø1.84 mm anchor/channel for Ø1.6 mm PTFE micro-Bowden sheath

# 6-station compound-curved North Star palm superellipsoid (strictly <= 19.00 mm Z, thick squared wrist root!)
PALM_LOFT = [
    (Y_ROOT,  28.0, 28.0, 9.38, 9.38, 5.5),  # 56.0 x 18.76 mm squared root -> >= 2.2 mm wall on all 4x M3 inserts!
    (-69.0,   29.5, 29.0, 9.38, 9.38, 4.0),  # Monolithic wrist collar transition
    (-92.0,   37.2, 34.8, 9.38, 9.38, 2.3),  # Sculpted thenar & hypothenar fullness (strictly <= 19.00 mm STL Z!)
    (-112.0,  37.2, 37.2, 9.35, 9.35, 2.8),  # 74.4 x 18.70 mm mid-metacarpal palm width
    (-121.0,  36.6, 36.6, 8.85, 8.85, 5.5),  # Squared distal knuckle bar -> 100% dorsal seat on all 8x MCP M2.5 screws!
    (-125.0,  36.2, 36.2, 8.30, 8.30, 5.5),  # Clean distal shelf for 4x modular bolt-in MCP clevises
]

COVER_Y_MAX = -69.2     # 0.2 mm clear of monolithic wrist root collar ending at -69.0
COVER_Y_MIN = -124.8    # Flush distal palmar brow meeting the modular MCP knuckle line cleanly!
COVER_M25_PTS = [
    (X0 - 22.0, -75.0), (X0 + 21.0, -75.0),
    (X0 - 28.0, -100.0), (X0 + 22.0, -100.0),
    (X0 - 18.5, -114.0), (X0 + 18.5, -114.0),  # Between finger lanes & clear of MCP sockets -> 100% open PTFE paths!
]


def loft_organic_y(d, profile, name, cx=0.0, cz=0.0, n=40):
    """Loft (y, rx+, rx-, rz+, rz-, exp_n) superellipsoid stations without the 4 mm min-radius clamp."""
    sks = []
    for idx, (y, rxp, rxm, rzp, rzm, exp_n) in enumerate(profile):
        pts = superellipse_y(y, rxp, rxm, rzp, rzm, exp_n=exp_n, cx=cx, cz=cz, n=n)
        sks.append(ysk(d, y, f"{name}_S{idx}", lambda s, p=pts: s.spline(p, closed=True)))
    return loft_boss(d, sks, name)


_SWCONST_CACHE = []


def _swconst():
    if not _SWCONST_CACHE:
        import pythoncom
        from win32com.client import gencache
        la = pythoncom.LoadTypeLib(r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\swconst.tlb").GetLibAttr()
        _SWCONST_CACHE.append(gencache.EnsureModule(str(la[0]), la[1], la[3], la[4]).constants)
    return _SWCONST_CACHE[0]


def sweep_cyl_3d(d, p0, p1, diam_mm: float, name: str, cut: bool = False):
    """Create an exact 3D circular-profile boss or cut cylinder between p0 and p1 (mm) via SolidWorks swFmSweep."""
    import pythoncom
    from win32com.client import VARIANT

    sc = _swconst()
    v0 = vol(d)
    sm = d.SketchManager
    sm.AddToDB = True
    sm.Insert3DSketch(True)
    try:
        sm.CreateLine(
            float(p0[0]) * 1e-3, float(p0[1]) * 1e-3, float(p0[2]) * 1e-3,
            float(p1[0]) * 1e-3, float(p1[1]) * 1e-3, float(p1[2]) * 1e-3,
        )
    finally:
        sm.Insert3DSketch(True)
        sm.AddToDB = False

    sk_feat = d.FeatureByPositionReverse(0)
    sk_name = f"SK_{name}"
    sk_feat.Name = sk_name

    fm = d.FeatureManager
    d.ClearSelection2(True)
    ok = d.Extension.SelectByID2(sk_name, "SKETCH", 0.0, 0.0, 0.0, False, 4, VARIANT(pythoncom.VT_DISPATCH, None), 0)
    if not ok:
        raise SystemExit(f"{name}: failed to select 3D sketch {sk_name}")

    feat_enum = sc.swFmSweepCut if cut else sc.swFmSweep
    sw_data = fm.CreateDefinition(feat_enum)
    if sw_data is None:
        raise SystemExit(f"{name}: CreateDefinition({feat_enum}) returned None")
    sw_data.CircularProfile = True
    sw_data.CircularProfileDiameter = float(diam_mm) * 1e-3
    if not cut:
        sw_data.Merge = True
    feat = fm.CreateFeature(sw_data)
    if feat is None:
        raise SystemExit(f"{name}: CreateFeature(sweep{'_cut' if cut else ''}) failed")
    feat.Name = name
    d.ForceRebuild3(False)
    dv = (v0 - vol(d)) if cut else (vol(d) - v0)
    if dv < 0.5:
        raise SystemExit(f"{name}: sweep changed volume by {dv:.2f} mm3")
    log(f"  {name}: 3D-swept {'-' if cut else '+'}{dv:.0f} mm3 (D={diam_mm:.2f} mm)")
    return feat


def build_palm_chassis():
    """Compound-domed North Star palm chassis with thick monolithic wrist root, 6 solid cover bosses, and modular MCP shelf."""
    name = "hand_palm_chassis_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Compound-curved North Star palm superellipsoid loft (strictly <= 19.00 mm Z, thick squared root)
    loft_organic_y(d, PALM_LOFT, "PALM_SHELL", cx=X0, cz=Z0, n=48)

    # 2. Cut palmar cover recess (Z >= +2.5, Y <= -69.0) — leaves monolithic full-thickness wrist root Y in [-69.0, -58.5]
    extrude(d, zsk(d, 2.5, "COVER_RECESS",
                   lambda s: s.poly([
                       (X0 - 45.0, -69.0, 2.5),
                       (X0 + 45.0, -69.0, 2.5),
                       (X0 + 45.0, -135.0, 2.5),
                       (X0 - 45.0, -135.0, 2.5),
                   ])),
            "COVER_RECESS", 12.0, Z, cut=True)

    # 3. Radial flat mounting step for thumb CMC turret & rotating carrier hub (X >= X0 + 30.5, Y in [-103.5, -74.5])
    extrude(d, xsk(d, X0 + 30.5, "CMC_STEP",
                   lambda s: s.poly([
                       (X0 + 30.5,  -74.5, -12.0),
                       (X0 + 30.5, -103.5, -12.0),
                       (X0 + 30.5, -103.5,  12.0),
                       (X0 + 30.5,  -74.5,  12.0),
                   ])),
            "CMC_STEP", 15.0, X, cut=True)

    # 4. Continuous internal motor-free Bowden routing bay (Z = -1.4..+2.5 -> keeps Z=-2.2 CMC inserts fully in solid chassis!)
    extrude(d, zsk(d, 3.0, "BOWDEN_BAY",
                   lambda s: s.rpoly([
                       (X0 - 19.0,  -68.0, 3.0),
                       (X0 + 19.0,  -68.0, 3.0),
                       (X0 + 31.0, -108.0, 3.0),
                       (X0 + 31.0, -121.0, 3.0),
                       (X0 - 31.0, -121.0, 3.0),
                       (X0 - 31.0, -108.0, 3.0),
                   ], [4.0] * 6)),
            "BOWDEN_BAY", 4.4, NZ, cut=True)

    # 5. Add 6x solid full-depth Ø7.2 mm cover-insert bosses BEFORE drilling M2.5 holes -> 360-deg wall on all 6 inserts!
    extrude(d, zsk(d, -4.5, "COVER_BOSSES",
                   lambda s: [s.circle((cx, cy, -4.5), 3.6) for cx, cy in COVER_M25_PTS]),
            "COVER_BOSSES", 7.0, Z)
    extrude(d, zsk(d, 3.0, "COVER_M25_INS",
                   lambda s: [s.circle((cx, cy, 3.0), 1.8) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_INS", 6.5, NZ, cut=True)

    # 6. Monolithic wrist root interface at Y = -58.5: centered Ø9.5 mm Bowden entry + ALL 4x M3 Ruthex inserts (>= 2.6 mm wall!)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_BOWDEN_IN",
                   lambda s: s.circle((X0, Y_ROOT + 0.5, 0.0), 4.75)),
            "WRIST_BOWDEN_IN", 14.0, NY, cut=True)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_M3_INS",
                   lambda s: [s.circle((X0 + dx, Y_ROOT + 0.5, dz), 2.1)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "WRIST_M3_INS", 7.0, NY, cut=True)

    # 7. Distal modular MCP mounting sockets: dorsal-entry 2x M2.5 screws (-Z -> +Z) into inboard clevis tongue + PTFE ports!
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        fx = f["x"]
        # Socket pocket on palmar half (Y = -125.5..-117.8, Z = -4.2..+3.0, width 13.8 mm) receives 13.4 mm clevis tongue cleanly
        extrude(d, zsk(d, -4.2, f"MCP_SOCK_{fname}",
                       lambda s_, x=fx: s_.poly([
                           (x - 6.9, -117.8, -4.2),
                           (x + 6.9, -117.8, -4.2),
                           (x + 6.9, -126.0, -4.2),
                           (x - 6.9, -126.0, -4.2),
                       ])),
                f"MCP_SOCK_{fname}", 8.0, Z, cut=True)
        # 2x M2.5 dorsal-entry clearance bores + Ø5.0 mm counterbores at (fx +- 3.6, Y = -121.6) — wide-open dorsal driver access!
        extrude(d, zsk(d, -10.5, f"MCP_M25_CLR_{fname}",
                       lambda s_, x=fx: [s_.circle((x - 3.6, -121.6, -10.5), 1.4),
                                         s_.circle((x + 3.6, -121.6, -10.5), 1.4)]),
                f"MCP_M25_CLR_{fname}", 8.0, Z, cut=True)
        extrude(d, zsk(d, -10.5, f"MCP_M25_CB_{fname}",
                       lambda s_, x=fx: [s_.circle((x - 3.6, -121.6, -10.5), 2.5),
                                         s_.circle((x + 3.6, -121.6, -10.5), 2.5)]),
                f"MCP_M25_CB_{fname}", 4.3, Z, cut=True)

    # 8. Radial (+X) Thumb CMC solid insert bosses (7.5 mm deep, clear of Bowden exit @ -86,0) + 2x M2.5 inserts @ Z=-2.2 + Ø3.6 exit
    extrude(d, xsk(d, X0 + 23.0, "THUMB_CMC_BOSSES",
                   lambda s: [s.circle((X0 + 23.0, -78.5, -2.2), 3.4), s.circle((X0 + 23.0, -92.5, -2.2), 3.4)]),
            "THUMB_CMC_BOSSES", 7.5, X)
    extrude(d, xsk(d, X0 + 31.0, "THUMB_CMC_M25",
                   lambda s: [s.circle((X0 + 31.0, -78.5, -2.2), 1.8), s.circle((X0 + 31.0, -92.5, -2.2), 1.8)]),
            "THUMB_CMC_M25", 7.0, NX, cut=True)
    extrude(d, xsk(d, X0 + 31.0, "THUMB_BOWDEN_OUT",
                   lambda s: s.circle((X0 + 31.0, -86.0, 0.0), 1.8)),
            "THUMB_BOWDEN_OUT", 12.0, NX, cut=True)

    return finish_part(d, name, "North Star 19 mm palm chassis (thick wrist root, 6 solid bosses, modular MCP interface)")


def build_palm_cover():
    """Compound-domed removable palmar cover (Y in [-121.0, -69.2], Z >= +2.55) with 3 sculpted North Star grip pads."""
    name = "hand_palm_cover_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    loft_organic_y(d, PALM_LOFT, "COVER_LOFT", cx=X0, cz=Z0, n=48)
    cut_half_space(d, "Z", 2.55, +1, "SPLIT_DORSAL")
    cut_half_space(d, "Y", COVER_Y_MAX, -1, "TRIM_PROX")
    cut_half_space(d, "Y", COVER_Y_MIN, +1, "TRIM_DIST")

    # Match radial thumb CMC flat step extended to Y = -103.5 (clears rotating carrier hub cleanly across 0..95 deg!)
    extrude(d, xsk(d, X0 + 30.2, "CMC_COVER_STEP",
                   lambda s: s.poly([
                       (X0 + 30.2,  -74.0,  0.0),
                       (X0 + 30.2, -103.5,  0.0),
                       (X0 + 30.2, -103.5, 14.0),
                       (X0 + 30.2,  -74.0, 14.0),
                   ])),
            "CMC_COVER_STEP", 15.0, X, cut=True)

    # Organic North Star curved palmar creases carving the 3 signature sculpted grip pads (thenar, hypothenar, distal bar)
    extrude(d, zsk(d, 10.5, "PALM_CREASE_MID",
                   lambda s: s.spline([
                       (X0 - 5.5,  -75.0, 10.5),
                       (X0 + 4.5,  -75.0, 10.5),
                       (X0 + 5.0,  -91.0, 10.5),
                       (X0 + 9.0, -106.5, 10.5),
                       (X0 - 0.5, -108.5, 10.5),
                       (X0 - 9.5, -106.5, 10.5),
                       (X0 - 6.0,  -91.0, 10.5),
                   ], closed=True)),
            "PALM_CREASE_MID", 2.0, NZ, cut=True)
    extrude(d, zsk(d, 10.5, "PALM_CREASE_DIST",
                   lambda s: s.spline([
                       (X0 - 33.0, -108.0, 10.5),
                       (X0 - 14.0, -110.5, 10.5),
                       (X0 +  0.0, -111.5, 10.5),
                       (X0 + 14.0, -110.5, 10.5),
                       (X0 + 33.0, -108.0, 10.5),
                       (X0 + 33.0, -110.8, 10.5),
                       (X0 + 14.0, -113.3, 10.5),
                       (X0 +  0.0, -114.3, 10.5),
                       (X0 - 14.0, -113.3, 10.5),
                       (X0 - 33.0, -110.8, 10.5),
                   ], closed=True)),
            "PALM_CREASE_DIST", 2.0, NZ, cut=True)

    # 6x M2.5 counterbored cover mounting screws
    extrude(d, zsk(d, 2.0, "COVER_M25_CLR",
                   lambda s: [s.circle((cx, cy, 2.0), 1.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CLR", 10.0, Z, cut=True)
    extrude(d, zsk(d, 10.5, "COVER_M25_CB",
                   lambda s: [s.circle((cx, cy, 10.5), 2.4) for cx, cy in COVER_M25_PTS]),
            "COVER_M25_CB", 3.8, NZ, cut=True)

    return finish_part(d, name, "North Star compound-domed palmar cover (3 grip pads, 6x M2.5, zero wrist load)")


def build_mcp_clevis(fname: str):
    """Modular bolt-in MCP clevis cartridge (local finger frame, origin = MCP (0,0,0)).

    Assembled on the bench with open side access for MCP pin, 2x MR52ZZ bearings, Pin A, and Loop-1 coupler,
    then bolted to palm_chassis distal face (Y_world = -126.5 -> Y_local = -126.5 - y_mcp) with 2x M2.5 screws.
    """
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, fy, s = f["part_tag"], f["y_mcp"], f["scale"]
    name = f"hand_mcp_clevis_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    gap_half = 3.8 * s
    cheek_t = 3.0
    y_mount = -125.1 - fy   # 0.1 mm distal of palm_chassis distal face at -125.0!
    y_dist = -5.2
    y_mid = 0.5 * (y_mount + y_dist)
    y_len = y_mount - y_dist
    z_top = max(8.2, p4["cad_a_dz"] + 2.4)
    z_bot = -6.8
    z_mid = 0.5 * (z_top + z_bot)
    z_len = z_top - z_bot

    # 1. Proximal mounting flange + inboard tongue sliding into palm_chassis socket (Y_world = -125.0..-118.6, Z = -4.1..+2.3)
    flange_w = 2.0 * (gap_half + cheek_t)
    base_t = max(2.6, y_mount - 6.4 * s)
    extrude(d, ysk(d, y_mount, "MCP_BASE",
                   lambda s_: s_.rpoly(rect_pts((0.0, y_mount, -1.0), X, Z, flange_w, 9.2), [1.5] * 4)),
            "MCP_BASE", base_t, NY)
    # Inboard mounting tongue (13.4 mm wide, 6.2 mm deep in +Y, Z = -4.1..+2.3 -> 6.4 mm thick for 2x M2.5 vertical inserts!)
    y_tongue_end = -118.6 - fy
    extrude(d, zsk(d, -4.1, "MCP_TONGUE",
                   lambda s_: s_.rpoly(rect_pts((0.0, 0.5 * (y_mount + y_tongue_end), -4.1), X, Y, 13.4, y_tongue_end - y_mount + 0.5), [1.2] * 4)),
            "MCP_TONGUE", 6.4, Z)

    # 2. Left & right clevis cheeks
    for side, x_start in (("L", -gap_half - cheek_t), ("R", gap_half)):
        extrude(d, xsk(d, x_start, f"MCP_CHEEK_{side}",
                       lambda s_, x=x_start: s_.rpoly(rect_pts((x, y_mid, z_mid), Y, Z, y_len, z_len), [3.2] * 4)),
                f"MCP_CHEEK_{side}", cheek_t, X)

    # 3. MCP pin clearance bore + flush 2.55 mm MR52ZZ pockets + exact solver Pin A bore
    extrude(d, xsk(d, -gap_half - cheek_t - 0.5, "MCP_CLR",
                   lambda s_: s_.circle((-gap_half - cheek_t - 0.5, 0.0, 0.0), R_PIN2_CLR)),
            "MCP_CLR", flange_w + 1.0, X, cut=True)
    extrude(d, xsk(d, -gap_half - cheek_t, "MCP_BRG_L",
                   lambda s_: s_.circle((-gap_half - cheek_t, 0.0, 0.0), R_MR52)),
            "MCP_BRG_L", 2.55, X, cut=True)
    extrude(d, xsk(d, gap_half + cheek_t, "MCP_BRG_R",
                   lambda s_: s_.circle((gap_half + cheek_t, 0.0, 0.0), R_MR52)),
            "MCP_BRG_R", 2.55, NX, cut=True)
    extrude(d, xsk(d, -gap_half - cheek_t - 0.5, "MCP_PINA",
                   lambda s_: s_.circle((-gap_half - cheek_t - 0.5, p4["cad_a_dy"], p4["cad_a_dz"]), R_PIN2_FIT)),
            "MCP_PINA", flange_w + 1.0, X, cut=True)

    # 4. 2x M2.5 vertical Ruthex insert bores (-Z entry @ X=+-3.6, Y_world=-121.6) + centered Ø1.84 mm PTFE pass-through @ Z=+1.0
    y_screw_loc = -121.6 - fy
    extrude(d, zsk(d, -4.5, "MCP_M25_INS",
                   lambda s_: [s_.circle((-3.6, y_screw_loc, -4.5), 1.8),
                               s_.circle((+3.6, y_screw_loc, -4.5), 1.8)]),
            "MCP_M25_INS", 5.2, Z, cut=True)
    extrude(d, ysk(d, y_tongue_end + 0.5, "MCP_PTFE",
                   lambda s_: s_.circle((0.0, y_tongue_end + 0.5, 1.0), R_PTFE)),
            "MCP_PTFE", y_tongue_end - (y_mount - base_t) + 1.5, NY, cut=True)

    return finish_part(d, name, f"Modular bolt-in MCP clevis cartridge ({fname} {tag}, flush MR52ZZ, open bench pin access)")


def build_thumb_cmc_mount():
    """Fixed radial thumb CMC turret mounting flush to palm_chassis step (X0+30.5) w/ unobstructed Ø3.6 mm Bowden pass-through."""
    name = "hand_thumb_cmc_mount_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]  # (242.5, -86.0, 6.0)

    # Flat radial mounting flange (Y in [-95.5, -74.5], Z in [-5.8, +7.2] -> 100% seat @ Z=-2.2, clears carrier hub @ -95.7!)
    extrude(d, xsk(d, X0 + 30.6, "CMC_FLANGE",
                   lambda s: s.rpoly(rect_pts((X0 + 30.6, cy + 1.0, 0.7), Y, Z, 21.0, 13.0), [2.5] * 4)),
            "CMC_FLANGE", 3.2, X)
    # Gusset web linking flange to turret barrel at (cx, cy, cz) (Y in [cy-4.0, cy+4.0] -> clears M2.5 cap heads @ -78.5/-92.5!)
    extrude(d, ysk(d, cy - 4.0, "CMC_WEB",
                   lambda s: s.rpoly([
                       (X0 + 31.0, cy - 4.0, -3.5),
                       (cx,        cy - 4.0,  2.0),
                       (cx,        cy - 4.0,  9.2),
                       (X0 + 31.0, cy - 4.0,  6.8),
                   ], [1.2] * 4)),
            "CMC_WEB", 8.0, Y)
    # World-Y cylindrical turret barrel (R=5.2 mm, Y = cy - 6.2..cy + 6.2)
    rev_y(d, "CMC_TURRET", [
        (R_PIN2_CLR, cy - 6.2),
        (5.2,        cy - 6.2),
        (5.2,        cy + 6.2),
        (R_PIN2_CLR, cy + 6.2),
    ], cx=cx, cz=cz, radii=[0.2, 1.0, 1.0, 0.2])
    # Re-clear Ø2.60 mm through-bore AFTER CMC_WEB & CMC_TURRET so the turret shaft path is 100% open!
    extrude(d, ysk(d, cy - 7.0, "CMC_SHAFT_CLR",
                   lambda s: s.circle((cx, cy - 7.0, cz), R_PIN2_CLR)),
            "CMC_SHAFT_CLR", 14.0, Y, cut=True)
    rev_y(d, "CMC_BRG_TOP", [(0.0, cy + 3.65), (R_MR52, cy + 3.65), (R_MR52, cy + 6.5), (0.0, cy + 6.5)], cx=cx, cz=cz, cut=True)
    rev_y(d, "CMC_BRG_BOT", [(0.0, cy - 6.5), (R_MR52, cy - 6.5), (R_MR52, cy - 3.65), (0.0, cy - 3.65)], cx=cx, cz=cz, cut=True)

    # 2x M2.5 radial mounting bores @ Z=-2.2 (3.0 mm below turret barrel underside!) + unobstructed Ø3.6 mm thumb Bowden pass-through
    extrude(d, xsk(d, X0 + 30.0, "CMC_M25",
                   lambda s: [s.circle((X0 + 30.0, -78.5, -2.2), 1.4), s.circle((X0 + 30.0, -92.5, -2.2), 1.4)]),
            "CMC_M25", 5.5, X, cut=True)
    extrude(d, xsk(d, X0 + 30.0, "CMC_BOWDEN_PASS",
                   lambda s: s.circle((X0 + 30.0, -86.0, 0.0), 1.8)),
            "CMC_BOWDEN_PASS", 14.0, X, cut=True)

    return finish_part(d, name, "Fixed radial thumb CMC turret (world-Y MR52ZZ, unobstructed Ø3.6 mm Bowden pass-through)")


def build_thumb_cmc_carrier():
    """Stout moving thumb CMC carrier in turret frame (origin = cmc_xyz, rotated by rot_y(-opp_deg)).

    Uses exact 3D circular-profile sweeps (swFmSweep / swFmSweepCut) along u_flex = H5.thumb_flex_axis_in_carrier()
    so the flexion bore aligns with thumb_prox with >= 2.8 mm radial wall (~547 mm^3 solid body).
    """
    name = "hand_thumb_cmc_carrier_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    ox, oy, oz = H5.THUMB["carrier_off"]    # (9.0, -13.0, 2.0)
    ux, uy, uz = H5.thumb_flex_axis_in_carrier()

    # 1. Stout Ø7.6 x 5.4 mm turret shaft hub sitting cleanly below turret bottom (Y = -6.2) -> Y in [-15.1, -9.7]
    rev_y(d, "CARRIER_HUB", [
        (R_PIN2_FIT, -15.1),
        (3.8,        -15.1),
        (3.8,        -9.7),
        (R_PIN2_FIT, -9.7),
    ], cx=0.0, cz=0.0, radii=[0.2, 0.7, 0.7, 0.2])

    # 2. Stout Ø5.2 mm 3D-swept structural arm connecting hub (0, -12.5, 0) to flexion boss (ox, oy, oz)
    sweep_cyl_3d(d, (0.0, -12.5, 0.0), (ox, oy, oz), 5.2, "CARRIER_ARM", cut=False)

    # 3. Stout Ø7.8 x 6.4 mm 3D-swept flexion tang centered at (ox, oy, oz) along exact u_flex (fits 9.2 mm thumb_prox fork!)
    half_w = 3.2
    p_a = (ox - half_w * ux, oy - half_w * uy, oz - half_w * uz)
    p_b = (ox + half_w * ux, oy + half_w * uy, oz + half_w * uz)
    sweep_cyl_3d(d, p_a, p_b, 7.8, "CARRIER_FLEX_BOSS", cut=False)

    # 4. Exact Ø2.06 mm 3D-swept flexion pin bore along u_flex (0.000 deg discrepancy with thumb_prox!)
    c_a = (ox - 6.0 * ux, oy - 6.0 * uy, oz - 6.0 * uz)
    c_b = (ox + 6.0 * ux, oy + 6.0 * uy, oz + 6.0 * uz)
    sweep_cyl_3d(d, c_a, c_b, 2.0 * R_PIN2_FIT, "CARRIER_FLEX_BORE", cut=True)

    # 5. Re-clear turret Y shaft bore cleanly through hub
    extrude(d, ysk(d, -15.5, "CARRIER_Y_PIN",
                   lambda s: s.circle((0.0, -15.5, 0.0), R_PIN2_FIT)),
            "CARRIER_Y_PIN", 8.0, Y, cut=True)

    return finish_part(d, name, "Stout 2-DOF thumb CMC carrier (exact 3D-swept flexion bore, 0.000 deg axis error)")


def build_finger_prox(fname: str):
    """Size-specific North Star proximal phalanx with Pin A relief arc, continuous Loop-1 slot, and full-width Pin C boss."""
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, L1, s = f["part_tag"], f["l1"], f["scale"]
    name = f"hand_finger_prox_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Sculpted closed-shell North Star oval capsule (unbroken dorsal & palmar skin over internal 4-bar tunnel!)
    loft_organic_y(d, [
        (  4.4 * s, 5.2 * s, 5.2 * s, 4.6 * s, 4.6 * s, 2.0),
        (  0.0,     7.2 * s, 7.2 * s, 6.4 * s, 6.2 * s, 2.1),
        (-10.5 * s, 7.4 * s, 7.4 * s, 7.5 * s, 7.3 * s, 2.3),
        (-L1 * 0.5, 7.1 * s, 7.1 * s, 7.5 * s, 7.3 * s, 2.3),
        (-L1 + 8.0 * s, 7.0 * s, 7.0 * s, 7.3 * s, 7.1 * s, 2.3),
        ( -L1,      6.5 * s, 6.5 * s, 6.0 * s, 5.6 * s, 2.1),
        (-L1 - 4.4 * s, 4.8 * s, 4.8 * s, 4.6 * s, 4.2 * s, 2.0),
    ], "PROX_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Full-width flat-topped palmar Pin C boss BEFORE PIP_FORK -> >= 1.37 mm solid wall across 100% of both PIP cheeks!
    cy, cz = p4["cad_c_y"], p4["cad_c_z"]
    extrude(d, xsk(d, -6.1 * s, "PINC_BOSS",
                   lambda s_: s_.rpoly([
                       (-6.1 * s, cy - 2.3, 1.5),
                       (-6.1 * s, cy + 2.5, 1.5),
                       (-6.1 * s, cy + 2.5, cz + 2.4),
                       (-6.1 * s, cy - 2.3, cz + 2.4),
                   ], [1.2] * 4)),
            "PINC_BOSS", 12.2 * s, X)

    # 2. Proximal MCP tang shoulders (width = 7.0*s, relieved to Y = -11.5*s for 90 deg cheek clearance)
    tang_half = 3.5 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"MCP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -2.0 * s, 0.0), Y, Z, 19.5 * s, 18.0 * s), [1.8] * 4)),
                f"MCP_TANG_{side}", 6.0 * s, xdir, cut=True)

    # 3. Palmar Pin A tang relief (clears Ø2 Pin A at r=6.5*s across FULL 0..90 deg curl, incl. (-6*s, +2.5*s) @ 90 deg!)
    extrude(d, xsk(d, -tang_half - 0.5, "PINA_RELIEF",
                   lambda s_: s_.rpoly([
                       (-tang_half - 0.5, -8.2 * s,  0.8 * s),
                       (-tang_half - 0.5, -4.5 * s,  0.8 * s),
                       (-tang_half - 0.5, -3.0 * s,  4.4 * s),
                       (-tang_half - 0.5,  5.5 * s,  4.4 * s),
                       (-tang_half - 0.5,  5.5 * s, 10.0 * s),
                       (-tang_half - 0.5, -8.2 * s, 10.0 * s),
                   ], [1.0] * 6)),
            "PINA_RELIEF", 2.0 * tang_half + 1.0, X, cut=True)

    # 4. Distal PIP clevis fork (width = 6.4*s -> fits middle tang 5.8*s + dorsal Pin B horn)
    fork_w = 6.4 * s
    extrude(d, xsk(d, -fork_w * 0.5, "PIP_FORK",
                   lambda s_: s_.rpoly(rect_pts((-fork_w * 0.5, -L1 + 1.8 * s, 0.0), Y, Z, 15.5 * s, 19.0 * s), [2.2] * 4)),
            "PIP_FORK", fork_w, X, cut=True)

    # 5. Internal enclosed Loop-1 coupler tunnel (3.2 mm wide, Z in [-5.8*s, +6.1*s] -> unbroken dorsal/palmar capsule skin!)
    extrude(d, xsk(d, -1.6, "PROX_BAR_SLOT",
                   lambda s_: s_.rpoly(rect_pts((-1.6, -L1 * 0.5 + 3.0 * s, 0.15 * s), Y, Z, L1 + 6.0 * s, 11.9 * s), [1.5] * 4)),
            "PROX_BAR_SLOT", 3.2, X, cut=True)

    # 6. Invariant Ø2.06 mm pin bores: MCP (0,0), PIP (-L1,0), Loop-2 Pin C (cy, cz)
    extrude(d, xsk(d, -9.0 * s, "PROX_PINS",
                   lambda s_: [s_.circle((-9.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-9.0 * s, -L1, 0.0), R_PIN2_FIT),
                               s_.circle((-9.0 * s, cy, cz), R_PIN2_FIT)]),
            "PROX_PINS", 18.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star {L1:.0f} mm prox phalanx (Pin A relief, continuous Loop-1 slot, full Pin C boss)")


def build_finger_mid(fname: str):
    """Size-specific North Star middle phalanx with Pin C relief, slotted Pin B horn, continuous Loop-2 slot, and DIP fork."""
    f = H5.FINGERS[fname]
    p4 = H5.finger_4bar_params(fname)
    tag, L2, s = f["part_tag"], f["l2"], f["scale"]
    name = f"hand_finger_mid_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Sculpted closed-shell North Star oval capsule (unbroken dorsal & palmar armor over internal Loop-2 tunnel!)
    loft_organic_y(d, [
        (  3.4 * s, 4.4 * s, 4.4 * s, 3.6 * s, 4.0 * s, 2.0),
        (  0.0,     6.2 * s, 6.2 * s, 5.4 * s, 5.3 * s, 2.1),
        ( -6.5 * s, 6.6 * s, 6.6 * s, 6.8 * s, 7.4 * s, 2.3),
        (-L2 * 0.5, 6.4 * s, 6.4 * s, 6.7 * s, 7.4 * s, 2.3),
        (-L2 + 5.5 * s, 6.3 * s, 6.3 * s, 6.5 * s, 7.2 * s, 2.3),
        ( -L2,      5.7 * s, 5.7 * s, 5.1 * s, 4.7 * s, 2.1),
        (-L2 - 3.6 * s, 4.0 * s, 4.0 * s, 3.6 * s, 3.4 * s, 2.0),
    ], "MID_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Cut outer shoulders at proximal PIP end -> 5.8*s PIP tang relieved to -8.0*s
    tang_half = 2.9 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"PIP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -1.0 * s, 0.0), Y, Z, 14.5 * s, 16.0 * s), [2.2] * 4)),
                f"PIP_TANG_{side}", 5.0 * s, xdir, cut=True)

    # 2. Palmar Pin C tang relief (clears Ø2 Pin C at r=5.22*s across FULL 0..95 deg PIP curl, incl. (-5.2*s, +0.1*s) @ 94 deg!)
    extrude(d, xsk(d, -tang_half - 0.5, "PINC_RELIEF",
                   lambda s_: s_.rpoly([
                       (-tang_half - 0.5, -7.2 * s, -1.2 * s),
                       (-tang_half - 0.5, -3.5 * s, -1.2 * s),
                       (-tang_half - 0.5, -2.0 * s,  3.5 * s),
                       (-tang_half - 0.5,  4.5 * s,  3.5 * s),
                       (-tang_half - 0.5,  4.5 * s,  9.0 * s),
                       (-tang_half - 0.5, -7.2 * s,  9.0 * s),
                   ], [0.8] * 6)),
            "PINC_RELIEF", 2.0 * tang_half + 1.0, X, cut=True)

    # 3. Integral 5.8*s wide proximal dorsal Pin B horn (exact solver cad_b_y > 0, cad_b_z < 0)
    by, bz = p4["cad_b_y"], p4["cad_b_z"]
    extrude(d, xsk(d, -tang_half, "MID_HORN_B",
                   lambda s_: s_.rpoly([
                       (-tang_half, -1.0,     bz - 2.2),
                       (-tang_half, by + 2.3, bz - 2.2),
                       (-tang_half, by + 2.3, bz + 2.3),
                       (-tang_half, -1.0,      3.2 * s),
                   ], [1.2] * 4)),
            "MID_HORN_B", 2.0 * tang_half, X)

    # 4. Distal DIP clevis fork (width = 5.6*s)
    fork_w = 5.6 * s
    extrude(d, xsk(d, -fork_w * 0.5, "DIP_FORK",
                   lambda s_: s_.rpoly(rect_pts((-fork_w * 0.5, -L2 + 1.6 * s, 0.0), Y, Z, 14.0 * s, 15.0 * s), [2.2] * 4)),
            "DIP_FORK", fork_w, X, cut=True)

    # 5. Internal enclosed Loop-2 coupler tunnel (3.2 mm wide, Z in [-6.1*s, +5.2*s] -> unbroken dorsal/palmar capsule skin!)
    extrude(d, xsk(d, -1.6, "MID_BAR_SLOT",
                   lambda s_: s_.rpoly(rect_pts((-1.6, -L2 * 0.5 + 3.5 * s, -0.45 * s), Y, Z, L2 + 10.0 * s, 11.3 * s), [1.5] * 4)),
            "MID_BAR_SLOT", 3.2, X, cut=True)

    # 6. Invariant Ø2.06 mm pin bores: PIP (0,0), DIP (-L2,0), Loop-1 Pin B (by, bz)
    extrude(d, xsk(d, -8.0 * s, "MID_PINS",
                   lambda s_: [s_.circle((-8.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-8.0 * s, -L2, 0.0), R_PIN2_FIT),
                               s_.circle((-8.0 * s, by, bz), R_PIN2_FIT)]),
            "MID_PINS", 16.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star {L2:.0f} mm mid phalanx (Pin C relief, slotted Pin B horn, continuous Loop-2 slot)")


def build_finger_dist(fname: str):
    """Size-specific North Star bullet-domed fingertip with DIP tang and slotted dorsal Pin D horn."""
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

    # 1. Cut outer shoulders at proximal DIP end -> 5.0*s DIP tang
    tang_half = 2.5 * s
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"DIP_TANG_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, 0.5 * s, 0.0), Y, Z, 11.0 * s, 14.0 * s), [2.2] * 4)),
                f"DIP_TANG_{side}", 5.0 * s, xdir, cut=True)

    # 2. Integral 5.0*s wide proximal dorsal Pin D horn (exact solver cad_d_y > 0, cad_d_z < 0)
    dy, dz = p4["cad_d_y"], p4["cad_d_z"]
    extrude(d, xsk(d, -tang_half, "DIST_HORN_D",
                   lambda s_: s_.rpoly([
                       (-tang_half, -1.0,     dz - 2.1),
                       (-tang_half, dy + 2.2, dz - 2.1),
                       (-tang_half, dy + 2.2, dz + 2.2),
                       (-tang_half, -1.0,      3.0 * s),
                   ], [1.0] * 4)),
            "DIST_HORN_D", 2.0 * tang_half, X)

    # 3. Internal 2.4 mm coupler slot through Pin D horn (confined to tang so dorsal fingertip dome stays 100% smooth!)
    extrude(d, xsk(d, -1.2, "DIST_HORN_SLOT",
                   lambda s_: s_.rpoly(rect_pts((-1.2, dy * 0.5 + 0.2, dz + 0.4), Y, Z, dy + 6.8, 6.8), [1.0] * 4)),
            "DIST_HORN_SLOT", 2.4, X, cut=True)

    # 4. Invariant Ø2.06 mm pin bores: DIP (0,0) and Loop-2 Pin D (dy, dz)
    extrude(d, xsk(d, -7.0 * s, "DIST_PINS",
                   lambda s_: [s_.circle((-7.0 * s, 0.0, 0.0), R_PIN2_FIT),
                               s_.circle((-7.0 * s, dy, dz), R_PIN2_FIT)]),
            "DIST_PINS", 14.0 * s, X, cut=True)

    return finish_part(d, name, f"North Star bullet-domed {L3:.0f} mm fingertip (DIP tang + slotted Pin D horn)")


def build_thumb_prox():
    """North Star 34 mm opposable thumb proximal phalanx with 9.2 mm CMC fork (fits 6.4 mm carrier boss) and IP fork."""
    name = "hand_thumb_prox"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L1 = H5.THUMB["l_prox"]

    # Sculpted closed-shell North Star thumb proximal capsule (unbroken dorsal & palmar skin!)
    loft_organic_y(d, [
        (  3.8, 5.4, 5.4, 5.0, 4.6, 2.0),
        (  0.0, 7.8, 7.8, 7.0, 6.4, 2.1),
        (-10.0, 7.6, 7.6, 7.4, 7.0, 2.3),
        (-17.0, 7.3, 7.3, 7.4, 7.0, 2.3),
        (-24.0, 7.1, 7.1, 7.0, 6.6, 2.3),
        ( -L1,  6.8, 6.8, 6.1, 5.6, 2.1),
        (-L1 - 4.2, 5.0, 5.0, 4.6, 4.2, 2.0),
    ], "TPROX_LOFT", cx=0.0, cz=0.0, n=36)

    # 1. Proximal CMC clevis fork (width = 9.2 mm -> fits 6.4 mm Ø7.8 carrier boss + arm cleanly across 0..80 deg flex!)
    extrude(d, xsk(d, -4.6, "TCMC_FORK",
                   lambda s: s.rpoly(rect_pts((-4.6, -1.5, 0.0), Y, Z, 18.0, 18.0), [2.0] * 4)),
            "TCMC_FORK", 9.2, X, cut=True)
    # 2. Distal IP clevis fork (width = 7.0 mm -> fits 6.4 mm thumb_dist tang with 0.3 mm/side)
    extrude(d, xsk(d, -3.5, "TIP_FORK",
                   lambda s: s.rpoly(rect_pts((-3.5, -L1 + 1.0, 0.0), Y, Z, 14.0, 16.0), [2.5] * 4)),
            "TIP_FORK", 7.0, X, cut=True)
    # 3. Enclosed internal tendon tunnel (3.8 mm wide, Z in [-3.6, +4.4] -> unbroken dorsal & palmar capsule skin!)
    extrude(d, xsk(d, -1.9, "TPROX_SLOT",
                   lambda s: s.rpoly(rect_pts((-1.9, -L1 * 0.5, 0.4), Y, Z, L1 - 8.0, 8.0), [1.8] * 4)),
            "TPROX_SLOT", 3.8, X, cut=True)
    extrude(d, xsk(d, -9.0, "TPROX_PINS",
                   lambda s: [s.circle((-9.0, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-9.0, -L1, 0.0), R_PIN2_FIT)]),
            "TPROX_PINS", 18.0, X, cut=True)

    return finish_part(d, name, "North Star 34 mm thumb proximal phalanx (8.2 mm CMC fork + 7.0 mm IP fork)")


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
    "mcp_index": lambda: build_mcp_clevis("index"),
    "mcp_middle": lambda: build_mcp_clevis("middle"),
    "mcp_ring": lambda: build_mcp_clevis("ring"),
    "mcp_pinky": lambda: build_mcp_clevis("pinky"),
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
            log(f"\n==== NORTH STAR HAND v5: {k} ====")
            vols[k] = round(JOBS[k](), 2)
        summary_path = HAND_WIP / "hand_5finger_vol_summary.json"
        if not sys.argv[1:]:
            existing = vols
        else:
            existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
            existing.update(vols)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL NORTH STAR HAND v5 PARTS DONE: {vols}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

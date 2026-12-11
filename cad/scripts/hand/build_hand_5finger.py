"""Build North Star Sculpted Layout 2A 19 mm Motor-Free 5-Finger Hand in SolidWorks (v7, Left Hand, Torso Frame, mm).

v7 North Star industrial design & mechanical architecture:
  - G1 pebble-slab master palm loft (pebble_y: crowned dorsal arch, subtly cupped palm, rounded side caps, flush
    56x19.0 R4.5 wrist root, 18.1 mm shell + 0.9 mm proud TPU pads = 19.0 mm overall, zero flat wrist cover step).
  - 4x flush dorsal knuckle tiles (hand_mcp_clevis_{78,86,80,64}) sliced from the master pebble palm loft with a
    clean dorsal seam at Y=-119, 8x flush dorsal M2.5 button-head screws at Y=-123.5, concentric R_mcp fork cheeks,
    and arched dorsal knuckle hoods wrapping each emerging finger.
  - Compact concentric-drum 4-bar fingers (hand_finger_{prox,mid,dist}_{78,86,80,64}) built from exact two-circle
    tangent hulls (hull2) filleted on both side loops prior to cutting concentric circular joint sockets (0.45 mm
    arc seams, zero skinny tang necks, zero mid-body swell, zero dorsal horn windows). Twin 1.0 mm stainless links
    run inside enclosed side tunnels between cheek and tongue; 2x MR52ZZ bearings seat inside each proximal tongue.
  - 3x real printable Matte-Black TPU 95A palmar pads (thenar, hypothenar, distal bar) seated in 1.2 mm flat-floor
    cover pockets and pegged into the 6x cover screw counterbores (zero visible palmar screws), plus flush TPU 95A
    fingertip and thumb-tip thimble caps (hand_tip_cap_{78,86,80,64}, hand_thumb_tip_cap).
  - Integrated radial thenar pod (hand_thenar_pod_left) sliced from the master palm loft around cmc_xyz=(X0+33,-86,+3)
    inside the 19 mm envelope, with a concentric revolved R2-filleted thenar cove and 3D-swept canted thumb carrier.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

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
    NX, NY, NZ, X, Y, Z, arc_band_y, close_sw, cut_half_space, edges_where,
    extrude, fillet, fillet_each, finish_part, loft_boss, log, new_part,
    rect_pts, rev_y, vol, xsk, ysk, zsk,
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
R_PIN2_PORT = 1.12      # Ø2.24 mm assembly insertion port for captive Pin B / Pin D
R_PTFE = 0.92           # Ø1.84 mm anchor/channel for Ø1.6 mm PTFE micro-Bowden sheath

# G1 pebble-slab master palm loft stations: (y, hw_r, hw_u, zd, zp, cap, cr_d, cr_p)
# Max shell thickness <= 18.1 mm; + 0.9 mm proud TPU pads = 19.0 mm overall!
PALM_PEBBLE = [
    (-58.5,  28.0, 28.0, 9.45, 9.45, 4.5, 0.0,  0.0),   # Flush 56.0 x 18.9 R4.5 wrist root matching palm yoke
    (-64.0,  29.2, 29.0, 9.25, 9.15, 7.5, 0.4,  0.2),   # Smooth wrist-to-heel transition
    (-76.0,  35.6, 33.0, 9.15, 8.75, 9.0, 1.0,  0.3),   # Lower thenar / hypothenar sweep
    (-88.0,  38.7, 35.8, 9.25, 8.75, 9.5, 1.2,  0.2),   # Sculpted radial thenar fullness (total X <= 75.5 mm!)
    (-100.0, 38.4, 36.6, 9.25, 8.35, 9.5, 1.3, -0.4),   # Subtle anatomical palmar cup + lower thenar pod backing
    (-112.0, 37.2, 36.6, 9.25, 8.35, 9.0, 1.3, -0.4),   # Mid-metacarpal palm fullness
    (-124.0, 36.8, 36.6, 9.15, 8.75, 8.5, 1.2,  0.2),   # Dorsal knuckle-tile seam zone
    (-136.0, 36.0, 35.4, 8.95, 8.75, 8.5, 1.0,  0.2),   # Arched MCP knuckle hood
    (-146.0, 34.8, 33.8, 8.85, 8.65, 8.5, 0.8,  0.0),   # Distal knuckle arch crest
]

# Knuckle tile & cover seam planes (world Y)
TILE_SEAM_Y = -119.0        # Clean straight dorsal seam across all 4 knuckle tiles
TILE_SCREW_Y = -123.5       # Straight dorsal row of 8x M2.5 button-head screws
TILE_SHELF_Y_MIN = -127.0   # Distal end of chassis mounting shelf beneath tiles
COVER_Y_MAX = -60.5         # Continuous heel cover (deletes ugly v5 flat wrist step!)
COVER_Y_MIN = -126.5        # Distal palmar brow meeting knuckle cheeks cleanly

# 6x cover screws hidden completely underneath the 3 matte-black TPU 95A palmar pads!
COVER_M25_PTS = [
    (X0 - 22.0, -77.5), (X0 + 18.0, -77.5),
    (X0 - 23.0, -98.0), (X0 + 14.5, -95.5),
    (X0 - 18.5, -117.0), (X0 + 18.5, -117.0),
]

# 2x dorsal M2.5 screws securing the integrated radial thenar pod into palm_chassis
POD_M25_PTS = [
    (X0 + 28.0, -82.5),
    (X0 + 28.0, -94.5),
]


def pebble_y(y, hw_r, hw_u, zd, zp, cap, cr_d, cr_p, cx=X0, cz=Z0, n=72, zp_add=0.0):
    """G1 pebble-slab cross-section: elliptical rounded side caps + crowned dorsal/palmar flats."""
    zp_eff = zp + zp_add
    xr, xu = hw_r - cap, -(hw_u - cap)
    ap, ad = zp_eff - cr_p, zd - cr_d

    def flat(x, a, cr):
        u = (2.0 * x - (xr + xu)) / max(xr - xu, 1e-6)
        return a + cr * (1.0 - u * u) ** 2

    q = [(xr + cap * math.cos(t), ap * math.sin(t)) for t in np.linspace(0.0, math.pi * 0.5, 24)]
    q += [(x, flat(x, ap, cr_p)) for x in np.linspace(xr, xu, 48)[1:-1]]
    q += [(xu + cap * math.cos(t), ap * math.sin(t)) for t in np.linspace(math.pi * 0.5, math.pi, 24)]
    q += [(xu + cap * math.cos(t), ad * math.sin(t)) for t in np.linspace(math.pi, math.pi * 1.5, 24)][1:]
    q += [(x, -flat(x, ad, cr_d)) for x in np.linspace(xu, xr, 48)[1:-1]]
    q += [(xr + cap * math.cos(t), ad * math.sin(t)) for t in np.linspace(math.pi * 1.5, math.pi * 2.0, 24)][:-1]

    arr = np.array(q + q[:1], dtype=np.float64)
    sl = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(arr, axis=0), axis=1))])
    t = np.linspace(0.0, sl[-1], n + 1)[:-1]
    return [(float(cx + np.interp(v, sl, arr[:, 0])), float(y), float(cz + np.interp(v, sl, arr[:, 1]))) for v in t]


def loft_pebble_y(d, stations, name, cx=X0, cz=Z0, y_shift=0.0, n=64, zp_add=0.0):
    """Loft a list of PALM_PEBBLE stations into a smooth G1 solid body with explicit apex pick-points."""
    sks = []
    picks = []
    for idx, (y, hw_r, hw_u, zd, zp, cap, cr_d, cr_p) in enumerate(stations):
        y_loc = y + y_shift
        pts = pebble_y(y_loc, hw_r, hw_u, zd, zp, cap, cr_d, cr_p, cx=cx, cz=cz, n=n, zp_add=zp_add)
        sks.append(ysk(d, y_loc, f"{name}_S{idx}", lambda s, p=pts: s.spline(p, closed=True)))
        picks.append(pts[0])
    v0 = vol(d)
    fm = d.FeatureManager
    d.ClearSelection2(True)
    for k, (px, py, pz) in zip(sks, picks):
        ok = d.Extension.SelectByID2(k.Name, "SKETCH", px * 1e-3, py * 1e-3, pz * 1e-3, True, 1, H.NUL, 0)
        if not ok:
            k.Select2(True, 1)
    f = fm.InsertProtrusionBlend2(False, True, False, 1.0, 0, 0, 1.0, 1.0, True, True, False, 0, 0, 0, True, True, True, 0)
    if f is not None:
        f.Name = name
        d.ForceRebuild3(False)
        dv = vol(d) - v0
        if dv > 0.5:
            log(f"  {name}: lofted +{dv:.0f} mm3")
            return f
        d.EditUndo2(1)
        d.ForceRebuild3(False)
    return loft_boss(d, sks, name)


def hull2(s, x: float, c0: tuple[float, float], r0: float, c1: tuple[float, float], r1: float):
    """Exact G1 tangent hull of two circles centered at c0=(y0,z0) and c1=(y1,z1) on X-plane x."""
    (y0, z0), (y1, z1) = c0, c1
    L = math.hypot(y1 - y0, z1 - z0)
    u = ((y1 - y0) / L, (z1 - z0) / L)
    p = (-u[1], u[0])
    sa = max(-0.99, min(0.99, (r0 - r1) / L))
    ca = math.sqrt(1.0 - sa * sa)
    n1 = (sa * u[0] + ca * p[0], sa * u[1] + ca * p[1])
    n2 = (sa * u[0] - ca * p[0], sa * u[1] - ca * p[1])

    def pt(c, r, nv):
        return (x, c[0] + r * nv[0], c[1] + r * nv[1])

    a0, a1 = pt(c0, r0, n1), pt(c1, r1, n1)
    b0, b1 = pt(c0, r0, n2), pt(c1, r1, n2)
    m1 = (x, y1 + r1 * u[0], z1 + r1 * u[1])
    m0 = (x, y0 - r0 * u[0], z0 - r0 * u[1])
    s.line(a0, a1)
    s.arc3(a1, m1, b1)
    s.line(b1, b0)
    s.arc3(b0, m0, a0)


def draw_shoulder_cut(s, x: float, r_joint: float, clr: float = 0.45, pal_extra: float = 0.25):
    """Concentric circular dorsal arc (R + clr) + palmar clearance bevel around proximal joint (0, 0)."""
    rc = r_joint + clr
    y_pal = -(r_joint + clr + pal_extra)
    y_far = r_joint + 6.0
    z_top = -(r_joint + 4.0)
    z_bot = r_joint + 4.0
    p0 = (x, y_far, z_top)
    p1 = (x, 0.0, z_top)
    p2 = (x, 0.0, -rc)
    pm = (x, -rc * 0.70710678, -rc * 0.70710678)
    p3 = (x, -rc, 0.0)
    p4 = (x, y_pal, z_bot)
    p5 = (x, y_far, z_bot)
    s.line(p0, p1)
    s.line(p1, p2)
    s.arc3(p2, pm, p3)
    s.line(p3, p4)
    s.line(p4, p5)
    s.line(p5, p0)


def draw_fork_cut(s, x: float, y_c: float, r_joint: float, clr: float = 0.45, pal_extra: float = 0.25):
    """Concentric circular dorsal arc (R + clr) + palmar clearance bevel around distal joint (y_c, 0)."""
    rc = r_joint + clr
    y_pal = y_c + r_joint + clr + pal_extra
    y_far = y_c - r_joint - 6.0
    z_top = -(r_joint + 4.0)
    z_bot = r_joint + 4.0
    p0 = (x, y_far, z_top)
    p1 = (x, y_c, z_top)
    p2 = (x, y_c, -rc)
    pm = (x, y_c + rc * 0.70710678, -rc * 0.70710678)
    p3 = (x, y_c + rc, 0.0)
    p4 = (x, y_pal, z_bot)
    p5 = (x, y_far, z_bot)
    s.line(p0, p1)
    s.line(p1, p2)
    s.arc3(p2, pm, p3)
    s.line(p3, p4)
    s.line(p4, p5)
    s.line(p5, p0)


def finger_stack(fname: str) -> dict:
    """Return exact symmetric X-stack and fillet parameters for a given finger."""
    f = H5.FINGERS[fname]
    w_prox = f["w"]
    if fname == "pinky":
        return dict(
            w_prox=w_prox, w_mid=12.8, w_dist=12.4,
            tang_half=2.6, fork_half=3.9,
            r_fil_prox=3.6, r_fil_mid=3.4, r_fil_dist=2.8,
            tip_seam_y=-(f["r_dip"] + 1.0),
        )
    return dict(
        w_prox=w_prox, w_mid=w_prox - 0.4, w_dist=w_prox - 0.8,
        tang_half=2.8, fork_half=4.2,
        r_fil_prox=4.2, r_fil_mid=4.0, r_fil_dist=3.2,
        tip_seam_y=-(f["r_dip"] + 1.2),
    )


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


# ---------------------------------------------------------------------------------------------------- palmar pad outlines
def _pad_thenar_pts(z: float):
    """Asymmetric diagonal sweeping North Star thenar eminence pad hugging thumb mound & life-line crease."""
    return [
        (X0 + 12.5,  -71.0, z),
        (X0 + 22.5,  -72.5, z),
        (X0 + 26.8,  -79.5, z),
        (X0 + 25.2,  -87.0, z),
        (X0 + 20.5,  -95.5, z),
        (X0 + 17.0, -103.5, z),
        (X0 +  8.5, -101.0, z),
        (X0 +  3.5,  -90.5, z),
        (X0 +  5.5,  -78.5, z),
    ]


def _pad_hypothenar_pts(z: float):
    """Slim vertical outer ulnar blade hugging pinky-side palm contour (asymmetric human palm anatomy)."""
    return [
        (X0 - 25.5,  -70.8, z),
        (X0 - 15.0,  -72.5, z),
        (X0 - 11.5,  -83.5, z),
        (X0 - 12.5,  -96.0, z),
        (X0 - 17.0, -104.5, z),
        (X0 - 27.0, -104.0, z),
        (X0 - 31.8,  -95.0, z),
        (X0 - 31.8,  -82.0, z),
        (X0 - 29.2,  -73.5, z),
    ]


def _pad_distal_pts(z: float):
    """Full-width smooth single-arch North Star distal knuckle pad (tucked cleanly past lower thenar cove)."""
    return [
        (X0 - 32.5, -112.0, z),
        (X0 - 16.5, -110.5, z),
        (X0 +  0.0, -110.2, z),
        (X0 + 16.0, -111.2, z),
        (X0 + 27.5, -113.8, z),
        (X0 + 32.5, -118.8, z),
        (X0 + 28.0, -124.2, z),
        (X0 + 10.0, -125.2, z),
        (X0 - 10.0, -125.2, z),
        (X0 - 28.0, -124.0, z),
        (X0 - 33.4, -118.5, z),
    ]


def _inset_closed_pts(pts, inset_mm: float):
    cx_p = sum(p[0] for p in pts) / len(pts)
    cy_p = sum(p[1] for p in pts) / len(pts)
    out = []
    for px, py, pz in pts:
        vx, vy = px - cx_p, py - cy_p
        L = max(math.hypot(vx, vy), 1e-6)
        out.append((px - inset_mm * vx / L, py - inset_mm * vy / L, pz))
    return out


def _cut_outside_spline(d, pts, z_plane, depth, direction, name, big=120.0):
    """Trim everything OUTSIDE the given closed spline on plane z_plane."""
    def draw(s):
        s.poly([
            (X0 - big, -170.0, z_plane),
            (X0 + big, -170.0, z_plane),
            (X0 + big,  -40.0, z_plane),
            (X0 - big,  -40.0, z_plane),
        ])
        s.spline(pts, closed=True)
    extrude(d, zsk(d, z_plane, name, draw), name, depth, direction, cut=True)


# ---------------------------------------------------------------------------------------------------- palm & thumb pod
def build_palm_chassis():
    """G1 pebble-slab North Star palm chassis with flush wrist root, recessed tile shelf, and integrated thenar cove."""
    name = "hand_palm_chassis_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]

    # 1. Master pebble palm loft, trimmed distally at TILE_SHELF_Y_MIN (-127.0)
    loft_pebble_y(d, PALM_PEBBLE, "PALM_SHELL", cx=X0, cz=Z0, n=64)
    cut_half_space(d, "Y", TILE_SHELF_Y_MIN, +1, "TRIM_DIST_SHELF")

    # 2. Cut dorsal knuckle-tile recess (Y <= TILE_SEAM_Y = -119.0, Z <= -3.25) -> chassis shelf is Z in [-3.25, +2.45]!
    extrude(d, zsk(d, -3.25, "TILE_DORSAL_RECESS",
                   lambda s: s.poly([
                       (X0 - 45.0, TILE_SEAM_Y, -3.25),
                       (X0 + 45.0, TILE_SEAM_Y, -3.25),
                       (X0 + 45.0, -145.0,      -3.25),
                       (X0 - 45.0, -145.0,      -3.25),
                   ])),
            "TILE_DORSAL_RECESS", 12.0, NZ, cut=True)

    # 3. Cut palmar cover recess (Z >= +2.50, Y <= COVER_Y_MAX = -60.5 -> virtually continuous heel!)
    #    Wait: keep full-thickness wrist insert bosses around X0+-21, Y in [-66.5, -58.5] so all 4x M3 wrist inserts stay 100% solid!
    extrude(d, zsk(d, 2.50, "COVER_RECESS",
                   lambda s: s.poly([
                       (X0 - 45.0, -67.5,  2.50),
                       (X0 + 45.0, -67.5,  2.50),
                       (X0 + 45.0, -145.0, 2.50),
                       (X0 - 45.0, -145.0, 2.50),
                   ])),
            "COVER_RECESS", 12.0, Z, cut=True)
    # Also cut thin skin pocket over wrist heel (Y in [-67.5, -60.5], Z >= +7.6) so palm_cover wraps seamlessly to Y=-60.5!
    extrude(d, zsk(d, 7.60, "HEEL_SKIN_STEP",
                   lambda s: s.poly([
                       (X0 - 45.0, COVER_Y_MAX, 7.60),
                       (X0 + 45.0, COVER_Y_MAX, 7.60),
                       (X0 + 45.0, -68.0,       7.60),
                       (X0 - 45.0, -68.0,       7.60),
                   ])),
            "HEEL_SKIN_STEP", 6.0, Z, cut=True)

    # 4. Integrated radial thenar pod pocket (X >= X0 + 25.0, Y in [-97.6, -77.0], Z <= -3.25)
    extrude(d, xsk(d, X0 + 25.0, "POD_RECESS_DORSAL",
                   lambda s: s.poly([
                       (X0 + 25.0, -77.0, -12.0),
                       (X0 + 25.0, -97.6, -12.0),
                       (X0 + 25.0, -97.6,  -3.25),
                       (X0 + 25.0, -77.0,  -3.25),
                   ])),
            "POD_RECESS_DORSAL", 20.0, X, cut=True)
    extrude(d, xsk(d, X0 + 31.2, "POD_RECESS_OUTER",
                   lambda s: s.poly([
                       (X0 + 31.2, -77.0, -12.0),
                       (X0 + 31.2, -97.6, -12.0),
                       (X0 + 31.2, -97.6,  12.0),
                       (X0 + 31.2, -77.0,  12.0),
                   ])),
            "POD_RECESS_OUTER", 16.0, X, cut=True)

    # 5. Circular concentric thenar hub/arm cove (R=7.8 mm around cmc_xyz, Y in [-112.5, -97.2])
    extrude(d, ysk(d, -97.2, "THENAR_HUB_CLR",
                   lambda s: s.circle((cx, -97.2, cz), 7.8)),
            "THENAR_HUB_CLR", 15.5, NY, cut=True)

    # 6. Continuous internal motor-free Bowden routing bay (Z in [-1.5, +2.5], Y in [-119.0, -68.0])
    extrude(d, zsk(d, 3.0, "BOWDEN_BAY",
                   lambda s: s.rpoly([
                       (X0 - 18.0,  -68.0, 3.0),
                       (X0 + 18.0,  -68.0, 3.0),
                       (X0 + 24.5,  -95.0, 3.0),
                       (X0 + 30.0, -110.0, 3.0),
                       (X0 + 30.0, -119.5, 3.0),
                       (X0 - 30.0, -119.5, 3.0),
                       (X0 - 30.0, -108.0, 3.0),
                   ], [4.0] * 7)),
            "BOWDEN_BAY", 4.5, NZ, cut=True)

    # 7. 6x solid cover-insert bosses (Z = -3.20..+2.50 -> 5.7 mm deep, 0.05 mm clear of dorsal tile recess!) + M2.5 bores
    extrude(d, zsk(d, -3.20, "COVER_BOSSES",
                   lambda s: [s.circle((px, py, -3.20), 3.6) for px, py in COVER_M25_PTS]),
            "COVER_BOSSES", 5.7, Z)
    extrude(d, zsk(d, 3.0, "COVER_M25_INS",
                   lambda s: [s.circle((px, py, 3.0), 1.8) for px, py in COVER_M25_PTS]),
            "COVER_M25_INS", 5.8, NZ, cut=True)

    # 8. Wrist root interface at Y = -58.5: centered Ø9.5 mm Bowden entry + 4x M3 Ruthex inserts
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_BOWDEN_IN",
                   lambda s: s.circle((X0, Y_ROOT + 0.5, 0.0), 4.75)),
            "WRIST_BOWDEN_IN", 14.0, NY, cut=True)
    extrude(d, ysk(d, Y_ROOT + 0.5, "WRIST_M3_INS",
                   lambda s: [s.circle((X0 + dx, Y_ROOT + 0.5, dz), 2.1)
                              for dx in (-21.0, 21.0) for dz in (-4.5, 4.5)]),
            "WRIST_M3_INS", 7.0, NY, cut=True)

    # 9. 8x dorsal M2.5 Ruthex inserts for the 4 knuckle tiles (at Y = -123.5, fx +- 3.8) + 4x PTFE tunnels at Z=+1.0
    for fname in ("index", "middle", "ring", "pinky"):
        fx = H5.FINGERS[fname]["x"]
        extrude(d, zsk(d, -3.5, f"TILE_INS_{fname}",
                       lambda s_, x=fx: [s_.circle((x - 3.8, TILE_SCREW_Y, -3.5), 1.8),
                                         s_.circle((x + 3.8, TILE_SCREW_Y, -3.5), 1.8)]),
                f"TILE_INS_{fname}", 4.5, Z, cut=True)
        extrude(d, ysk(d, -118.0, f"PTFE_CH_{fname}",
                       lambda s_, x=fx: s_.circle((x, -118.0, 1.0), R_PTFE)),
                f"PTFE_CH_{fname}", 10.5, NY, cut=True)

    # 10. 2x dorsal M2.5 Ruthex inserts for the thenar pod + centered thumb Bowden channel at Y=-88.5 (6 mm clear of both inserts!)
    extrude(d, zsk(d, -3.5, "POD_M25_INS",
                   lambda s: [s.circle((px, py, -3.5), 1.8) for px, py in POD_M25_PTS]),
            "POD_M25_INS", 4.5, Z, cut=True)
    extrude(d, xsk(d, X0 + 21.0, "THUMB_BOWDEN_CH",
                   lambda s: s.circle((X0 + 21.0, -88.5, -0.5), 1.8)),
            "THUMB_BOWDEN_CH", 12.0, X, cut=True)

    # 11. Subtle R0.5 split-plane reveal fillet + R0.8 root edge blend
    fillet(d, edges_where(d, lambda p: abs(p[1] - Y_ROOT) < 0.15), [0.8, 0.5], "ROOT_FIL")
    fillet(d, edges_where(d, lambda p: abs(p[2] - 2.50) < 0.15 and p[1] < -68.0), [0.5, 0.3], "SPLIT_FIL")

    return finish_part(d, name, "North Star v7 G1 pebble palm chassis (flush wrist root, tile shelf, thenar cove)")


def build_palm_cover():
    """G1 pebble palmar cover with 3 real 1.2 mm flat-floor TPU pad pockets and hidden screw counterbores."""
    name = "hand_palm_cover_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]

    loft_pebble_y(d, PALM_PEBBLE, "COVER_LOFT", cx=X0, cz=Z0, n=64)
    cut_half_space(d, "Z", 2.55, +1, "SPLIT_DORSAL")
    cut_half_space(d, "Y", COVER_Y_MAX, -1, "TRIM_PROX")
    cut_half_space(d, "Y", COVER_Y_MIN, +1, "TRIM_DIST")

    # Step underneath heel (Y in [-67.7, -60.5], Z <= 7.65) -> 0.20 mm clear of chassis step at -67.5!
    extrude(d, zsk(d, 2.0, "HEEL_LAP",
                   lambda s: s.poly([
                       (X0 - 45.0, -60.0, 2.0),
                       (X0 + 45.0, -60.0, 2.0),
                       (X0 + 45.0, -67.7, 2.0),
                       (X0 - 45.0, -67.7, 2.0),
                   ])),
            "HEEL_LAP", 5.65, Z, cut=True)

    # Match thenar pod radial boundary (X >= X0 + 31.3, Y in [-97.6, -77.0]) + circular concentric carrier cove (R=7.8 mm)!
    extrude(d, xsk(d, X0 + 31.3, "POD_COVER_STEP",
                   lambda s: s.poly([
                       (X0 + 31.3, -77.0,  0.0),
                       (X0 + 31.3, -97.6,  0.0),
                       (X0 + 31.3, -97.6, 14.0),
                       (X0 + 31.3, -77.0, 14.0),
                   ])),
            "POD_COVER_STEP", 16.0, X, cut=True)
    extrude(d, ysk(d, -97.2, "COVER_HUB_CLR",
                   lambda s: s.circle((cx, -97.2, cz), 7.8)),
            "COVER_HUB_CLR", 15.5, NY, cut=True)

    # 3 real 1.2 mm flat-floor organic spline TPU 95A pad pockets (floor at Z = 7.45)
    for pname, fn in (("PKT_THENAR", _pad_thenar_pts), ("PKT_HYPO", _pad_hypothenar_pts), ("PKT_DIST", _pad_distal_pts)):
        pts = fn(11.0)
        extrude(d, zsk(d, 11.0, pname, lambda s, p=pts: s.spline(p, closed=True)),
                pname, 3.55, NZ, cut=True)

    # 6x M2.5 screws recessed inside the pad pockets (deep Ø4.9 counterbores -> double as TPU pad peg sockets!)
    extrude(d, zsk(d, 2.0, "COVER_M25_CLR",
                   lambda s: [s.circle((px, py, 2.0), 1.4) for px, py in COVER_M25_PTS]),
            "COVER_M25_CLR", 10.0, Z, cut=True)
    extrude(d, zsk(d, 11.0, "COVER_M25_CB",
                   lambda s: [s.circle((px, py, 11.0), 2.45) for px, py in COVER_M25_PTS]),
            "COVER_M25_CB", 6.2, NZ, cut=True)

    fillet(d, edges_where(d, lambda p: abs(p[2] - 2.55) < 0.15 and p[1] < -68.0), [0.5, 0.3], "COV_SPLIT_FIL")

    return finish_part(d, name, "North Star v7 G1 pebble palmar cover (3 flat-floor TPU pad pockets, hidden screws)")


def build_palmar_pad(pad_key: str):
    """Real printable Matte-Black TPU 95A palmar grip pad standing 0.72 mm proud (<= 19.00 mm total palm Z)."""
    cfg = {
        "pad_thenar":     ("hand_pad_thenar_left",     _pad_thenar_pts,     [(X0 + 18.0, -77.5), (X0 + 14.5, -95.5)]),
        "pad_hypothenar": ("hand_pad_hypothenar_left", _pad_hypothenar_pts, [(X0 - 22.0, -77.5), (X0 - 23.0, -98.0)]),
        "pad_distal":     ("hand_pad_distal_left",     _pad_distal_pts,     [(X0 - 18.5, -117.0), (X0 + 18.5, -117.0)]),
    }
    name, pts_fn, pegs = cfg[pad_key]
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Loft outer surface +0.72 mm proud of master palm cover -> total hand Z <= 18.95 mm!
    loft_pebble_y(d, PALM_PEBBLE, "PAD_LOFT", cx=X0, cz=Z0, n=64, zp_add=0.72)
    cut_half_space(d, "Z", 7.50, +1, "PAD_BACK_FLAT")

    # Trim to inset organic spline planform (0.25 mm/side clearance inside cover pocket -> crisp dark reveal)
    pts_in = _inset_closed_pts(pts_fn(12.0), 0.25)
    _cut_outside_spline(d, pts_in, 12.0, 10.0, NZ, "PAD_TRIM")

    # Fillet top proud perimeter R0.30 (clean watertight tessellation across loft curvature!)
    fillet(d, edges_where(d, lambda p: p[2] > 7.65), [0.30, 0.25], "PAD_TOP_FIL")

    # 2x Ø4.7 x 2.2 mm press-in retention pegs seating into cover screw counterbores (Z = 5.30..7.50)
    extrude(d, zsk(d, 7.50, "PAD_PEGS",
                   lambda s: [s.circle((px, py, 7.50), 2.35) for px, py in pegs]),
            "PAD_PEGS", 2.2, NZ)

    return finish_part(d, name, f"North Star v7 Matte-Black TPU 95A palmar grip pad ({pad_key}, organic spline)")


def build_thenar_pod():
    """Integrated radial thenar pod sliced from master pebble loft around cmc_xyz=(X0+34.5,-92,+4.5) inside 19 mm."""
    name = "hand_thenar_pod_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    cx, cy, cz = H5.THUMB["cmc_xyz"]

    # 1. Start from the exact master pebble palm loft so exterior is 100% flush with palm chassis & cover!
    loft_pebble_y(d, PALM_PEBBLE, "POD_LOFT", cx=X0, cz=Z0, n=64)
    cut_half_space(d, "Y", -77.2, -1, "POD_TRIM_PROX")
    cut_half_space(d, "Y", -97.5, +1, "POD_TRIM_DIST")
    cut_half_space(d, "X", X0 + 25.15, +1, "POD_TRIM_IN")

    # 2. Cut out space occupied by chassis mounting shelf (X in [25.0, 31.3], Z >= -3.35 -> 0.10 mm clear of -3.25!)
    extrude(d, xsk(d, X0 + 24.5, "POD_SHELF_CLR",
                   lambda s: s.poly([
                       (X0 + 24.5, -76.0, -3.35),
                       (X0 + 24.5, -99.0, -3.35),
                       (X0 + 24.5, -99.0,  14.0),
                       (X0 + 24.5, -76.0,  14.0),
                   ])),
            "POD_SHELF_CLR", 6.85, X, cut=True)

    # 3. Coaxial world-Y MR52ZZ turret shaft bore + top/bottom bearing seats at (cx, cy, cz)
    extrude(d, ysk(d, -99.0, "POD_SHAFT_CLR",
                   lambda s: s.circle((cx, -99.0, cz), R_PIN2_CLR)),
            "POD_SHAFT_CLR", 24.0, Y, cut=True)
    rev_y(d, "POD_BRG_TOP", [(0.0, -82.0), (R_MR52, -82.0), (R_MR52, -77.0), (0.0, -77.0)], cx=cx, cz=cz, cut=True)
    rev_y(d, "POD_BRG_BOT", [(0.0, -98.0), (R_MR52, -98.0), (R_MR52, -94.8), (0.0, -94.8)], cx=cx, cz=cz, cut=True)

    # 4. 2x dorsal M2.5 flush counterbored screws at POD_M25_PTS into palm_chassis shelf
    extrude(d, zsk(d, -11.0, "POD_M25_CLR",
                   lambda s: [s.circle((px, py, -11.0), 1.4) for px, py in POD_M25_PTS]),
            "POD_M25_CLR", 9.0, Z, cut=True)
    extrude(d, zsk(d, -11.0, "POD_M25_CB",
                   lambda s: [s.circle((px, py, -11.0), 2.5) for px, py in POD_M25_PTS]),
            "POD_M25_CB", 5.4, Z, cut=True)  # floor at Z = -5.6 -> 2.25 mm solid seat above -3.35!

    # 5. Distal thumb Bowden exit channel routed cleanly out of pod distal face at (X0+32.8, -97.5, -2.0)
    extrude(d, ysk(d, -91.0, "POD_BOWDEN_OUT",
                   lambda s: s.circle((X0 + 32.8, -91.0, -2.0), 1.6)),
            "POD_BOWDEN_OUT", 8.0, NY, cut=True)

    return finish_part(d, name, "North Star v7 integrated radial thenar pod (lower CMC, inside 19 mm pebble loft)")


def build_thumb_cmc_carrier():
    """Stout moving thumb CMC carrier in turret frame (origin = cmc_xyz, rotated by rot_y(-(opp+bias)))."""
    name = "hand_thumb_cmc_carrier_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    ox, oy, oz = H5.THUMB["carrier_off"]    # (10.0, -14.5, 1.8)
    ux, uy, uz = H5.thumb_flex_axis_in_carrier()

    # 1. Turret shaft hub cleanly below pod bottom (Y_world=-97.5 -> Y_loc=-5.5 -> hub Y in [-15.8, -6.0])
    rev_y(d, "CARRIER_HUB", [
        (R_PIN2_FIT, -15.8),
        (3.8,        -15.8),
        (3.8,         -6.0),
        (R_PIN2_FIT,  -6.0),
    ], cx=0.0, cz=0.0, radii=[0.2, 0.7, 0.7, 0.2])

    # 2. Stout Ø5.2 mm 3D-swept structural arm connecting hub to flexion boss
    sweep_cyl_3d(d, (0.0, -12.5, 0.0), (ox, oy, oz), 5.2, "CARRIER_ARM", cut=False)

    # 3. Stout Ø7.8 x 6.4 mm 3D-swept flexion tang centered at (ox, oy, oz) along exact u_flex
    half_w = 3.2
    p_a = (ox - half_w * ux, oy - half_w * uy, oz - half_w * uz)
    p_b = (ox + half_w * ux, oy + half_w * uy, oz + half_w * uz)
    sweep_cyl_3d(d, p_a, p_b, 7.8, "CARRIER_FLEX_BOSS", cut=False)

    # 4. Exact Ø2.06 mm 3D-swept flexion pin bore along u_flex (0.000 deg discrepancy)
    c_a = (ox - 6.0 * ux, oy - 6.0 * uy, oz - 6.0 * uz)
    c_b = (ox + 6.0 * ux, oy + 6.0 * uy, oz + 6.0 * uz)
    sweep_cyl_3d(d, c_a, c_b, 2.0 * R_PIN2_FIT, "CARRIER_FLEX_BORE", cut=True)

    # 5. Re-clear turret Y shaft bore cleanly through full hub [-15.8, -6.0]
    extrude(d, ysk(d, -16.2, "CARRIER_Y_PIN",
                   lambda s: s.circle((0.0, -16.2, 0.0), R_PIN2_FIT)),
            "CARRIER_Y_PIN", 11.0, Y, cut=True)

    return finish_part(d, name, "North Star v7 stout 2-DOF thumb CMC carrier (exact 3D-swept flexion bore)")


# ---------------------------------------------------------------------------------------------------- dorsal knuckle tiles
def build_mcp_clevis(fname: str):
    """Flush dorsal knuckle tile sliced from master pebble palm loft + concentric R_mcp MCP fork cheeks (origin = MCP)."""
    f = H5.FINGERS[fname]
    st = finger_stack(fname)
    p4 = H5.finger_4bar_params(fname)
    tag, fx, fy = f["part_tag"], f["x"], f["y_mcp"]
    R_mcp = f["r_mcp"]
    W = st["w_prox"]
    fork_half = st["fork_half"]
    name = f"hand_mcp_clevis_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Local coordinates of world seam planes
    y_seam_loc = TILE_SEAM_Y - fy       # +20.0 (index), +23.0 (middle), +20.0 (ring), +14.0 (pinky)
    y_screw_loc = TILE_SCREW_Y - fy     # +15.5 (index), +18.5 (middle), +15.5 (ring), +9.5 (pinky)
    y_shelf_loc = TILE_SHELF_Y_MIN - fy # +12.0 (index), +15.0 (middle), +12.0 (ring), +6.0 (pinky)

    # 1. Start with the distal stations of the exact master pebble palm loft shifted into local MCP coordinates!
    #    Extend smoothly to Y=-150 so the longest middle MCP (-142 - 6.5 = -148.5) has full cheek depth!
    tile_stations = [s_row for s_row in PALM_PEBBLE if s_row[0] <= -110.0] + [
        (-150.0, 34.4, 33.4, 8.80, 8.60, 8.5, 0.7, 0.0),
    ]
    loft_pebble_y(d, tile_stations, "TILE_PALM_LOFT", cx=X0 - fx, cz=Z0, y_shift=-fy, n=64)

    # 2. Trim to tile's exact bounding box (0.3 mm inter-tile seam; index/pinky keep outer rounded palm edge!)
    cut_half_space(d, "Y", y_seam_loc - 0.15, -1, "TILE_PROX_SEAM")
    if fname != "index":
        cut_half_space(d, "X", +9.10, -1, "TILE_SIDE_R")
    if fname != "pinky":
        cut_half_space(d, "X", -9.10, +1, "TILE_SIDE_L")

    # 3. Clear chassis mounting shelf underneath proximal half (Y >= y_shelf_loc - 0.15, Z >= -3.35)
    #    This leaves a 5.7 mm thick dorsal tile flange seating flat on Z = -3.35 (0.10 mm clear of chassis -3.25)!
    extrude(d, zsk(d, -3.35, "TILE_SHELF_CUT",
                   lambda s: s.poly([
                       (-15.0, y_seam_loc + 2.0,  -3.35),
                       (+15.0, y_seam_loc + 2.0,  -3.35),
                       (+15.0, y_shelf_loc - 0.15, -3.35),
                       (-15.0, y_shelf_loc - 0.15, -3.35),
                   ])),
            "TILE_SHELF_CUT", 14.0, Z, cut=True)

    # 4. Sculpt distal end beyond MCP (0,0) into concentric R_mcp cheeks + arched dorsal knuckle hood!
    #    4a. Cut everything distal of concentric R_mcp + 0.55 scallop in the dorsal hood (Z <= -R_mcp - 0.45)
    #        Actually: first trim the entire tile distally at y = -R_mcp - 0.05 (so nothing overhangs past MCP drum!)
    cut_half_space(d, "Y", -(R_mcp + 0.05), +1, "TILE_DIST_CAP")

    #    4b. Trim inter-finger webs slightly proximal of MCP so fingers have crisp separated knuckle bays:
    #        On |x| >= W/2 + 0.1, trim distal of y = +2.5 mm!
    for side, x0, xdir in (("L", -(W * 0.5 + 0.1), NX), ("R", +(W * 0.5 + 0.1), X)):
        extrude(d, xsk(d, x0, f"TILE_WEB_{side}",
                       lambda s_, x=x0: s_.poly([
                           (x, +2.5, -12.0),
                           (x, -(R_mcp + 2.0), -12.0),
                           (x, -(R_mcp + 2.0), +12.0),
                           (x, +2.5, +12.0),
                       ])),
                f"TILE_WEB_{side}", 12.0, xdir, cut=True)

    #    4c. Shape the two MCP fork cheeks (|x| in [fork_half, W/2]) into exact concentric R_mcp circular drums!
    #        Cut away corners outside the hull2((y_shelf_loc-0.2, 0), R_mcp, (0, 0), R_mcp) for Y <= y_shelf_loc - 0.15!
    #        Wait: keep the dorsal arched pebble hood intact above Z = -R_mcp - 0.45 for Y >= 0, and round the distal face cleanly!
    #        Specifically: cut outside a concentric R_mcp cylinder in the distal half (Y <= 0.0) across |x| <= W/2 + 0.2,
    #        AND cut palmar excess below Z = +R_mcp for Y <= y_shelf_loc - 0.15!
    extrude(d, zsk(d, R_mcp, "TILE_PALM_TRIM",
                   lambda s: s.poly([
                       (-15.0, y_shelf_loc - 0.15, R_mcp),
                       (+15.0, y_shelf_loc - 0.15, R_mcp),
                       (+15.0, -(R_mcp + 2.0),     R_mcp),
                       (-15.0, -(R_mcp + 2.0),     R_mcp),
                   ])),
            "TILE_PALM_TRIM", 6.0, Z, cut=True)
    # Round the distal end of the cheeks (Y <= 0) to exact R_mcp circle around (0, 0)!
    def _dist_round_cut(s):
        r = R_mcp
        s.line((-W * 0.5 - 0.5, 0.0, -12.0), (-W * 0.5 - 0.5, -r - 2.0, -12.0))
        s.line((-W * 0.5 - 0.5, -r - 2.0, -12.0), (-W * 0.5 - 0.5, -r - 2.0, +12.0))
        s.line((-W * 0.5 - 0.5, -r - 2.0, +12.0), (-W * 0.5 - 0.5, 0.0, +12.0))
        s.line((-W * 0.5 - 0.5, 0.0, +12.0), (-W * 0.5 - 0.5, 0.0, +r))
        s.arc3((-W * 0.5 - 0.5, 0.0, +r), (-W * 0.5 - 0.5, -r, 0.0), (-W * 0.5 - 0.5, 0.0, -r))
        s.line((-W * 0.5 - 0.5, 0.0, -r), (-W * 0.5 - 0.5, 0.0, -12.0))
    extrude(d, xsk(d, -W * 0.5 - 0.5, "TILE_CHEEK_ROUND", _dist_round_cut),
            "TILE_CHEEK_ROUND", W + 1.0, X, cut=True)

    #    4d. Cut the concentric MCP fork slot (|x| <= fork_half) around (0, 0) so prox central tongue + twin Link-1 eyes clear 0..90 deg!
    extrude(d, xsk(d, -fork_half, "TILE_MCP_FORK",
                   lambda s: draw_fork_cut(s, -fork_half, 0.0, R_mcp, clr=0.45, pal_extra=0.30)),
            "TILE_MCP_FORK", 2.0 * fork_half, X, cut=True)

    # 5. Through MCP pin bore (R_PIN2_FIT @ 0,0) + Pin A stub-dowel bores (R_PIN2_FIT @ cad_a_dy, cad_a_dz) in both cheeks
    extrude(d, xsk(d, -W * 0.5 - 1.0, "TILE_MCP_PIN",
                   lambda s: [s.circle((-W * 0.5 - 1.0, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-W * 0.5 - 1.0, p4["cad_a_dy"], p4["cad_a_dz"]), R_PIN2_FIT)]),
            "TILE_MCP_PIN", W + 2.0, X, cut=True)

    # 6. 2x flush dorsal M2.5 button-head screw bores + Ø5.0 mm counterbores at (x = +-3.8, y_screw_loc)
    #    Floor at Z = -5.20 -> 2.05 mm solid PET-GF15 seat above tile underside Z = -3.15 & 100% bearing on all 4 tiles!
    extrude(d, zsk(d, -11.5, "TILE_M25_CLR",
                   lambda s: [s.circle((-3.8, y_screw_loc, -11.5), 1.4),
                              s.circle((+3.8, y_screw_loc, -11.5), 1.4)]),
            "TILE_M25_CLR", 10.0, Z, cut=True)
    extrude(d, zsk(d, -11.5, "TILE_M25_CB",
                   lambda s: [s.circle((-3.8, y_screw_loc, -11.5), 2.5),
                              s.circle((+3.8, y_screw_loc, -11.5), 2.5)]),
            "TILE_M25_CB", 6.3, Z, cut=True)  # -11.5 + 6.3 = -5.20 floor!

    # 7. Centered Ø1.84 mm PTFE tendon pass-through at (x=0, Z=+1.0) from y_shelf_loc into MCP fork cavity
    if y_shelf_loc > R_mcp + 0.6:
        extrude(d, ysk(d, y_shelf_loc + 0.5, "TILE_PTFE",
                       lambda s: s.circle((0.0, y_shelf_loc + 0.5, 1.0), R_PTFE)),
                "TILE_PTFE", y_shelf_loc - (R_mcp - 1.0), NY, cut=True)

    # 8. Soft edge fillets on circular distal cheek arcs
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - W * 0.5) < 0.15 and p[1] < -0.5), [1.5, 1.0, 0.6], "CHEEK_FIL")

    return finish_part(d, name, f"North Star v7 flush dorsal knuckle tile ({fname} {tag}, concentric R{R_mcp} fork)")


# ---------------------------------------------------------------------------------------------------- sleek pill phalanges
def build_finger_prox(fname: str):
    """Sleek constant-section pill proximal phalanx: hull2 + side fillets + concentric drum joints + twin link tunnels."""
    f = H5.FINGERS[fname]
    st = finger_stack(fname)
    p4 = H5.finger_4bar_params(fname)
    tag, L1 = f["part_tag"], f["l1"]
    R_mcp, R_pip = f["r_mcp"], f["r_pip"]
    W, tang_half, fork_half, r_fil = st["w_prox"], st["tang_half"], st["fork_half"], st["r_fil_prox"]
    name = f"hand_finger_prox_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Exact two-circle tangent hull extruded full width, side-filleted IMMEDIATELY before any cuts!
    extrude(d, xsk(d, -W * 0.5, "PROX_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_mcp, (-L1, 0.0), R_pip)),
            "PROX_HULL", W, X)
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - W * 0.5) < 0.08), [r_fil, r_fil - 0.6, r_fil - 1.2], "PROX_SIDE_FIL")

    # 2. Concentric circular MCP shoulder sockets (|x| >= tang_half) -> constant 0.45 mm arc seam, zero skinny neck!
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"MCP_SH_{side}",
                       lambda s_, x=x0: draw_shoulder_cut(s_, x, R_mcp, clr=0.45, pal_extra=0.30)),
                f"MCP_SH_{side}", W * 0.5 - tang_half + 1.5, xdir, cut=True)

    # 3. Concentric circular PIP fork slot (|x| <= fork_half) -> zero dorsal window!
    extrude(d, xsk(d, -fork_half, "PIP_FORK",
                   lambda s: draw_fork_cut(s, -fork_half, -L1, R_pip, clr=0.45, pal_extra=0.30)),
            "PIP_FORK", 2.0 * fork_half, X, cut=True)

    # 4. Twin enclosed internal Link-1 side tunnels (|x| in [tang_half, fork_half], Z in [-4.2, +4.2])
    tun_w = fork_half - tang_half
    for side, x0 in (("L", -fork_half), ("R", tang_half)):
        extrude(d, xsk(d, x0, f"PROX_TUN_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -L1 * 0.5, 0.0), Y, Z, L1 + 1.0, 8.4), [1.5] * 4)),
                f"PROX_TUN_{side}", tun_w, X, cut=True)

    # 5. Centered 1.6 mm tendon groove down to R_DRUM = 5.0 mm on proximal/palmar face of MCP tongue
    r_dr = H5.R_DRUM_MM
    p_dr_d = (r_dr * math.cos(math.radians(-24.0)), r_dr * math.sin(math.radians(-24.0)))
    p_dr_m = (r_dr * math.cos(math.radians(+33.0)), r_dr * math.sin(math.radians(+33.0)))
    extrude(d, xsk(d, -0.8, "MCP_TENDON_GRV",
                   lambda s: (
                       s.line((-0.8, 0.0, r_dr), (-0.8, 0.0, R_mcp + 1.5)),
                       s.line((-0.8, 0.0, R_mcp + 1.5), (-0.8, R_mcp + 1.5, R_mcp + 1.5)),
                       s.line((-0.8, R_mcp + 1.5, R_mcp + 1.5), (-0.8, R_mcp + 1.5, p_dr_d[1])),
                       s.line((-0.8, R_mcp + 1.5, p_dr_d[1]), (-0.8, p_dr_d[0], p_dr_d[1])),
                       s.arc3((-0.8, p_dr_d[0], p_dr_d[1]), (-0.8, p_dr_m[0], p_dr_m[1]), (-0.8, 0.0, r_dr)),
                   )),
            "MCP_TENDON_GRV", 1.6, X, cut=True)

    # 6. 2x MR52ZZ bearing pockets in the MCP tongue faces + MCP clearance bore + PIP/Pin-C bores + Pin-B assembly port
    extrude(d, xsk(d, -tang_half - 0.1, "MCP_BRG_L",
                   lambda s: s.circle((-tang_half - 0.1, 0.0, 0.0), R_MR52)),
            "MCP_BRG_L", 2.55, X, cut=True)
    extrude(d, xsk(d, tang_half + 0.1, "MCP_BRG_R",
                   lambda s: s.circle((tang_half + 0.1, 0.0, 0.0), R_MR52)),
            "MCP_BRG_R", 2.55, NX, cut=True)
    extrude(d, xsk(d, -tang_half - 0.5, "PROX_MCP_CLR",
                   lambda s: s.circle((-tang_half - 0.5, 0.0, 0.0), R_PIN2_CLR)),
            "PROX_MCP_CLR", 2.0 * tang_half + 1.0, X, cut=True)

    cy, cz = p4["cad_c_y"], p4["cad_c_z"]
    extrude(d, xsk(d, -W * 0.5 - 1.0, "PROX_PIP_PINS",
                   lambda s: [s.circle((-W * 0.5 - 1.0, -L1, 0.0), R_PIN2_FIT),
                              s.circle((-W * 0.5 - 1.0, cy, cz), R_PIN2_FIT)]),
            "PROX_PIP_PINS", W + 2.0, X, cut=True)
    # Assembly port in +X PIP cheek to slide Pin B into mid tongue at 0 deg pose
    extrude(d, xsk(d, fork_half - 0.2, "PROX_PINB_PORT",
                   lambda s: s.circle((fork_half - 0.2, -L1 + p4["cad_b_y"], p4["cad_b_z"]), R_PIN2_PORT)),
            "PROX_PINB_PORT", W * 0.5 - fork_half + 1.5, X, cut=True)

    # Cosmetic Ø4.0 x 0.35 mm pin-head recesses on outer PIP cheeks
    extrude(d, xsk(d, -W * 0.5 - 0.1, "PIP_REC_L", lambda s: s.circle((-W * 0.5 - 0.1, -L1, 0.0), 2.0)),
            "PIP_REC_L", 0.45, X, cut=True)
    extrude(d, xsk(d, +W * 0.5 + 0.1, "PIP_REC_R", lambda s: s.circle((+W * 0.5 + 0.1, -L1, 0.0), 2.0)),
            "PIP_REC_R", 0.45, NX, cut=True)

    return finish_part(d, name, f"North Star v7 sleek pill {L1:.0f} mm prox phalanx (concentric drums, enclosed tunnels)")


def build_finger_mid(fname: str):
    """Sleek constant-section pill middle phalanx: hull2 + side fillets + concentric PIP/DIP joints + twin Link-2 tunnels."""
    f = H5.FINGERS[fname]
    st = finger_stack(fname)
    p4 = H5.finger_4bar_params(fname)
    tag, L2 = f["part_tag"], f["l2"]
    R_pip, R_dip = f["r_pip"], f["r_dip"]
    W, tang_half, fork_half, r_fil = st["w_mid"], st["tang_half"], st["fork_half"], st["r_fil_mid"]
    name = f"hand_finger_mid_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Exact two-circle tangent hull extruded W_mid, side-filleted IMMEDIATELY!
    extrude(d, xsk(d, -W * 0.5, "MID_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_pip, (-L2, 0.0), R_dip)),
            "MID_HULL", W, X)
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - W * 0.5) < 0.08), [r_fil, r_fil - 0.6, r_fil - 1.2], "MID_SIDE_FIL")

    # 2. Concentric circular PIP shoulder sockets (|x| >= tang_half)
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"PIP_SH_{side}",
                       lambda s_, x=x0: draw_shoulder_cut(s_, x, R_pip, clr=0.45, pal_extra=0.30)),
                f"PIP_SH_{side}", W * 0.5 - tang_half + 1.5, xdir, cut=True)

    # 3. Concentric circular DIP fork slot (|x| <= fork_half)
    extrude(d, xsk(d, -fork_half, "DIP_FORK",
                   lambda s: draw_fork_cut(s, -fork_half, -L2, R_dip, clr=0.45, pal_extra=0.30)),
            "DIP_FORK", 2.0 * fork_half, X, cut=True)

    # 4. Twin enclosed internal Link-2 side tunnels (|x| in [tang_half, fork_half], Z in [-4.0, +4.0])
    tun_w = fork_half - tang_half
    for side, x0 in (("L", -fork_half), ("R", tang_half)):
        extrude(d, xsk(d, x0, f"MID_TUN_{side}",
                       lambda s_, x=x0: s_.rpoly(rect_pts((x, -L2 * 0.5, 0.0), Y, Z, L2 + 1.0, 8.0), [1.4] * 4)),
                f"MID_TUN_{side}", tun_w, X, cut=True)

    # 5. Pin bores: PIP (0,0) + Pin B (cad_b_y, cad_b_z) through tongue, DIP (-L2,0) through cheeks, Pin D assembly port
    extrude(d, xsk(d, -tang_half - 0.5, "MID_TONGUE_PINS",
                   lambda s: [s.circle((-tang_half - 0.5, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-tang_half - 0.5, p4["cad_b_y"], p4["cad_b_z"]), R_PIN2_FIT)]),
            "MID_TONGUE_PINS", 2.0 * tang_half + 1.0, X, cut=True)
    extrude(d, xsk(d, -W * 0.5 - 1.0, "MID_DIP_PIN",
                   lambda s: s.circle((-W * 0.5 - 1.0, -L2, 0.0), R_PIN2_FIT)),
            "MID_DIP_PIN", W + 2.0, X, cut=True)
    extrude(d, xsk(d, fork_half - 0.2, "MID_PIND_PORT",
                   lambda s: s.circle((fork_half - 0.2, -L2 + p4["cad_d_y"], p4["cad_d_z"]), R_PIN2_PORT)),
            "MID_PIND_PORT", W * 0.5 - fork_half + 1.5, X, cut=True)

    # Cosmetic Ø3.8 x 0.35 mm pin-head recesses on outer DIP cheeks
    extrude(d, xsk(d, -W * 0.5 - 0.1, "DIP_REC_L", lambda s: s.circle((-W * 0.5 - 0.1, -L2, 0.0), 1.9)),
            "DIP_REC_L", 0.45, X, cut=True)
    extrude(d, xsk(d, +W * 0.5 + 0.1, "DIP_REC_R", lambda s: s.circle((+W * 0.5 + 0.1, -L2, 0.0), 1.9)),
            "DIP_REC_R", 0.45, NX, cut=True)

    return finish_part(d, name, f"North Star v7 sleek pill {L2:.0f} mm mid phalanx (concentric drums, enclosed tunnels)")


def _apply_dist_plan_taper(d, W: float, L3: float, taper_mm: float = 1.0, z_span: float = 18.0):
    """Gentle symmetric plan-view side taper from DIP (0) to fingertip (-L3) prior to side filleting."""
    for side, sgn in (("L", -1.0), ("R", +1.0)):
        x0 = sgn * W * 0.5
        x_tip = sgn * (W * 0.5 - taper_mm)
        x_out = sgn * (W * 0.5 + 4.0)
        extrude(d, zsk(d, -z_span * 0.5, f"TAPER_{side}",
                       lambda s_, a=x0, b=x_tip, c=x_out: s_.poly([
                           (a, 2.0, -z_span * 0.5),
                           (b, -L3 - 2.0, -z_span * 0.5),
                           (c, -L3 - 2.0, -z_span * 0.5),
                           (c, 2.0, -z_span * 0.5),
                       ])),
                f"TAPER_{side}", z_span, Z, cut=True)


def build_finger_dist(fname: str):
    """Sleek distal phalanx PET-GF15 core with concentric DIP shoulder + stepped peg for flush TPU 95A tip cap."""
    f = H5.FINGERS[fname]
    st = finger_stack(fname)
    p4 = H5.finger_4bar_params(fname)
    tag, L3 = f["part_tag"], f["l3"]
    R_dip, R_tip = f["r_dip"], f["r_tip"]
    W, tang_half, r_fil, y_seam = st["w_dist"], st["tang_half"], st["r_fil_dist"], st["tip_seam_y"]
    name = f"hand_finger_dist_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    y_tip_c = -(L3 - R_tip)
    # 1. Proximal DIP collar (full outer silhouette up to y_seam)
    extrude(d, xsk(d, -W * 0.5, "DIST_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_dip, (y_tip_c, 0.0), R_tip)),
            "DIST_HULL", W, X)
    _apply_dist_plan_taper(d, W, L3, taper_mm=1.5)
    fillet(d, edges_where(d, lambda p: abs(p[0]) > W * 0.5 - 1.8),
           [r_fil, r_fil - 0.5, r_fil - 1.0], "DIST_SIDE_FIL")
    cut_half_space(d, "Y", y_seam, +1, "DIST_SEAM_TRIM")

    # 2. Stepped distal PET-GF15 bone peg (inset radially/laterally) inside the TPU thimble cap!
    w_peg = W - 4.6
    r_peg_0 = R_dip - 1.7
    r_peg_1 = R_tip - 1.4
    extrude(d, xsk(d, -w_peg * 0.5, "DIST_PEG",
                   lambda s: hull2(s, -w_peg * 0.5, (y_seam + 1.0, 0.0), r_peg_0, (y_tip_c + 0.3, 0.0), r_peg_1)),
            "DIST_PEG", w_peg, X)
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - w_peg * 0.5) < 0.08 and p[1] < y_seam - 0.2),
           [1.6, 1.2, 0.8], "PEG_FIL")

    # 3. Concentric circular DIP shoulder sockets (|x| >= tang_half)
    for side, x0, xdir in (("L", -tang_half, NX), ("R", tang_half, X)):
        extrude(d, xsk(d, x0, f"DIP_SH_{side}",
                       lambda s_, x=x0: draw_shoulder_cut(s_, x, R_dip, clr=0.45, pal_extra=0.30)),
                f"DIP_SH_{side}", W * 0.5 - tang_half + 1.5, xdir, cut=True)

    # 4. DIP pin (0,0) + Pin D (cad_d_y, cad_d_z) through central tongue
    extrude(d, xsk(d, -tang_half - 0.5, "DIST_PINS",
                   lambda s: [s.circle((-tang_half - 0.5, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-tang_half - 0.5, p4["cad_d_y"], p4["cad_d_z"]), R_PIN2_FIT)]),
            "DIST_PINS", 2.0 * tang_half + 1.0, X, cut=True)

    return finish_part(d, name, f"North Star v7 distal phalanx core ({fname} {tag}, concentric DIP + TPU peg)")


def build_finger_tip_cap(fname: str):
    """Flush Matte-Black TPU 95A soft-touch fingertip thimble cap mating hand_finger_dist_{tag}."""
    f = H5.FINGERS[fname]
    st = finger_stack(fname)
    tag, L3 = f["part_tag"], f["l3"]
    R_dip, R_tip = f["r_dip"], f["r_tip"]
    W, r_fil, y_seam = st["w_dist"], st["r_fil_dist"], st["tip_seam_y"]
    name = f"hand_tip_cap_{tag}"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    y_tip_c = -(L3 - R_tip)
    # 1. Exact same outer fingertip hull + plan taper + side fillet so seam is 100% flush!
    extrude(d, xsk(d, -W * 0.5, "CAP_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_dip, (y_tip_c, 0.0), R_tip)),
            "CAP_HULL", W, X)
    _apply_dist_plan_taper(d, W, L3, taper_mm=1.5)
    fillet(d, edges_where(d, lambda p: abs(p[0]) > W * 0.5 - 1.8),
           [r_fil, r_fil - 0.5, r_fil - 1.0], "CAP_SIDE_FIL")
    cut_half_space(d, "Y", y_seam - 0.15, -1, "CAP_SEAM_TRIM")

    # 2. Internal cavity (0.20 mm clearance around PET-GF15 bone peg)
    w_cav = (W - 4.6) + 0.40
    r_cav_0 = (R_dip - 1.7) + 0.20
    r_cav_1 = (R_tip - 1.4) + 0.20
    extrude(d, xsk(d, -w_cav * 0.5, "CAP_CAVITY",
                   lambda s: hull2(s, -w_cav * 0.5, (y_seam + 1.0, 0.0), r_cav_0, (y_tip_c + 0.3, 0.0), r_cav_1)),
            "CAP_CAVITY", w_cav, X, cut=True)

    return finish_part(d, name, f"North Star v7 Matte-Black TPU 95A fingertip cap ({fname} {tag})")


# ---------------------------------------------------------------------------------------------------- sleek thumb phalanges
def build_thumb_prox():
    """Stout sleek pill 39 mm opposable thumb proximal phalanx: hull2 + side fillets + concentric CMC & IP forks."""
    name = "hand_thumb_prox"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L1, W = H5.THUMB["l_prox"], H5.THUMB["w"]
    R_cmc, R_ip = H5.THUMB["r_cmc"], H5.THUMB["r_ip"]

    extrude(d, xsk(d, -W * 0.5, "TPROX_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_cmc, (-L1, 0.0), R_ip)),
            "TPROX_HULL", W, X)
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - W * 0.5) < 0.08), [4.6, 4.0, 3.4], "TPROX_SIDE_FIL")

    # 1. Proximal CMC fork (9.2 mm wide -> fits 6.4 mm Ø7.8 carrier boss) + concentric rear-sector -X arm relief (r>=3.25)
    extrude(d, xsk(d, -4.6, "TCMC_FORK",
                   lambda s: s.rpoly(rect_pts((-4.6, -1.5, 0.0), Y, Z, 19.0, 19.0), [2.0] * 4)),
            "TCMC_FORK", 9.2, X, cut=True)
    H.arc_band_x(d, "TCMC_ARM_RELIEF", 3.25, 9.2, -125.0, 65.0, -4.5, -10.0, cut=True, cy=0.0, cz=0.0, n=36)
    # 2. Distal IP concentric fork (8.2 mm wide -> fits 7.6 mm thumb_dist tongue with 0.3 mm/side!)
    extrude(d, xsk(d, -4.1, "TIP_FORK",
                   lambda s: draw_fork_cut(s, -4.1, -L1, R_ip, clr=0.45, pal_extra=0.35)),
            "TIP_FORK", 8.2, X, cut=True)
    # 3. Enclosed internal tendon tunnel
    extrude(d, xsk(d, -2.0, "TPROX_TUN",
                   lambda s: s.rpoly(rect_pts((-2.0, -L1 * 0.5, 0.0), Y, Z, L1 - 4.0, 8.0), [1.6] * 4)),
            "TPROX_TUN", 4.0, X, cut=True)
    # 4. CMC + IP Ø2.06 pin bores
    extrude(d, xsk(d, -W * 0.5 - 1.0, "TPROX_PINS",
                   lambda s: [s.circle((-W * 0.5 - 1.0, 0.0, 0.0), R_PIN2_FIT),
                              s.circle((-W * 0.5 - 1.0, -L1, 0.0), R_PIN2_FIT)]),
            "TPROX_PINS", W + 2.0, X, cut=True)

    return finish_part(d, name, "North Star v7 stout 39 mm thumb prox (17.6x15.2 mm hull2 + concentric forks)")


def build_thumb_dist():
    """Stout sleek 33 mm thumb distal core with concentric IP shoulder + stepped peg for Matte-Black TPU thumb-tip cap."""
    name = "hand_thumb_dist"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L2, W = H5.THUMB["l_dist"], 16.8
    R_ip, R_tip = H5.THUMB["r_ip"], H5.THUMB["r_tip"]
    y_seam = -(R_ip + 1.5)
    y_tip_c = -(L2 - R_tip)

    extrude(d, xsk(d, -W * 0.5, "TDIST_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_ip, (y_tip_c, 0.0), R_tip)),
            "TDIST_HULL", W, X)
    _apply_dist_plan_taper(d, W, L2, taper_mm=1.6)
    fillet(d, edges_where(d, lambda p: abs(p[0]) > W * 0.5 - 1.9), [3.8, 3.2, 2.6], "TDIST_FIL")
    cut_half_space(d, "Y", y_seam, +1, "TDIST_SEAM")

    w_peg = W - 4.8
    extrude(d, xsk(d, -w_peg * 0.5, "TDIST_PEG",
                   lambda s: hull2(s, -w_peg * 0.5, (y_seam + 1.0, 0.0), R_ip - 1.7, (y_tip_c + 0.4, 0.0), R_tip - 1.5)),
            "TDIST_PEG", w_peg, X)
    fillet(d, edges_where(d, lambda p: abs(abs(p[0]) - w_peg * 0.5) < 0.08 and p[1] < y_seam - 0.2), [1.6, 1.0], "TPEG_FIL")

    for side, x0, xdir in (("L", -3.8, NX), ("R", 3.8, X)):
        extrude(d, xsk(d, x0, f"TIP_SH_{side}",
                       lambda s_, x=x0: draw_shoulder_cut(s_, x, R_ip, clr=0.45, pal_extra=0.35)),
                f"TIP_SH_{side}", W * 0.5 - 3.8 + 1.5, xdir, cut=True)
    extrude(d, xsk(d, -5.0, "TDIST_PIN", lambda s: s.circle((-5.0, 0.0, 0.0), R_PIN2_FIT)),
            "TDIST_PIN", 10.0, X, cut=True)

    return finish_part(d, name, "North Star v7 stout 33 mm thumb distal core (concentric IP + TPU peg)")


def build_thumb_tip_cap():
    """Flush Matte-Black TPU 95A soft-touch thumb-tip thimble cap."""
    name = "hand_thumb_tip_cap"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    L2, W = H5.THUMB["l_dist"], 16.8
    R_ip, R_tip = H5.THUMB["r_ip"], H5.THUMB["r_tip"]
    y_seam = -(R_ip + 1.5)
    y_tip_c = -(L2 - R_tip)

    extrude(d, xsk(d, -W * 0.5, "TCAP_HULL",
                   lambda s: hull2(s, -W * 0.5, (0.0, 0.0), R_ip, (y_tip_c, 0.0), R_tip)),
            "TCAP_HULL", W, X)
    _apply_dist_plan_taper(d, W, L2, taper_mm=1.6)
    fillet(d, edges_where(d, lambda p: abs(p[0]) > W * 0.5 - 1.9), [3.8, 3.2, 2.6], "TCAP_FIL")
    cut_half_space(d, "Y", y_seam - 0.15, -1, "TCAP_SEAM")

    w_cav = (W - 4.8) + 0.40
    extrude(d, xsk(d, -w_cav * 0.5, "TCAP_CAV",
                   lambda s: hull2(s, -w_cav * 0.5, (y_seam + 1.0, 0.0), R_ip - 1.5, (y_tip_c + 0.4, 0.0), R_tip - 1.3)),
            "TCAP_CAV", w_cav, X, cut=True)

    return finish_part(d, name, "North Star v7 Matte-Black TPU 95A thumb-tip cap (proportional 33 mm)")


JOBS = {
    "palm_chassis":   build_palm_chassis,
    "palm_cover":     build_palm_cover,
    "pad_thenar":     lambda: build_palmar_pad("pad_thenar"),
    "pad_hypothenar": lambda: build_palmar_pad("pad_hypothenar"),
    "pad_distal":     lambda: build_palmar_pad("pad_distal"),
    "thenar_pod":     build_thenar_pod,
    "thumb_carrier":  build_thumb_cmc_carrier,
    "mcp_index":      lambda: build_mcp_clevis("index"),
    "mcp_middle":     lambda: build_mcp_clevis("middle"),
    "mcp_ring":       lambda: build_mcp_clevis("ring"),
    "mcp_pinky":      lambda: build_mcp_clevis("pinky"),
    "index_prox":     lambda: build_finger_prox("index"),
    "index_mid":      lambda: build_finger_mid("index"),
    "index_dist":     lambda: build_finger_dist("index"),
    "index_tip_cap":  lambda: build_finger_tip_cap("index"),
    "middle_prox":    lambda: build_finger_prox("middle"),
    "middle_mid":     lambda: build_finger_mid("middle"),
    "middle_dist":    lambda: build_finger_dist("middle"),
    "middle_tip_cap": lambda: build_finger_tip_cap("middle"),
    "ring_prox":      lambda: build_finger_prox("ring"),
    "ring_mid":       lambda: build_finger_mid("ring"),
    "ring_dist":      lambda: build_finger_dist("ring"),
    "ring_tip_cap":   lambda: build_finger_tip_cap("ring"),
    "pinky_prox":     lambda: build_finger_prox("pinky"),
    "pinky_mid":      lambda: build_finger_mid("pinky"),
    "pinky_dist":     lambda: build_finger_dist("pinky"),
    "pinky_tip_cap":  lambda: build_finger_tip_cap("pinky"),
    "thumb_prox":     build_thumb_prox,
    "thumb_dist":     build_thumb_dist,
    "thumb_tip_cap":  build_thumb_tip_cap,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    vols = {}
    try:
        for k in sel:
            log(f"\n==== NORTH STAR HAND v7: {k} ====")
            vols[k] = round(JOBS[k](), 2)
        summary_path = HAND_WIP / "hand_5finger_vol_summary.json"
        if not sys.argv[1:]:
            existing = vols
        else:
            existing = json.loads(summary_path.read_text(encoding="utf8")) if summary_path.exists() else {}
            existing.update(vols)
        summary_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf8")
        log(f"\nALL NORTH STAR HAND v7 PARTS DONE: {vols}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

"""Build the sculpted North Star R01-D v10.1 outer torso shell (.SLDPRT + .STEP/.STL)
in `cad/shell/` matching `hardware/shell/README.md`, and assemble `cad/shell/shell_asm.SLDASM`
(10 modular single-body Bambu P2S-printable panels).

Key North Star R01-D v10.1 design features (Polymaker Fiberon PET-GF15 Dark Grey + Matte Black, 3.2 mm nominal wall):
  - Dark-Grey Upper Chest (`shell_chest_front`, `shell_chest_rear`, `Y = 226..476`, `<= 250 mm` Bambu P2S bed):
      * Front: broad edge-to-edge architectural twin chest plates + crisp vertical sternum channel flowing smoothly
        across the `Y = 476` yoke seam and down into the `Y = 274` parabolic lower arch (`R1.0` fillets, relieved
        `Z = +0.40 mm` side split, hidden lower-arch inner finger-pull relief); 100% screw-free, vent-free exterior;
        4× internal `Ø19 mm` standoff bosses with stepped striker sockets (`Ø12.5 × 2.3 mm` upper at `(±86, 374)`,
        `Ø13.2 × 2.3 mm` lower at `(±64, 320)`) capturing stock `Ø12 × 2 mm` CSK steel striker discs + inner
        `Ø10.5 × 3.1 mm` N52 magnet pockets (`Z = 82.5..85.6`, `0.50 mm` nominal / `0.40 mm` seated air gap).
      * Rear: sweeping Class-A shoulder-to-rib carapace (`Y = 254` parabolic rear arch, `Z = -0.40 mm` side split)
        with 3 parallel rear exhaust louvers per side (`1,416 mm²`) and 4× internal `Ø13 mm` standoff bosses with
        `R0.8` beveled `Ø6.6 mm` counterbores (`5.0 mm` clamp flange at `Z = -85.2..-80.2` for `M3×12` SHCS).
  - Seamless 1-Piece 360° Trapezius Yoke (`shell_shoulder_yoke`, `Y = 476.25..532.0`, `0.25 mm` `R0.6` V-beveled seam,
    flat `4.5 mm` bed-contact rim, 2-row rear exhaust louvers `692 mm²` -> `2,108 mm²` combined exhaust, flush
    `Y = 503.0` NECK_BOSS bolt deck, cylindrical `r = 35.95 mm` neck register).
  - Matte-Black Circular Neck Puck (`shell_neck_cap`, `Ø80 mm`, `Y = 526.8..544.0`, `r = 35.55 mm` concentric spigot,
    `3× Ø5.3 × 2.10 mm` N52 magnet pockets).
  - Keyed 2-Piece Split Bolted Shoulder Socket Collars (`shell_pitch_collar_{left,right}_{front,rear}`, 4 parts split
    at `Z = ±0.50 mm`, `r_in = 55.90 mm` clamp fit + twin `0°/180°` keyways on `torso_pitch_cup`, hidden inboard
    `8.0 mm` `M3×12` clamp ears with straight-through `Ø6.2` counterbores, rear umbilical arch `Y = 414..436`).
  - Straight V-Taper Matte-Black Waist (`shell_waist_front/rear`, `Y = 115..278`, relieved `Z = ±0.40 mm` split,
    `3.2 mm` wall) wrapping already-printed Rev 4 `torso_lower_truss`: `2×` `Ø19 mm` stepped magnetic front bosses
    (`Ø13.2 × 2.3` striker + `Ø10.5 × 3.1` magnet) + `2×` recessed rear M3 SHCS bosses at `(±64, 140, ±80)` +
    widened `46 × 28 mm` rear XT90S finger-access bezel.

All 10 panels are single-body (`bodies == 1`) and fit a Bambu P2S (256 mm^3) single-piece print bed.
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
CAD = REPO / 'cad'
SHELL_DIR = CAD / 'shell'
EXP_DIR = CAD / 'exports' / 'shell'
WIP = CAD / '_wip' / 'robot_asm'

sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(REPO / 'cad' / 'scripts' / 'torso'))
_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
_CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(_CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(_CAD_DADDY_SW))

import dims as D
import sw_asm_helpers as A

SHELL_T = 3.2     # 3.2 mm nominal cosmetic PET-GF15 shell wall (matches dims.py across all 10 panels)
ARMHOLE_R = 65.0  # Clean Ø130.0 mm armhole encapsulating the r=64.3 -> 68.0 Matte-Black shoulder collar with zero overlap!

# Polymaker Fiberon PET-GF15 colorway matching PR #109 North Star Left Arm
COLOR_DARK_GREY = (0.36, 0.37, 0.36)   # #4A4D52 (chest shells + 1-piece trapezius yoke)
COLOR_MATTE_BLACK = (0.15, 0.16, 0.17)  # #1E1E1E (waist, pitch collars, neck cap)


def _sculpted_half(y, rx, rz, z_sgn, n_exp=2.6, n_pts=32, z_back=0.0,
                   pec_amp=0.0, sternum_dip=0.0, pec_x=58.0, pec_w=44.0, sternum_w=34.0):
    """Smooth athletic male anatomical half-superellipse cross-section at height `y`.
    Broad pectoral Gaussian (`pec_w=44`) + soft natural sternum hollow (`sternum_w=34`) mimics
    the smooth muscular chest plates of `north_star_hero_3q.jpg` without any narrow vertical crease.
    """
    pts = []
    for k in range(n_pts + 1):
        ang = math.pi * (k / n_pts)  # 0 (+X) -> pi/2 (front/rear center) -> pi (-X)
        ca, sa = math.cos(ang), math.sin(ang)
        x = math.copysign(rx * (abs(ca) ** (2.0 / n_exp)), ca)
        z_base = rz * (abs(sa) ** (2.0 / n_exp))
        dz = 0.0
        if pec_amp > 1e-6 or sternum_dip > 1e-6:
            side_fade = math.sin(ang) ** 1.15
            pec = pec_amp * math.exp(-((abs(x) - pec_x) / pec_w) ** 2)
            valley = sternum_dip * math.exp(-(x / sternum_w) ** 2)
            dz = side_fade * (pec - valley)
        z = z_sgn * (z_base + dz)
        pts.append((x, y, z))
    pts[0] = (rx, y, 0.0)
    pts[-1] = (-rx, y, 0.0)
    if abs(z_back) > 1e-6:
        pts.append((-rx, y, z_back))
        pts.append((rx, y, z_back))
    if z_sgn < 0:
        pts = list(reversed(pts))
    return pts


def _sculpted_full(y, rx, rz_f, rz_r, n_exp=2.3, n_pts_half=32,
                   pec_f=0.0, dip_f=0.0, pec_r=0.0, dip_r=0.0):
    """Full 360° closed cross-section seamlessly matching `_sculpted_half` front (+Z) and rear (-Z)."""
    front = _sculpted_half(y, rx, rz_f, +1.0, n_exp=n_exp, n_pts=n_pts_half, pec_amp=pec_f, sternum_dip=dip_f)
    rear = _sculpted_half(y, rx, rz_r, -1.0, n_exp=n_exp, n_pts=n_pts_half, pec_amp=pec_r, sternum_dip=dip_r)
    return front[:-1] + rear[:-1]


def _rpoly_pts(pts, radii, steps=4):
    n = len(pts)
    P = [np.asarray(p, dtype=np.float64) for p in pts]
    out = []
    for i in range(n):
        p_prev, p_cur, p_next = P[(i - 1) % n], P[i], P[(i + 1) % n]
        r = float(radii[i])
        if r <= 0.1:
            out.append(tuple(p_cur))
            continue
        v1 = p_prev - p_cur
        v2 = p_next - p_cur
        l1, l2 = float(np.linalg.norm(v1)), float(np.linalg.norm(v2))
        u1, u2 = v1 / l1, v2 / l2
        theta = math.acos(float(np.clip(np.dot(u1, u2), -0.9999, 0.9999)))
        half = theta / 2.0
        d = min(r / math.tan(half), 0.45 * min(l1, l2))
        r_eff = d * math.tan(half)
        t1 = p_cur + u1 * d
        t2 = p_cur + u2 * d
        bis = (u1 + u2)
        bis /= float(np.linalg.norm(bis))
        ctr = p_cur + bis * (r_eff / math.sin(half))
        a1 = (t1 - ctr) / r_eff
        a2 = (t2 - ctr) / r_eff
        ang_tot = math.acos(float(np.clip(np.dot(a1, a2), -1.0, 1.0)))
        ax = np.cross(a1, a2)
        ax /= float(np.linalg.norm(ax))
        perp = np.cross(ax, a1)
        for k in range(steps + 1):
            ang = ang_tot * (k / steps)
            pt = ctr + r_eff * (math.cos(ang) * a1 + math.sin(ang) * perp)
            out.append(tuple(pt))
    return out


def _loft_cut(d, sketches, name, at=None):
    """Lofted cut through closed section sketches (exact mirror of swkit.loft using InsertCutBlend)."""
    import pythoncom
    from win32com.client import VARIANT
    import swkit as K
    nul = VARIANT(pythoncom.VT_DISPATCH, None)
    v0 = K.volume(d)
    d.ClearSelection2(True)
    for n, k in enumerate(sketches):
        if at is not None:
            p = at[n]
            if d.Extension.SelectByID2(k.Name, 'SKETCH', p[0] / 1000.0, p[1] / 1000.0, p[2] / 1000.0, True, 1, nul, 0):
                continue
        k.Select2(True, 1)
    f = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
    if f is None:
        raise RuntimeError(f'{name}: InsertCutBlend failed')
    d.ForceRebuild3(False)
    f.Name = name
    dv = v0 - K.volume(d)
    if dv <= 1.0:
        raise RuntimeError(f'{name}: loft cut removed {dv:.2f} mm3')
    K.log(f'{name}: cut {dv:.2f} mm3')
    return f


def _stl_bbox(stl_path):
    """Exact vertex bounding box from an exported binary STL (avoids SolidWorks NURBS control-cage bloat)."""
    import struct
    data = Path(stl_path).read_bytes()
    n = struct.unpack_from('<I', data, 80)[0]
    v = np.frombuffer(
        data,
        dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]),
        count=n,
        offset=84,
    )['v'].reshape(-1, 3)
    mn, mx = v.min(axis=0), v.max(axis=0)
    return [round(float(x), 3) for x in (*mn, *mx)]


def _save_shell(sw, d, stem):
    import swkit as K
    K.save(d)
    K.export(sw, d, EXP_DIR / f'{stem}.STEP')
    stl_path = EXP_DIR / f'{stem}.STL'
    K.export(sw, d, stl_path)
    errs = K.feature_errors(d)
    bb = _stl_bbox(stl_path)
    size = [round(bb[i + 3] - bb[i], 2) for i in range(3)]
    info = dict(part=stem, path=f'shell/{stem}.SLDPRT', bbox=bb, size_mm=size, bodies=len(K.solid_bodies(d)), errs=errs)
    K.close(sw, d)
    if errs:
        raise RuntimeError(f'Feature errors in {stem}: {errs}')
    assert info['bodies'] == 1, f'{stem} has {info["bodies"]} solid bodies (expected 1)'
    assert max(size) <= D.P2S_BED - 0.5, f'{stem} exceeds P2S bed: {size}'
    return info


# Shared hidden-mount geometry constants (North Star v10.1 — stock Ø12x2 CSK steel strikers + Ø10.5 horizontal pockets)
SKELETON_FACE_Z = 80.2   # +0.20 mm clean CAD clearance off skeleton Z = ±80.0 (snaps dead-solid onto skeleton!)
CHEST_SPLIT_Z = 0.40     # 0.80 mm nominal / 0.40 mm seated side-seam shadow reveal (guarantees bosses seat before seams touch!)
MAG10_BOSS_R = 9.5       # Ø19.0 mm internal front boss (2.80 mm radial wall around Ø13.4 mm striker socket!)
STRIKER_SOCKET_R = 6.60  # Ø13.2 mm lower/waist shear-locating socket capturing stock Ø12.0 × 2.0 mm CSK steel disc
STRIKER_SOCKET_TIGHT_R = 6.25  # Ø12.5 mm precision upper-chest locating socket (±0.25 mm shear alignment!)
STRIKER_SOCKET_D = 2.30  # Exact 2.30 mm deep socket (Z = 80.2..82.5 -> clears slightly proud CSK screw heads before seating!)
MAG10_POCKET_R = 5.25    # Ø10.5 mm horizontal-print-friendly press/glue pocket for Ø10.0 × 3.0 mm N52 disc magnet
MAG10_POCKET_D = 3.10    # Exact 3.10 mm deep pocket behind shoulder (Z = 82.5..85.6 -> clean anti-chip gap!)
REAR_BOSS_R = 6.5        # Ø13.0 mm internal rear boss around Ø6.6 mm M3 SHCS counterbore (3.2 mm radial wall)
REAR_M3_THRU_R = 1.7     # Ø3.4 mm M3 clearance bore
REAR_M3_CBORE_R = 3.3    # Ø6.6 mm M3 SHCS head counterbore (stops at |Z| = 85.2 -> uniform 5.0 mm clamp flange -> M3×12 SHCS!)
REAR_CBORE_SEAT_Z = 85.2
YOKE_MAG_PTS = [         # 3× Ø5 × 2 mm N52 magnet pairs between shell_shoulder_yoke (Y=526.6) & shell_neck_cap (Y=526.8)
    ( 30.6,  1.0),       # 0° (+X)
    (-30.6,  1.0),       # 180° (-X)
    (  0.0, -29.6),      # 270° (-Z rear; +Z front stays 100% open for W_IMU!)
]
YOKE_MAG5_R = 2.65       # Ø5.30 mm PET-GF15 press/glue pocket for Ø5.0 × 2.0 mm N52 disc magnet
YOKE_MAG5_D = 2.10       # Exact 2.10 mm pocket depth (only 0.10 mm recess per side -> 0.40 mm seated magnet air gap!)
NECK_M4_R = 25.0         # torso_upper_core NECK_BOSS PCD 50 (4× M4 at 45°, 135°, 225°, 315°)
NECK_M4_PTS = [
    ( NECK_M4_R * math.cos(math.radians(a)), NECK_M4_R * math.sin(math.radians(a)))
    for a in (45.0, 135.0, 225.0, 315.0)
]


def _add_z_standoff_mounts(d, coords, z_sgn, is_front, prefix, socket_radii=None):
    """Add internal Z-axis standoff bosses fused via UP_TO_NEXT into the curved inner shell wall
    (zero exterior poke-through!) plus either:
      - Front: stepped shear-locating striker socket (Ø12.5 upper / Ø13.2 lower × 2.3 mm, Z = 80.2..82.5)
        capturing stock Ø12.0 × 2.0 mm CSK steel striker discs on skeleton Z = +80.0 against vertical shear,
        backed by an exact Ø10.5 × 3.1 mm N52 magnet pocket (Z = 82.5..85.6).
      - Rear: recessed M3 SHCS counterbored through-holes (uniform 5.0 mm clamp flange for M3×12 SHCS).
    """
    import swkit as K
    z_face = z_sgn * SKELETON_FACE_Z
    boss_r = MAG10_BOSS_R if is_front else REAR_BOSS_R
    pl_boss = K.plane(d, 'Z', z_face, f'PL_{prefix}_BOSS')
    with K.Sk(d, pl_boss, f'SK_{prefix}_BOSS') as s:
        for cx, cy in coords:
            s.circle((cx, cy, z_face), boss_r)
    K.extrude(d, s.feat, f'{prefix}_STANDOFF_BOSSES', 35.0, mode=K.UP_TO_NEXT, want=(2, int(z_sgn), z_face))

    if is_front:
        # 1. Outer shear-locating striker socket (exact shoulder at Z = 82.50 mm!)
        radii = socket_radii if socket_radii is not None else [STRIKER_SOCKET_R] * len(coords)
        pl_sk = K.plane(d, 'Z', z_face, f'PL_{prefix}_STRIKER_SOCK')
        with K.Sk(d, pl_sk, f'SK_{prefix}_STRIKER_SOCK') as s:
            for (cx, cy), r_sk in zip(coords, radii):
                s.circle((cx, cy, z_face), r_sk)
        K.extrude(d, s.feat, f'CUT_{prefix}_STRIKER_SOCK', 2.0 * STRIKER_SOCKET_D, cut=True, mode=K.MID)

        # 2. Inner Ø10.5 × 3.10 mm N52 magnet pocket behind shoulder (exact floor at Z = 85.60 mm!)
        z_sh = z_sgn * (SKELETON_FACE_Z + STRIKER_SOCKET_D)
        pl_mag = K.plane(d, 'Z', z_sh, f'PL_{prefix}_MAG')
        with K.Sk(d, pl_mag, f'SK_{prefix}_MAG') as s:
            for cx, cy in coords:
                s.circle((cx, cy, z_sh), MAG10_POCKET_R)
        K.extrude(d, s.feat, f'CUT_{prefix}_MAG_POCKETS', 2.0 * MAG10_POCKET_D, cut=True, mode=K.MID)
    else:
        # Rear Ø3.4 mm M3 through-holes + Ø6.6 mm SHCS counterbores down to Z = -85.2 (5.0 mm clamp flange)
        pl_th = K.plane(d, 'Z', z_sgn * 96.0, f'PL_{prefix}_M3_THRU')
        with K.Sk(d, pl_th, f'SK_{prefix}_M3_THRU') as s:
            for cx, cy in coords:
                s.circle((cx, cy, z_sgn * 96.0), REAR_M3_THRU_R)
        K.extrude(d, s.feat, f'CUT_{prefix}_M3_THRU', 60.0, cut=True, mode=K.MID)

        # Counterbore strictly outboard of |Z| = REAR_CBORE_SEAT_Z (85.2..125.2 via mid-plane at 105.2, depth 40.0)
        z_cb_mid = z_sgn * (REAR_CBORE_SEAT_Z + 20.0)
        pl_cb = K.plane(d, 'Z', z_cb_mid, f'PL_{prefix}_M3_CBORE')
        with K.Sk(d, pl_cb, f'SK_{prefix}_M3_CBORE') as s:
            for cx, cy in coords:
                s.circle((cx, cy, z_cb_mid), REAR_M3_CBORE_R)
        K.extrude(d, s.feat, f'CUT_{prefix}_M3_CBORE', 40.0, cut=True, mode=K.MID)


def _ramp(x, e0, e1):
    return max(0.0, min(1.0, (x - e0) / (e1 - e0)))


def _smoothstep(edge0, edge1, x):
    t = _ramp(x, edge0, edge1)
    return t * t * (3.0 - 2.0 * t)


def _cubic_catmull(y, knots_y, knots_v):
    """Smooth C1 monotone-friendly cubic interpolation across full torso height Y=226..532 (zero piecewise kinks!)."""
    if y <= knots_y[0]:
        return knots_v[0]
    if y >= knots_y[-1]:
        return knots_v[-1]
    i = 0
    while i < len(knots_y) - 2 and knots_y[i + 1] < y:
        i += 1
    n = len(knots_y)
    m = [0.0] * n
    d = [(knots_v[k + 1] - knots_v[k]) / (knots_y[k + 1] - knots_y[k]) for k in range(n - 1)]
    m[0], m[-1] = d[0], d[-1]
    for k in range(1, n - 1):
        m[k] = 0.0 if d[k - 1] * d[k] <= 0.0 else 0.5 * (d[k - 1] + d[k])
    h = knots_y[i + 1] - knots_y[i]
    t = (y - knots_y[i]) / h
    t2, t3 = t * t, t * t * t
    return (
        (2 * t3 - 3 * t2 + 1) * knots_v[i]
        + (t3 - 2 * t2 + t) * h * m[i]
        + (-2 * t3 + 3 * t2) * knots_v[i + 1]
        + (t3 - t2) * h * m[i + 1]
    )


def _resample_arc(pts, n_out):
    """Resample a 3D polyline evenly by arc length so center features (X=0) get crisp ~3.8 mm spline spacing!"""
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    out, j = [], 0
    for i in range(n_out + 1):
        s = L[-1] * i / n_out
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        t = (s - L[j]) / max(L[j + 1] - L[j], 1e-9)
        out.append(tuple(p + t * (q - p) for p, q in zip(pts[j], pts[j + 1])))
    return out


# Unified C1 torso + shoulder-yoke envelope (Y = 226..532): chest (226..476) and yoke (476.25..532)
# share ONE continuous surface definition -> 0-2 deg tangency across Y=476, >= +7.5 mm step-corner
# clearance, >= +24 mm upper-shoulder clearance, and >= +12.3 mm B5 clearance!
KNOTS_Y  = [226.0, 274.0, 326.0, 354.0, 395.0, 434.0, 462.0, 476.25, 492.0, 505.0, 518.0, 532.0]
KNOTS_RX = [105.0, 111.5, 119.2, 124.2, 125.4, 125.5, 124.9, 124.1,  121.8, 110.5,  78.0,  39.0]
KNOTS_ZF = [108.8, 111.5, 115.6, 117.4, 120.2, 120.6, 116.2, 111.4,  102.0,  88.5,  64.5,  40.0]
KNOTS_ZR = [108.8, 111.0, 114.6, 116.2, 118.4, 118.6, 114.6, 110.2,  101.0,  87.0,  62.8,  38.0]
KNOTS_N  = [ 3.05,  3.12,  3.38,  3.68,  3.52,  3.36,  3.20,  3.10,   2.88,  2.55,  2.18,  2.00]


def _architectural_front_half(y, inset_r=0.0, inset_z=0.0, split_z=CHEST_SPLIT_Z, n_pts=84):
    """Broad, chiseled edge-to-edge architectural front chest carapace & sternum channel (Y = 226..532).
    Twin broad upper chest plates sweep cleanly edge-to-edge from armhole to armhole and flow seamlessly
    across Y=476 onto the front trapezius yoke, parted by a crisp vertical sternum channel and stepping
    cleanly down into the lean tapered mid-torso ribcage and classic parabolic waist arch!
    """
    rx = _cubic_catmull(y, KNOTS_Y, KNOTS_RX) - inset_r
    zc = _cubic_catmull(y, KNOTS_Y, KNOTS_ZF) - inset_z
    n_base = _cubic_catmull(y, KNOTS_Y, KNOTS_N)
    neck_fade = 1.0 - _smoothstep(498.0, 520.0, y)

    raw = []
    for k in range(361):
        ang = math.pi * (k / 360.0)
        ca, sa = math.cos(ang), math.sin(ang)
        x = math.copysign(rx * (abs(ca) ** (2.0 / n_base)), ca)
        z_base = zc * (abs(sa) ** (2.0 / n_base))
        ax = abs(x)
        seam_fade = _ramp(z_base, 4.0, 22.0)

        # Continuous edge-to-edge upper chest armor plates (Y >= 368..392) flowing onto front yoke
        if ax < 68.0:
            y_bot = 368.0 + 8.0 * (ax / 68.0)
        else:
            y_bot = 376.0 + 22.0 * ((ax - 68.0) / 56.0)
        chest_wing = _ramp(y, y_bot - 6.0, y_bot + 7.0)
        cant = 1.0 - 0.42 * _ramp(y, 415.0, 515.0)
        sternum_w = 13.0 + 7.0 * _ramp(y, 370.0, 495.0)
        in_sternum = 1.0 - _ramp(ax, sternum_w - 6.0, sternum_w + 1.0)
        sternum_carve = 3.4 * in_sternum * _ramp(y, 345.0, 376.0)

        dz = seam_fade * neck_fade * max(0.0, 4.2 * chest_wing * cant - sternum_carve)
        raw.append((x, y, max(split_z, z_base + dz)))

    zs_arr = np.array([p[2] for p in raw])
    xs_arr = np.array([p[0] for p in raw])
    for _ in range(5):
        zs_new = zs_arr.copy()
        zs_new[1:-1] = 0.25 * zs_arr[:-2] + 0.50 * zs_arr[1:-1] + 0.25 * zs_arr[2:]
        zs_arr = zs_new
    zs_arr[0] = split_z
    zs_arr[-1] = split_z
    pts = [(float(xs_arr[i]), y, float(zs_arr[i])) for i in range(len(raw))]
    out = _resample_arc(pts, n_pts)
    out[0] = (rx, y, split_z)
    out[-1] = (-rx, y, split_z)
    return out


def _classA_rear_half(y, inset_r=0.0, inset_z=0.0, split_z=CHEST_SPLIT_Z, n_pts=84):
    """Sleek Class-A industrial-robotics sweeping rear carapace (Y = 226..532).
    Broad unbroken upper back shield + sweeping diagonal shoulder-to-rib facets tapering cleanly down
    into the athletic lower back and shallower parabolic rear arch!
    """
    rx = _cubic_catmull(y, KNOTS_Y, KNOTS_RX) - inset_r
    zc = _cubic_catmull(y, KNOTS_Y, KNOTS_ZR) - inset_z
    n_base = _cubic_catmull(y, KNOTS_Y, KNOTS_N)

    frac_y = [226.0, 274.0, 326.0, 375.0, 425.0, 465.0, 492.0, 512.0, 532.0]
    frac_x = [ 0.56,  0.50,  0.46,  0.56,  0.72,  0.80,  0.76,  0.65,  0.55]
    xc = rx * _cubic_catmull(y, frac_y, frac_x)

    flank_scoop = _smoothstep(255.0, 325.0, y) * (1.0 - _smoothstep(468.0, 514.0, y))
    neck_blend = _smoothstep(502.0, 524.0, y)
    waist_blend = 1.0 - _smoothstep(240.0, 290.0, y)
    pure_blend = max(neck_blend, waist_blend)
    crown_mag = (5.0 + 4.8 * _smoothstep(310.0, 445.0, y) + 5.5 * _smoothstep(445.0, 505.0, y)) * (rx / 125.0)

    raw = []
    for k in range(361):
        ang = math.pi * (k / 360.0)
        ca, sa = math.cos(ang), math.sin(ang)
        x = math.copysign(rx * (abs(ca) ** (2.0 / n_base)), ca)
        ax = abs(x)
        z_super = zc * (abs(sa) ** (2.0 / n_base))
        if ax <= xc:
            u = ax / max(xc, 1.0)
            z_cls = zc - crown_mag * (u ** 1.90)
        else:
            z_at_xc = zc - crown_mag
            v = (ax - xc) / max(rx - xc, 1.0)
            q = 2.95 + 0.35 * _smoothstep(330.0, 440.0, y)
            base_flank = z_at_xc * ((max(0.0, 1.0 - (v ** q))) ** (1.0 / q))
            cheek = (5.4 * flank_scoop) * math.sin(math.pi * (v ** 0.80)) * (1.0 - 0.52 * v)
            z_cls = max(split_z, base_flank - cheek)
        z_val = (1.0 - pure_blend) * z_cls + pure_blend * z_super
        raw.append((x, y, max(split_z, z_val)))

    zs_arr = np.array([p[2] for p in raw])
    xs_arr = np.array([p[0] for p in raw])
    for _ in range(10):
        zs_new = zs_arr.copy()
        zs_new[1:-1] = 0.25 * zs_arr[:-2] + 0.50 * zs_arr[1:-1] + 0.25 * zs_arr[2:]
        zs_arr = zs_new
    zs_arr[0] = split_z
    zs_arr[-1] = split_z
    pts = [(float(xs_arr[i]), y, float(-zs_arr[i])) for i in range(len(raw))]
    out = _resample_arc(pts, n_pts)
    out[0] = (rx, y, -split_z)
    out[-1] = (-rx, y, -split_z)
    return out


def _yoke_blended_full(y, inset_r=0.0, inset_z=0.0, n_pts_half=48):
    """Full 360° closed B-spline cross-section for `shell_shoulder_yoke` seamlessly continuing
    `_architectural_front_half` (+Z) and `_classA_rear_half` (-Z) across the Y = 476 / 476.25 seam!
    """
    f = _architectural_front_half(y, inset_r=inset_r, inset_z=inset_z, split_z=0.0, n_pts=n_pts_half)
    r = list(reversed(_classA_rear_half(y, inset_r=inset_r, inset_z=inset_z, split_z=0.0, n_pts=n_pts_half)))
    return f[:-1] + r[:-1]


def _draw_cuirass_sketch(s, arc_pts, y, rx, z_back=None):
    """Draw a closed sketch combining one silky-smooth B-spline arc with straight back closing segment(s)."""
    s.spline(arc_pts, closed=False)
    if z_back is not None:
        s.poly([arc_pts[-1], (-rx, y, z_back), (rx, y, z_back), arc_pts[0]], closed=False)
    else:
        s.poly([arc_pts[-1], arc_pts[0]], closed=False)


def _build_chest_half(sw, side):
    """North Star v10.1 Dark-Grey outer chest (`Y = 226..476`, 250 mm tall):
      - Front: Broad, chiseled edge-to-edge architectural chest plates + crisp vertical sternum channel
        blending seamlessly across Y=476 into the front shoulder yoke and down into the classic parabolic
        mid-torso arch (`274 - 48*(x/104)^2`).
      - Rear:  Sweeping Class-A diagonal shoulder-to-rib carapace blending into the rear yoke and shallower
        parabolic rear arch (`254 - 28*(x/104)^2`), with 3 parallel exhaust louvers per side (`1,416 mm²`)
        and R0.8 beveled M3 counterbore bezels.
      - DFM:   Relieved Z = ±0.40 mm side split (guarantees bosses seat dead-solid!), arc-length-resampled
        84-pt B-splines, 3.2 mm wall offset (>= 2.9 mm true normal on chest walls), hidden lower-arch
        finger-pull relief on front (>= 2.4 mm unbroken skin), and Ø12.5 upper / Ø13.2 lower striker sockets.
    """
    import swkit as K
    is_front = (side == 'front')
    stem = f'shell_chest_{side}'
    d = K.new_part(sw, SHELL_DIR / f'{stem}.SLDPRT')

    z_sgn = 1.0 if is_front else -1.0
    # 17 smooth stations from Y=226..476 (dense across the sculpted backplate step & Class-A sweep!)
    ys_chest = [
        226.0, 254.0, 274.0, 302.0, 326.0, 354.0, 366.0, 376.0, 386.0,
        396.0, 408.0, 422.0, 436.0, 450.0, 462.0, 470.0, 476.0,
    ]
    wall_t = 3.2  # 3.2 mm nominal offset guarantees >= 2.55 mm true surface-normal thickness on every bevel!

    # 1. Outer sculpted arc-length-resampled B-spline loft (relieved Z = ±0.40 mm split face!)
    sks, picks = [], []
    for idx, y in enumerate(ys_chest):
        pl = K.plane(d, 'Y', y, f'PL_CH_{idx}')
        if is_front:
            arc_pts = _architectural_front_half(y, inset_r=0.0, inset_z=0.0, split_z=CHEST_SPLIT_Z, n_pts=84)
        else:
            arc_pts = _classA_rear_half(y, inset_r=0.0, inset_z=0.0, split_z=CHEST_SPLIT_Z, n_pts=84)
        rx_y = abs(arc_pts[0][0])
        with K.Sk(d, pl, f'SK_CH_{idx}') as s:
            _draw_cuirass_sketch(s, arc_pts, y, rx_y, z_back=None)
        sks.append(s.feat)
        picks.append((0.0, y, z_sgn * CHEST_SPLIT_Z))
    K.loft(d, sks, 'CHEST_SCULPTED_OUTER', at=picks)

    # 2. Inner sculpted B-spline loft cut (uniform >= 2.6 mm true-normal wall following outer contours!)
    in_sks, in_picks = [], []
    z_back_in = -z_sgn * 3.0
    for idx, y in enumerate(ys_chest):
        y_cut = y - 2.0 if idx == 0 else (y + 2.0 if idx == len(ys_chest) - 1 else y)
        y_eval = max(226.0, min(476.0, y_cut))
        pl = K.plane(d, 'Y', y_cut, f'PL_CHI_{idx}')
        if is_front:
            arc_pts = _architectural_front_half(y_eval, inset_r=wall_t, inset_z=wall_t, split_z=CHEST_SPLIT_Z, n_pts=84)
        else:
            arc_pts = _classA_rear_half(y_eval, inset_r=wall_t, inset_z=wall_t, split_z=CHEST_SPLIT_Z, n_pts=84)
        # Keep plane coordinates strictly equal to y_cut
        arc_pts = [(p[0], y_cut, p[2]) for p in arc_pts]
        rx_in = abs(arc_pts[0][0])
        with K.Sk(d, pl, f'SK_CHI_{idx}') as s:
            _draw_cuirass_sketch(s, arc_pts, y_cut, rx_in, z_back=z_back_in)
        in_sks.append(s.feat)
        in_picks.append((0.0, y_cut, z_back_in))
    _loft_cut(d, in_sks, 'CHEST_INNER_CAVITY', at=in_picks)

    # 3. Signature smooth B-spline parabolic mid-torso arch (zero side hook: reaches Y=226 right at |X|=104!)
    pl_arch = K.plane(d, 'Z', z_sgn * 60.0, 'PL_LOWER_ARCH')
    arch_apex = 274.0 if is_front else 254.0
    arch_drop = 48.0 if is_front else 28.0
    arch_curve = []
    for k in range(53):
        x = -114.0 + 228.0 * (k / 52.0)
        y_arch = max(224.0, arch_apex - arch_drop * ((x / 104.0) ** 2))
        arch_curve.append((x, y_arch, z_sgn * 60.0))
    with K.Sk(d, pl_arch, 'SK_LOWER_ARCH') as s:
        s.spline(arch_curve, closed=False)
        s.poly([arch_curve[-1], (114.0, 210.0, z_sgn * 60.0), (-114.0, 210.0, z_sgn * 60.0), arch_curve[0]], closed=False)
    K.extrude(d, s.feat, 'CUT_PARABOLIC_ARCH', 260.0, cut=True, mode=K.MID)

    # 3b. Front chest ONLY: hidden inner-wall finger-pull relief at lower arch apex (100% invisible externally,
    #     gives an effortless tactile grip edge to pull the 4x N52 magnetic front panel straight off!)
    if is_front:
        pl_grip = K.plane(d, 'Z', 107.7, 'PL_FRONT_PULL_GRIP')
        with K.Sk(d, pl_grip, 'SK_FRONT_PULL_GRIP') as s:
            s.poly(_rpoly_pts([
                (-14.0, 268.0, 107.7),
                ( 14.0, 268.0, 107.7),
                ( 14.0, 279.0, 107.7),
                (-14.0, 279.0, 107.7),
            ], [2.5] * 4), closed=True)
        # Cut strictly into the inner 0.8 mm of the 3.2 mm wall (Z = 106.5..108.9 -> leaves >= 2.4 mm unbroken front skin!)
        K.extrude(d, s.feat, 'CUT_FRONT_PULL_GRIP', 2.4, cut=True, mode=K.MID)

    # 4. Circular shoulder armhole cutout (r = 65.0 mm = Ø130.0 mm around PITCH_Y=424.86, Z=0)
    pl_x = K.plane(d, 'X', 0.0, 'PL_ARMHOLE')
    with K.Sk(d, pl_x, 'SK_ARMHOLE') as s:
        s.circle((0.0, D.PITCH_Y, D.PITCH_Z), ARMHOLE_R)
    K.extrude(d, s.feat, 'CUT_ARMHOLES', 300.0, cut=True, mode=K.MID)

    # 5. Sleek 3-louver stealth rear exhaust vents tucked parallel to the lower backplate step (Y=384..406)
    if not is_front:
        pl_v = K.plane(d, 'Z', -80.0, 'PL_REAR_VENTS')
        with K.Sk(d, pl_v, 'SK_REAR_VENTS') as s:
            for sx in (+1.0, -1.0):
                for y0 in (384.0, 392.5, 401.0):
                    x_in, x_out = sx * 20.0, sx * 68.0
                    dy = 4.2
                    h_slot = 5.0
                    pts_l = [
                        (x_in,  y0,             -80.0),
                        (x_out, y0 + dy,        -80.0),
                        (x_out, y0 + dy + h_slot, -80.0),
                        (x_in,  y0 + h_slot,    -80.0),
                    ]
                    if sx < 0:
                        pts_l = list(reversed(pts_l))
                    s.poly(_rpoly_pts(pts_l, [2.3] * 4, steps=5), closed=True)
        K.extrude(d, s.feat, 'CUT_SCAPULA_VENTS', 130.0, cut=True, mode=K.MID)

    # 6. Hidden shell-to-frame mounts matching torso_lower_truss (±64, 320) & torso_upper_core (±86, 374):
    #    - Front chest: precision Ø12.5 upper sockets (±86, 374) + Ø13.2 lower sockets (±64, 320) x 2.3 mm deep
    #    - Rear chest:  4× internal standoff bosses + recessed rear M3 SHCS counterbores (5.0 mm clamp flange)
    chest_mount_pts = [(-64.0, 320.0), (64.0, 320.0), (-86.0, 374.0), (86.0, 374.0)]
    chest_sock_r = [STRIKER_SOCKET_R, STRIKER_SOCKET_R, STRIKER_SOCKET_TIGHT_R, STRIKER_SOCKET_TIGHT_R]
    _add_z_standoff_mounts(d, chest_mount_pts, z_sgn, is_front, f'CHEST_{side.upper()}', socket_radii=chest_sock_r)

    # 7. Crisp engineered edge fillets (R1.0 parabolic arch & armholes; R0.6 top seam bevel; R0.8 rear cbore bezels)
    arch_edges = K.edges_where(
        d, lambda p: p[1] <= arch_apex + 2.0 and p[1] >= 223.0 and abs(p[2]) > 4.0 and abs(p[0]) < 112.0
    )
    if arch_edges:
        K.fillet(d, arch_edges, [1.0, 0.8, 0.6], 'FILLET_LOWER_ARCH')

    arm_edges = K.edges_where(
        d, lambda p: abs(math.hypot(p[1] - D.PITCH_Y, p[2]) - ARMHOLE_R) < 0.8 and abs(p[0]) > 85.0 and abs(p[2]) > 2.0
    )
    if arm_edges:
        K.fillet(d, arm_edges, [1.0, 0.8, 0.6], 'FILLET_ARMHOLES')

    top_edges = K.edges_where(
        d, lambda p: abs(p[1] - 476.0) < 0.2 and abs(p[2]) > 20.0
    )
    if top_edges:
        K.fillet(d, top_edges, [0.6, 0.5], 'FILLET_TOP_SEAM')

    if not is_front:
        cb_edges = K.edges_where(
            d,
            lambda p: p[2] < -95.0 and any(
                2.8 < math.hypot(p[0] - cx, p[1] - cy) < 3.8 for cx, cy in chest_mount_pts
            ),
        )
        if cb_edges:
            K.fillet(d, cb_edges, [0.8, 0.6, 0.4], 'FILLET_REAR_CBORES')

    return _save_shell(sw, d, stem)


def build_shoulder_yoke(sw):
    """Seamless 1-piece 360° Architectural-Front & Class-A-Rear trapezius dome (`Y = 476.25..532.0`).

    North Star v10.1 features:
      - Continues `_architectural_front_half` (+Z) and `_classA_rear_half` (-Z) seamlessly across the
        tight 0.25 mm V-beveled shadow seam (Y=476.0 / 476.25) with <= 2.2° tangency.
      - Bed-flush internal 4.5 mm-wide horizontal rim at Y=476.25..478.25 -> prints 100% flat on P2S bed
        (apply <= 0.5 mm black adhesive flock tape inside rim per shell/README.md for zero level-eye glint).
      - 2-row vertical-wall rear exhaust louvers (Y = 480.5..484.5 & 487.5..491.5, X = ±24..±68, 692 mm²).
      - Widened neck register bore r = 35.95 mm (+0.40 mm radial clearance over r = 35.55 neck cap spigot).
    """
    import swkit as K
    stem = 'shell_shoulder_yoke'
    d = K.new_part(sw, SHELL_DIR / f'{stem}.SLDPRT')

    # 1. Outer 360° seamless arc-length-resampled B-spline trapezius loft (Y = 476.25..532.0)
    ys_out = [476.25, 483.0, 491.0, 499.0, 507.0, 515.0, 523.5, 532.0]
    sks, picks = [], []
    for idx, y in enumerate(ys_out):
        pl = K.plane(d, 'Y', y, f'PL_YK_{idx}')
        pts = _yoke_blended_full(y, inset_r=0.0, inset_z=0.0, n_pts_half=48)
        with K.Sk(d, pl, f'SK_YK_{idx}') as s:
            s.spline(pts, closed=True)
        sks.append(s.feat)
        picks.append((pts[0][0], y, 0.0))
    K.loft(d, sks, 'YOKE_OUTER', at=picks)

    # 2. Inner 360° hollow B-spline cavity loft cut (true >= 3.1 mm normal wall + 4.5 mm bed-flush light-baffle rim!)
    #    Inset increases smoothly on the steeper upper dome (Y = 499..520) so true normal thickness stays >= 3.1 mm!
    in_spec = [
        (474.0, 4.5, 4.5),   # 4.5 mm wide flat bed-flush light-baffle rim at Y=476.25 (blocks oblique seam light!)
        (478.5, 4.5, 4.5),   # 2.25 mm tall internal baffle ledge transitioning smoothly into 3.2 mm dome wall
        (483.0, 3.2, 3.4),
        (491.0, 3.6, 4.0),
        (499.0, 5.6, 5.6),
        (507.0, 9.4, 8.2),
        (515.0, 10.6, 8.6),
        (522.0, 9.2, 7.6),   # Intermediate dome-flank station prevents inner loft corner-cutting (>= 2.8 mm flanks!)
    ]
    in_sks, in_picks = [], []
    for idx, (y_pl, ir, iz) in enumerate(in_spec):
        y_eval = max(476.25, y_pl)
        pl = K.plane(d, 'Y', y_pl, f'PL_YKI_{idx}')
        pts = _yoke_blended_full(y_eval, inset_r=ir, inset_z=iz, n_pts_half=48)
        pts = [(p[0], y_pl, p[2]) for p in pts]
        with K.Sk(d, pl, f'SK_YKI_{idx}') as s:
            s.spline(pts, closed=True)
        in_sks.append(s.feat)
        in_picks.append((pts[0][0], y_pl, 0.0))
    # Cap upper cavity into exact cylindrical r = 35.95 mm neck bore (Y = 528.8..534.0 -> +0.40 mm fit to cap!)
    for idx_c, y_c in enumerate((528.8, 534.0), start=len(in_spec)):
        pl = K.plane(d, 'Y', y_c, f'PL_YKI_{idx_c}')
        pts = _sculpted_full(y_c, 35.95, 36.95, 34.95, n_exp=2.0, n_pts_half=48)
        with K.Sk(d, pl, f'SK_YKI_{idx_c}') as s:
            s.spline(pts, closed=True)
        in_sks.append(s.feat)
        in_picks.append((35.95, y_c, 0.0))
    _loft_cut(d, in_sks, 'YOKE_INNER_CAVITY', at=in_picks)

    # 3. Matching upper arc of circular shoulder armhole (r = 65.0 mm)
    pl_x = K.plane(d, 'X', 0.0, 'PL_YK_ARMHOLE')
    with K.Sk(d, pl_x, 'SK_YK_ARMHOLE') as s:
        s.circle((0.0, D.PITCH_Y, D.PITCH_Z), ARMHOLE_R)
    K.extrude(d, s.feat, 'CUT_YK_ARMHOLES', 300.0, cut=True, mode=K.MID)

    # 3b. Clean 2-row vertical-wall rear exhaust louvers (Y = 480.5..484.5 & 487.5..491.5, X = ±24..±68, R2.0 ->
    #     near-vertical dome wall eliminates 26-33° feather edge completely while keeping > 2,150 mm² total exhaust!)
    pl_rv = K.plane(d, 'Z', -92.0, 'PL_YK_REAR_VENTS')
    with K.Sk(d, pl_rv, 'SK_YK_REAR_VENTS') as s:
        for sx in (-1.0, +1.0):
            x0, x1 = sorted((sx * 24.0, sx * 68.0))
            for y0, y1 in ((480.5, 484.5), (487.5, 491.5)):
                s.poly(_rpoly_pts([
                    (x0, y0, -92.0),
                    (x1, y0, -92.0),
                    (x1, y1, -92.0),
                    (x0, y1, -92.0),
                ], [1.8] * 4), closed=True)
    K.extrude(d, s.feat, 'CUT_YK_REAR_VENTS', 50.0, cut=True, mode=K.MID)

    # 4. Internal NECK_BOSS bolted bridge (Y = 503.0..526.6, FLUSH on NECK_BOSS Y = 503.0, zero trapped crevice!)
    pl_fl = K.plane(d, 'Y', 506.0, 'PL_YK_NECK_FLANGE')
    with K.Sk(d, pl_fl, 'SK_YK_NECK_FLANGE') as s:
        s.circle((0.0, 506.0, 0.0), 32.0)
    K.extrude(d, s.feat, 'YOKE_NECK_FLANGE', 6.0, mode=K.MID)

    # 2-station ruled funnel fusing directly mid-wall into the 3.2 mm dome wall at Y = 520.0 (zero poke-through!)
    funnel_stations = [
        (508.5, 32.0, 32.0, 32.0),
        (520.0, 69.5, 58.0, 56.3),
    ]
    f_sks, f_picks = [], []
    for idx, (y, rx, rzf, rzr) in enumerate(funnel_stations):
        pl = K.plane(d, 'Y', y, f'PL_YKF_{idx}')
        pts = _sculpted_full(y, rx, rzf, rzr, n_exp=2.0, n_pts_half=32)
        with K.Sk(d, pl, f'SK_YKF_{idx}') as s:
            s.spline(pts, closed=True)
        f_sks.append(s.feat)
        f_picks.append((rx, y, 0.0))
    K.loft(d, f_sks, 'YOKE_NECK_FUNNEL', at=f_picks)

    # 2-station ruled solid upper collar (Y = 519.5..526.6) embedded mid-wall -> zero void, flat magnet shelf at Y = 526.6!
    shelf_stations = [
        (519.5, 71.0, 59.0, 57.3),
        (526.6, 51.2, 46.8, 45.0),
    ]
    sh_sks, sh_picks = [], []
    for idx, (y, rx, rzf, rzr) in enumerate(shelf_stations):
        pl = K.plane(d, 'Y', y, f'PL_YKS_{idx}')
        pts = _sculpted_full(y, rx, rzf, rzr, n_exp=2.0, n_pts_half=32)
        with K.Sk(d, pl, f'SK_YKS_{idx}') as s:
            s.spline(pts, closed=True)
        sh_sks.append(s.feat)
        sh_picks.append((rx, y, 0.0))
    K.loft(d, sh_sks, 'YOKE_MAG_SHELF', at=sh_picks)

    # Precision cylindrical neck spigot register above shelf (Y = 526.6..534.0, r = 35.95 around Z=+1 -> 0.40 mm FDM fit!)
    pl_reg = K.plane(d, 'Y', 530.3, 'PL_YK_NECK_REG')
    with K.Sk(d, pl_reg, 'SK_YK_NECK_REG') as s:
        s.circle((0.0, 530.3, 1.0), 35.95)
    K.extrude(d, s.feat, 'CUT_YOKE_NECK_REG', 7.4, cut=True, mode=K.MID)

    # Hollow upper funnel interior (Y = 509.0..534.0, r = 25.0) leaving 6.0 mm solid M4 bolt deck (Y = 503.0..509.0)
    pl_ub = K.plane(d, 'Y', 521.5, 'PL_YK_UPPER_BORE')
    with K.Sk(d, pl_ub, 'SK_YK_UPPER_BORE') as s:
        s.circle((0.0, 521.5, 0.0), 25.0)
    K.extrude(d, s.feat, 'CUT_YOKE_UPPER_BORE', 25.0, cut=True, mode=K.MID)

    # 4× Ø9.0 mm straight-down M4 SHCS head & hex-key wrench access channels (Y = 509.0..534.0)
    pl_wr = K.plane(d, 'Y', 521.5, 'PL_YK_M4_WRENCH')
    with K.Sk(d, pl_wr, 'SK_YK_M4_WRENCH') as s:
        for mx, mz in NECK_M4_PTS:
            s.circle((mx, 521.5, mz), 4.5)
    K.extrude(d, s.feat, 'CUT_YOKE_M4_WRENCH', 25.0, cut=True, mode=K.MID)

    # 4× Ø4.4 mm M4 clearance bores + Ø26.0 mm central cable pass-through straight through Y = 503.0..509.0 deck
    pl_m4 = K.plane(d, 'Y', 506.0, 'PL_YK_M4_DECK')
    with K.Sk(d, pl_m4, 'SK_YK_M4_DECK') as s:
        s.circle((0.0, 506.0, 0.0), 13.0)
        for mx, mz in NECK_M4_PTS:
            s.circle((mx, 506.0, mz), 2.2)
    K.extrude(d, s.feat, 'CUT_YOKE_M4_AND_CABLE', 10.0, cut=True, mode=K.MID)

    # 10.0 mm wide front (+Z) cable slot (Y = 502.5..518.5, X = -5..+5, Z = +10..+42) clearing W_IMU (+3.8 mm margin!)
    pl_imu = K.plane(d, 'Y', 510.5, 'PL_YK_IMU_SLOT')
    with K.Sk(d, pl_imu, 'SK_YK_IMU_SLOT') as s:
        s.rect((-5.0, 510.5, 10.0), (5.0, 510.5, 42.0))
    K.extrude(d, s.feat, 'CUT_YOKE_IMU_SLOT', 16.0, cut=True, mode=K.MID)

    # 3× Ø5.3 × 2.10 mm N52 magnet pockets on the Y = 526.6 shelf (exact floor Y = 524.50, 0.10 mm magnet recess!)
    pl_ym = K.plane(d, 'Y', 525.60, 'PL_YK_MAGS')
    with K.Sk(d, pl_ym, 'SK_YK_MAGS') as s:
        for mx, mz in YOKE_MAG_PTS:
            s.circle((mx, 525.60, mz), YOKE_MAG5_R)
    K.extrude(d, s.feat, 'CUT_YOKE_MAG_POCKETS', 2.20, cut=True, mode=K.MID)

    # Matching R0.6 bottom outer seam bevel (forms crisp V-groove shadow panel line with chest Y=476.0!)
    bot_edges = K.edges_where(d, lambda p: abs(p[1] - 476.25) < 0.2 and abs(p[2]) > 20.0)
    if bot_edges:
        K.fillet(d, bot_edges, [0.6, 0.5], 'FILLET_YK_BOT_SEAM')

    return _save_shell(sw, d, stem)


def build_neck_cap(sw):
    """Precision Matte-Black circular neck puck (North Star v10: Ø80 mm, Y = 526.8..544.0, centered at X=0, Z=+1).

    - Stepped locating spigot r = 35.3 mm (0.50 mm concentric registration inside yoke's cylindrical r = 35.8 bore!).
    - Underside sits at Y = 526.8 (+0.20 mm above yoke shelf Y = 526.6) with 3× exact 2.10 mm deep Ø5.3 N52 magnet
      pockets (Y = 526.8..528.9 -> total magnet-to-magnet air gap 0.40 mm -> crisp positive snap!).
    """
    import swkit as K
    stem = 'shell_neck_cap'
    d = K.new_part(sw, SHELL_DIR / f'{stem}.SLDPRT')

    z_ctr = 1.0
    # 1. Precision stepped locating spigot (r = 35.55 mm, Y = 526.8..534.0 -> crisp 0.25 mm concentric fit in r = 35.8 bore!)
    pl_sp = K.plane(d, 'Y', 530.4, 'PL_NK_SPIG')
    with K.Sk(d, pl_sp, 'SK_NK_SPIG') as s:
        s.circle((0.0, 530.4, z_ctr), 35.55)
    K.extrude(d, s.feat, 'NECK_CAP_SPIGOT', 7.2, mode=K.MID)

    # 2. Outer beveled Matte-Black circular puck strictly above Y = 532.4 (+0.4 mm clean shadow gap above yoke Y=532!)
    neck_stations = [
        (532.4, 38.5),  # Shadow-line base strictly clear of Y=532.0 yoke rim
        (534.5, 40.0),  # Lower rim of Matte-Black circular neck puck
        (541.5, 40.0),  # Cylindrical puck side wall
        (544.0, 37.5),  # Crisp 2.5 mm top bevel
    ]
    sks, picks = [], []
    for idx, (y, r) in enumerate(neck_stations):
        pl = K.plane(d, 'Y', y, f'PL_NK_{idx}')
        with K.Sk(d, pl, f'SK_NK_{idx}') as s:
            s.circle((0.0, y, z_ctr), r)
        sks.append(s.feat)
        picks.append((r, y, z_ctr))
    K.loft(d, sks, 'NECK_CAP_OUTER', at=picks)

    # 3. Inner weight-relief cavity (r = 25.8 mm -> leaves thick 9.5 mm spigot rim for 3× Ø5.3 mm magnet pockets!)
    pl_b = K.plane(d, 'Y', 532.0, 'PL_NK_CAV')
    with K.Sk(d, pl_b, 'SK_NK_CAV') as s:
        s.circle((0.0, 532.0, z_ctr), 25.8)
    K.extrude(d, s.feat, 'NECK_CAP_CAVITY', 12.0, cut=True, mode=K.MID)

    # 4. 3× Ø5.3 × 2.10 mm N52 magnet pockets on underside of spigot (Y = 526.8..528.9 -> exact mirror of yoke!)
    pl_nm = K.plane(d, 'Y', 527.80, 'PL_NK_MAGS')
    with K.Sk(d, pl_nm, 'SK_NK_MAGS') as s:
        for mx, mz in YOKE_MAG_PTS:
            s.circle((mx, 527.80, mz), YOKE_MAG5_R)
    K.extrude(d, s.feat, 'CUT_NECK_MAG_POCKETS', 2.20, cut=True, mode=K.MID)

    return _save_shell(sw, d, stem)


def build_pitch_collar_half(sw, side, half):
    """Keyed 2-piece split bolted Matte-Black shoulder socket collar (`shell_pitch_collar_{left,right}_{front,rear}`).

    North Star v10.1 features:
      - Splits cleanly along Z = ±0.50 mm (1.00 mm clamping gap) -> wraps around torso_pitch_cup and bolts together
        WITH both arms installed! Prints flat on Z = ±0.50 with zero supports.
      - Precision r_in = 55.90 mm clamp bore (+0.10 mm radial clearance on torso_pitch_cup r = 55.80 mm barrel) + twin
        keyway pockets (5.4 mm wide × r = 57.6 mm, |X| = 114.8..124.2) locking onto torso_pitch_cup's 0°/180° keys.
      - 2× hidden inboard 8.0 mm M3×12 clamp ears (|X| = 109.0..117.0): front half has Ø3.4 thru + straight-through
        uncapped Ø6.2 SHCS counterbore (seat Z = 6.50, cut to Z = 32.5); rear half has Ø4.20 M3xL6 brass insert bores.
      - Rear half incorporates a dedicated rounded umbilical pass-through arch (Y = 414..436, Z = -70..-50)
        coaxial with torso_upper_core and torso_pitch_cup.
      - 52° self-supporting bezel flare (r = 64.2 → 68.0 over |X| = 126.0..129.0) strictly outboard of chest wall.
    """
    import swkit as K
    stem = f'shell_pitch_collar_{side}_{half}'
    d = K.new_part(sw, SHELL_DIR / f'{stem}.SLDPRT')
    sgn = 1.0 if side == 'left' else -1.0
    is_front = (half == 'front')

    # 1. Inboard clamping sleeve (|X| = 111.5..126.5, r_out = 64.2 -> +0.8 mm crisp clearance inside r = 65.0 armhole!)
    pl_sl = K.plane(d, 'X', sgn * 119.0, 'PL_COL_SLEEVE')
    with K.Sk(d, pl_sl, 'SK_COL_SLEEVE') as s:
        s.circle((sgn * 119.0, D.PITCH_Y, D.PITCH_Z), 64.2)
    K.extrude(d, s.feat, 'PITCH_COLLAR_SLEEVE', 15.0, mode=K.MID)

    # 2. Twin hidden inboard M3 clamping ears (|X| = 109.0..117.0 -> 8.0 mm wide: 2.0 mm solid wall on both sides of Ø4.0 RX-M3!)
    pl_ear = K.plane(d, 'X', sgn * 113.0, 'PL_COL_EARS')
    with K.Sk(d, pl_ear, 'SK_COL_EARS') as s:
        s.rect((sgn * 113.0, D.PITCH_Y + 56.0, -10.5), (sgn * 113.0, D.PITCH_Y + 66.8, 10.5))
        s.rect((sgn * 113.0, D.PITCH_Y - 66.8, -10.5), (sgn * 113.0, D.PITCH_Y - 56.0, 10.5))
    K.extrude(d, s.feat, 'PITCH_COLLAR_CLAMP_EARS', 8.0, mode=K.MID)

    # 3. Outer cosmetic bezel + tapered cuff strictly outboard of chest wall (|X| = 126.0..142.0, 52° chamfered flare!)
    cuff_profile = [
        (126.0, 64.2),  # Seamless transition from inboard sleeve strictly outboard of chest outer wall (X_max=125.4)
        (129.0, 68.0),  # 52° self-supporting chamfered bezel flare (zero flat 90° overhang!)
        (131.0, 68.0),  # Crisp 2.0 mm Matte-Black shoulder collar rim
        (134.5, 61.0),  # Smooth tapered cone over pitch cup transition
        (142.0, 55.5),  # Chamfered outboard lip (+13 mm clear of shoulder_yoke_front at |X|=155!)
    ]
    if sgn < 0:
        cuff_profile = list(reversed(cuff_profile))
    sks, picks = [], []
    for idx, (x_abs, r_out) in enumerate(cuff_profile):
        x = sgn * x_abs
        pl = K.plane(d, 'X', x, f'PL_COL_{idx}')
        with K.Sk(d, pl, f'SK_COL_{idx}') as s:
            s.circle((x, D.PITCH_Y, D.PITCH_Z), r_out)
        sks.append(s.feat)
        picks.append((x, D.PITCH_Y + r_out, D.PITCH_Z))
    K.loft(d, sks, 'PITCH_COLLAR_CUFF', at=picks)

    # 4. Stepped concentric inner bores using mode=K.MID (100% symmetric Left & Right!)
    pl_b1 = K.plane(d, 'X', sgn * 127.0, 'PL_BORE_OUT')
    with K.Sk(d, pl_b1, 'SK_BORE_OUT') as s:
        s.circle((sgn * 127.0, D.PITCH_Y, D.PITCH_Z), 52.0)  # +1.6 mm radial clear over PR #109 drum (r=50.4)!
    K.extrude(d, s.feat, 'CUT_BORE_NECK', 36.0, cut=True, mode=K.MID)

    # Precision clamping cup bore (|X| = 108.5..132.5, r_in = 55.90 -> 0.10 mm radial clearance + 1.0 mm split gives real clamp preload!)
    pl_b2 = K.plane(d, 'X', sgn * 120.5, 'PL_BORE_CUP')
    with K.Sk(d, pl_b2, 'SK_BORE_CUP') as s:
        s.circle((sgn * 120.5, D.PITCH_Y, D.PITCH_Z), 55.90)
    K.extrude(d, s.feat, 'CUT_BORE_CUP', 24.0, cut=True, mode=K.MID)

    # 5. Twin precision keyway pockets capturing torso_pitch_cup 0°/180° keys (|X| = 114.8..124.2, r = 57.6)
    pl_kw = K.plane(d, 'X', sgn * 119.5, 'PL_COL_KEYWAYS')
    with K.Sk(d, pl_kw, 'SK_COL_KEYWAYS') as s:
        s.rect((sgn * 119.5, D.PITCH_Y + 54.0, -2.7), (sgn * 119.5, D.PITCH_Y + 57.6, 2.7))
        s.rect((sgn * 119.5, D.PITCH_Y - 57.6, -2.7), (sgn * 119.5, D.PITCH_Y - 54.0, 2.7))
    K.extrude(d, s.feat, 'CUT_COL_KEYWAYS', 9.4, cut=True, mode=K.MID)

    # 6. Rear half ONLY: widened rounded umbilical exit arch (Y=414..436, Z=-72..-50, |X|=108.5..138.0 -> zero knife-edge lip!)
    if not is_front:
        pl_umb = K.plane(d, 'X', sgn * 123.25, 'PL_COL_UMB')
        with K.Sk(d, pl_umb, 'SK_COL_UMB') as s:
            s.poly(_rpoly_pts([
                (sgn * 123.25, 414.0, -72.0),
                (sgn * 123.25, 436.0, -72.0),
                (sgn * 123.25, 436.0, -50.0),
                (sgn * 123.25, 414.0, -50.0),
            ], [4.0] * 4), closed=True)
        K.extrude(d, s.feat, 'CUT_COL_UMBILICAL', 29.5, cut=True, mode=K.MID)

    # 7. Split into front (Z >= +0.5) or rear (Z <= -0.5) half (1.0 mm pinch gap -> positive clamping preload onto r=55.8 cup!)
    if is_front:
        pl_sp = K.plane(d, 'Z', -39.5, 'PL_COL_SPLIT')
        with K.Sk(d, pl_sp, 'SK_COL_SPLIT') as s:
            s.rect((sgn * 105.0, D.PITCH_Y - 75.0, -39.5), (sgn * 150.0, D.PITCH_Y + 75.0, -39.5))
        K.extrude(d, s.feat, 'CUT_SPLIT_HALF', 80.0, cut=True, mode=K.MID)
    else:
        pl_sp = K.plane(d, 'Z', +39.5, 'PL_COL_SPLIT')
        with K.Sk(d, pl_sp, 'SK_COL_SPLIT') as s:
            s.rect((sgn * 105.0, D.PITCH_Y - 75.0, +39.5), (sgn * 150.0, D.PITCH_Y + 75.0, +39.5))
        K.extrude(d, s.feat, 'CUT_SPLIT_HALF', 80.0, cut=True, mode=K.MID)

    # 8. Hidden M3×12 clamping hardware on the twin 8.0 mm inboard ears (|X| = 113.0, Y = PITCH_Y ± 61.4):
    #    Front half: Ø3.4 thru + uncapped Ø6.2 SHCS counterbore (Z = +6.5..+32.5 -> breaks cleanly through r=64.2 sleeve!)
    #    Rear half:  Ø4.20 M3xL6 brass blind heat-set insert bore (Z = -8.0..-0.5 -> M3×12 tip at -5.5 clears floor by 2.5 mm!)
    clamp_ys = (D.PITCH_Y + 61.4, D.PITCH_Y - 61.4)
    if is_front:
        pl_cf = K.plane(d, 'Z', 6.0, 'PL_CLAMP_THRU')
        with K.Sk(d, pl_cf, 'SK_CLAMP_THRU') as s:
            for cy in clamp_ys:
                s.circle((sgn * 113.0, cy, 6.0), 1.7)
        K.extrude(d, s.feat, 'CUT_CLAMP_M3_THRU', 14.0, cut=True, mode=K.MID)

        pl_cb = K.plane(d, 'Z', 19.5, 'PL_CLAMP_CB')
        with K.Sk(d, pl_cb, 'SK_CLAMP_CB') as s:
            for cy in clamp_ys:
                s.circle((sgn * 113.0, cy, 19.5), 3.1)
        K.extrude(d, s.feat, 'CUT_CLAMP_M3_CBORE', 26.0, cut=True, mode=K.MID)  # Z=6.5..32.5 (+5.9 mm clear of r=64.2 sleeve!)
    else:
        pl_cr = K.plane(d, 'Z', -4.0, 'PL_CLAMP_INS')
        with K.Sk(d, pl_cr, 'SK_CLAMP_INS') as s:
            for cy in clamp_ys:
                s.circle((sgn * 113.0, cy, -4.0), 2.10)  # Ø4.20 mm pilot for M3xL6 brass insert (d1=5.0, d2=4.2)!
        K.extrude(d, s.feat, 'CUT_CLAMP_M3_INSERTS', 8.0, cut=True, mode=K.MID)

    return _save_shell(sw, d, stem)


def _build_waist_half(sw, side):
    """Straight athletic V-taper Matte-Black waist front (+Z) or rear (-Z) panel (`Y = 115..278`)."""
    import swkit as K
    is_front = (side == 'front')
    stem = f'shell_waist_{side}'
    d = K.new_part(sw, SHELL_DIR / f'{stem}.SLDPRT')

    z_sgn = 1.0 if is_front else -1.0
    stations = [
        (115.0, 97.0, 103.5, 3.25),  # >= 2.0 mm clean clearance over already-printed torso_lower_truss (75, 80)!
        (278.0, 99.0, 104.0, 3.05),  # >= 1.93 mm clean clearance inside shell_chest parabolic lower flanks!
    ]
    sks, picks = [], []
    for idx, (y, rx, rz, n_exp) in enumerate(stations):
        pl = K.plane(d, 'Y', y, f'PL_W_{idx}')
        pts = _sculpted_half(y, rx, rz, z_sgn, n_exp=n_exp, n_pts=32)
        with K.Sk(d, pl, f'SK_W_{idx}') as s:
            s.poly(pts, closed=True)
        sks.append(s.feat)
        picks.append((0.0, y, z_sgn * rz))
    K.loft(d, sks, 'WAIST_SCULPTED_OUTER', at=picks)

    in_sks, in_picks = [], []
    for idx, (y, rx, rz, n_exp) in enumerate(stations):
        y_cut = y - 2.0 if idx == 0 else (y + 2.0 if idx == len(stations) - 1 else y)
        pl = K.plane(d, 'Y', y_cut, f'PL_WI_{idx}')
        pts = _sculpted_half(y_cut, rx - SHELL_T, rz - SHELL_T, z_sgn, n_exp=n_exp, n_pts=32, z_back=-z_sgn * 3.0)
        with K.Sk(d, pl, f'SK_WI_{idx}') as s:
            s.poly(pts, closed=True)
        in_sks.append(s.feat)
        in_picks.append((0.0, y_cut, z_sgn * (rz - SHELL_T)))
    _loft_cut(d, in_sks, 'WAIST_INNER_CAVITY', at=in_picks)

    # Relieved Z = ±0.40 mm side split (matches chest split -> guarantees bosses seat dead-solid before seams touch!)
    pl_wsp = K.plane(d, 'Z', 0.0, 'PL_WAIST_SPLIT')
    with K.Sk(d, pl_wsp, 'SK_WAIST_SPLIT') as s:
        s.rect((-110.0, 110.0, 0.0), (110.0, 285.0, 0.0))
    K.extrude(d, s.feat, 'CUT_WAIST_SPLIT_RELIEF', 2.0 * CHEST_SPLIT_Z, cut=True, mode=K.MID)

    if is_front:
        # Oblique North Star front vents placed at Y = 158..222 (+10 mm solid wall clear above (±64, 140) magnet bosses!)
        pl_f = K.plane(d, 'Z', 80.0, 'PL_WAIST_SLITS')
        with K.Sk(d, pl_f, 'SK_WAIST_SLITS') as s:
            for side_sgn in (-1.0, +1.0):
                for idx in range(3):
                    x_bot = side_sgn * (38.0 + idx * 10.0)
                    x_top = side_sgn * (48.0 + idx * 10.0)
                    y_bot = 158.0
                    y_top = 222.0 - idx * 7.0
                    dx_s = 1.7 * side_sgn
                    s.poly(_rpoly_pts([
                        (x_bot - dx_s, y_bot, 80.0),
                        (x_bot + dx_s, y_bot, 80.0),
                        (x_top + dx_s, y_top, 80.0),
                        (x_top - dx_s, y_top, 80.0),
                    ], [1.2] * 4), closed=True)
        K.extrude(d, s.feat, 'CUT_FRONT_SLITS', 110.0, cut=True, mode=K.MID)
    else:
        # Widened 46 × 28 mm rear XT90S finger-access bezel dead-centered on XT90S housing (0, 159)
        pl_r = K.plane(d, 'Z', -80.0, 'PL_XT90_BEZEL')
        with K.Sk(d, pl_r, 'SK_XT90_BEZEL') as s:
            s.poly(_rpoly_pts([
                (-23.0, 145.0, -80.0),
                ( 23.0, 145.0, -80.0),
                ( 23.0, 173.0, -80.0),
                (-23.0, 173.0, -80.0),
            ], [5.0] * 4), closed=True)
        K.extrude(d, s.feat, 'CUT_XT90_BEZEL', 110.0, cut=True, mode=K.MID)

    # Hidden shell-to-frame mounts matching already-printed torso_lower_truss (±64, 140, ±80):
    #   - Front waist: 2× internal Ø19 standoff bosses with Ø13.2×2.3 striker sockets + Ø10.5×3.1 N52 magnet pockets
    #   - Rear waist:  2× internal Ø13 standoff bosses + recessed rear M3 SHCS counterbores (5.0 mm clamp flange)
    _add_z_standoff_mounts(d, [(-64.0, 140.0), (64.0, 140.0)], z_sgn, is_front, f'WAIST_{side.upper()}')

    return _save_shell(sw, d, stem)


SHELL_ASM_PARTS = [
    ('shell_chest_front',              SHELL_DIR / 'shell_chest_front.SLDPRT',              None, COLOR_DARK_GREY),
    ('shell_chest_rear',               SHELL_DIR / 'shell_chest_rear.SLDPRT',               None, COLOR_DARK_GREY),
    ('shell_shoulder_yoke',            SHELL_DIR / 'shell_shoulder_yoke.SLDPRT',            None, COLOR_DARK_GREY),
    ('shell_neck_cap',                 SHELL_DIR / 'shell_neck_cap.SLDPRT',                 None, COLOR_MATTE_BLACK),
    ('shell_pitch_collar_left_front',  SHELL_DIR / 'shell_pitch_collar_left_front.SLDPRT',  None, COLOR_MATTE_BLACK),
    ('shell_pitch_collar_left_rear',   SHELL_DIR / 'shell_pitch_collar_left_rear.SLDPRT',   None, COLOR_MATTE_BLACK),
    ('shell_pitch_collar_right_front', SHELL_DIR / 'shell_pitch_collar_right_front.SLDPRT', None, COLOR_MATTE_BLACK),
    ('shell_pitch_collar_right_rear',  SHELL_DIR / 'shell_pitch_collar_right_rear.SLDPRT',  None, COLOR_MATTE_BLACK),
    ('shell_waist_front',              SHELL_DIR / 'shell_waist_front.SLDPRT',              None, COLOR_MATTE_BLACK),
    ('shell_waist_rear',               SHELL_DIR / 'shell_waist_rear.SLDPRT',               None, COLOR_MATTE_BLACK),
]


def build_all_shell(sw):
    SHELL_DIR.mkdir(parents=True, exist_ok=True)
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    parts = [
        _build_chest_half(sw, 'front'),
        _build_chest_half(sw, 'rear'),
        build_shoulder_yoke(sw),
        build_neck_cap(sw),
        build_pitch_collar_half(sw, 'left', 'front'),
        build_pitch_collar_half(sw, 'left', 'rear'),
        build_pitch_collar_half(sw, 'right', 'front'),
        build_pitch_collar_half(sw, 'right', 'rear'),
        _build_waist_half(sw, 'front'),
        _build_waist_half(sw, 'rear'),
    ]
    shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
    shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
    return parts, shell_asm


def main():
    import shutil
    waist_only = ('--waist-only' in sys.argv)
    upper_only = ('--upper-only' in sys.argv)
    yoke_collars = ('--yoke-and-collars' in sys.argv)
    collars_only = ('--collars-only' in sys.argv)
    chest_waist = ('--chest-and-waist' in sys.argv)
    chest_only = ('--chest-only' in sys.argv)
    chest_yoke = ('--chest-yoke' in sys.argv)
    iter4_all = ('--iter4-all' in sys.argv)
    shell_only = ('--shell-only' in sys.argv)
    WIP.mkdir(parents=True, exist_ok=True)
    import swkit as K
    with K.job(visible=True, log_to=WIP) as j:
        sw = j.sw
        if iter4_all:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                _build_chest_half(sw, 'rear'),
                build_shoulder_yoke(sw),
                build_pitch_collar_half(sw, 'left', 'front'),
                build_pitch_collar_half(sw, 'right', 'front'),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
            (WIP / 'chest_iter4_summary.json').write_text(json.dumps(dict(parts=parts, shell_asm=shell_asm), indent=2))
            print('ITER 4 CLASS-A BLENDED CHEST + BACKPLATE + YOKE + COLLARS COMPLETE:', json.dumps({
                'parts': [p['part'] for p in parts],
                'sizes': [p['size_mm'] for p in parts],
                'shell_err_mm': shell_asm['max_placement_err_mm'],
            }))
            return
        elif chest_yoke:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                _build_chest_half(sw, 'rear'),
                build_shoulder_yoke(sw),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
            (WIP / 'chest_iter3_summary.json').write_text(json.dumps(dict(parts=parts, shell_asm=shell_asm), indent=2))
            print('CHEST + YOKE ITER 3 COMPLETE:', json.dumps({
                'parts': [p['part'] for p in parts],
                'sizes': [p['size_mm'] for p in parts],
                'shell_err_mm': shell_asm['max_placement_err_mm'],
            }))
            return
        elif chest_only:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                _build_chest_half(sw, 'rear'),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
            (WIP / 'chest_iter2_summary.json').write_text(json.dumps(dict(parts=parts, shell_asm=shell_asm), indent=2))
            print('CHEST ITER 2 COMPLETE:', json.dumps({
                'parts': [p['part'] for p in parts],
                'sizes': [p['size_mm'] for p in parts],
                'shell_err_mm': shell_asm['max_placement_err_mm'],
            }))
            return
        elif shell_only:
            parts, shell_asm = build_all_shell(sw)
            summary = dict(parts=parts, shell_asm=shell_asm)
            (WIP / 'shell_v10_1_summary.json').write_text(json.dumps(summary, indent=2))
            print('SHELL V10.1 COMPLETE:', json.dumps({
                'parts': len(parts),
                'shell_err_mm': shell_asm['max_placement_err_mm'],
                'shell_count': shell_asm['component_count'],
            }))
            return
        elif chest_waist:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                _build_chest_half(sw, 'rear'),
                _build_waist_half(sw, 'front'),
                _build_waist_half(sw, 'rear'),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
            (WIP / 'chest_waist_v10_summary.json').write_text(json.dumps(dict(parts=parts, shell_asm=shell_asm), indent=2))
            print('PART 7 CHEST + WAIST + 10-PANEL SHELL_ASM COMPLETE:', json.dumps({
                'parts': [p['part'] for p in parts],
                'shell_err_mm': shell_asm['max_placement_err_mm'],
                'shell_count': shell_asm['component_count'],
            }))
            return
        elif collars_only:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                build_pitch_collar_half(sw, 'left', 'front'),
                build_pitch_collar_half(sw, 'left', 'rear'),
                build_pitch_collar_half(sw, 'right', 'front'),
                build_pitch_collar_half(sw, 'right', 'rear'),
            ]
            (WIP / 'collars_v10_summary.json').write_text(json.dumps(parts, indent=2))
            print('PART 6 SPLIT COLLARS COMPLETE:', json.dumps([p['part'] for p in parts]))
            return
        elif yoke_collars:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                build_shoulder_yoke(sw),
                build_neck_cap(sw),
                build_pitch_collar_half(sw, 'left', 'front'),
                build_pitch_collar_half(sw, 'left', 'rear'),
                build_pitch_collar_half(sw, 'right', 'front'),
                build_pitch_collar_half(sw, 'right', 'rear'),
            ]
            (WIP / 'yoke_collars_v10_summary.json').write_text(json.dumps(parts, indent=2))
            print('PART 5 & 6 YOKE + SPLIT COLLARS COMPLETE:', json.dumps([p['part'] for p in parts]))
            return
        elif upper_only:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                _build_chest_half(sw, 'rear'),
                build_shoulder_yoke(sw),
                build_neck_cap(sw),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
        elif waist_only:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [_build_waist_half(sw, 'front'), _build_waist_half(sw, 'rear')]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
        elif '--rear-collars-only' in sys.argv:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                build_pitch_collar_half(sw, 'left', 'rear'),
                build_pitch_collar_half(sw, 'right', 'rear'),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
        elif '--closeout-only' in sys.argv:
            SHELL_DIR.mkdir(parents=True, exist_ok=True)
            EXP_DIR.mkdir(parents=True, exist_ok=True)
            parts = [
                _build_chest_half(sw, 'front'),
                build_shoulder_yoke(sw),
                _build_waist_half(sw, 'front'),
                _build_waist_half(sw, 'rear'),
            ]
            shell_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in SHELL_ASM_PARTS]
            shell_asm = A.build_assembly(sw, SHELL_DIR / 'shell_asm.SLDASM', shell_comps)
        else:
            parts, shell_asm = build_all_shell(sw)

        robot_comps = [
            dict(key='torso_asm',       path=CAD / 'torso' / 'torso_asm.SLDASM',             matrix=None, color=None),
            dict(key='arm_left_asm',    path=CAD / 'arm' / 'arm_left_asm.SLDASM',            matrix=None, color=None),
            dict(key='arm_right_asm',   path=CAD / 'arm' / 'arm_right_asm.SLDASM',           matrix=None, color=None),
            dict(key='electronics_asm', path=CAD / 'electronics' / 'electronics_asm.SLDASM', matrix=None, color=None),
            dict(key='shell_asm',       path=SHELL_DIR / 'shell_asm.SLDASM',                 matrix=None, color=None),
        ]
        step_out = WIP / 'robot_stage1_combined.STEP'
        robot_asm = A.build_assembly(sw, CAD / 'robot.SLDASM', robot_comps, export_step_path=step_out)

    size_mb = round(step_out.stat().st_size / (1024.0 * 1024.0), 2)
    summary = dict(parts=parts, shell_asm=shell_asm, robot_asm=robot_asm, combined_step_mb=size_mb)
    (WIP / 'shell_v10_1_robot_summary.json').write_text(json.dumps(summary, indent=2))
    print('NORTH STAR SHELL V10.1 & 5-SUBASSEMBLY ROBOT COMPLETE:', json.dumps({
        'parts': len(parts),
        'shell_err_mm': shell_asm['max_placement_err_mm'],
        'robot_subassemblies': robot_asm['component_count'],
        'robot_err_mm': robot_asm['max_placement_err_mm'],
        'step_mb': size_mb,
    }))


if __name__ == '__main__':
    main()

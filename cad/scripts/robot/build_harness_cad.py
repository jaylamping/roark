"""Build 3D routed SolidWorks wire/harness CAD models (.SLDPRT + .STEP/.STL exports) in `cad/electronics/`
from `cad/scripts/robot/harness_spec.py`.

Creates 6 subsystem harness parts (one per electrical subsystem for clean color-coding in `electronics_asm.SLDASM`):
  - electronics_harness_power48v.SLDPRT    (W1, W2, W5, W5_LINK)
  - electronics_harness_arm_power.SLDPRT   (W3, W3_LINK, W4, W4_LINK, W_L_ARM_S0, W_R_ARM_S0)
  - electronics_harness_brake.SLDPRT       (W9, W10)
  - electronics_harness_power12v.SLDPRT    (W11, W12, W13, W_PI_5V, W14, W21)
  - electronics_harness_safety.SLDPRT      (W18, W18_PED, W19, W20, W18_RET, W18_RST)
  - electronics_harness_compute_can.SLDPRT (W17, W22, W23, W_USB_CAN_L, W_USB_CAN_R, W_IMU)

Each wire route is rounded at every interior waypoint using circular-arc fillets honoring `min_bend_r_mm`,
then swept in SolidWorks as a circular-profile 3D sweep along a smooth 3D curve.

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/robot/build_harness_cad.py
"""
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
CAD = REPO / 'cad'
ELEC_DIR = CAD / 'electronics'
EXP_DIR = CAD / 'exports' / 'electronics'
WIP = CAD / '_wip' / 'robot_asm'

sys.path.insert(0, str(SCRIPT_DIR))
_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
_CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(_CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(_CAD_DADDY_SW))

import harness_spec as HS


SUBSYSTEM_FILE_MAP = {
    'power_48v':    'electronics_harness_power48v',
    'arm_power':    'electronics_harness_arm_power',
    'brake':        'electronics_harness_brake',
    'power_12v_5v': 'electronics_harness_power12v',
    'safety':       'electronics_harness_safety',
    'compute_can':  'electronics_harness_compute_can',
}


def fillet_polyline(waypoints, bend_r, arc_steps=6):
    """Replace each interior corner of a 3D polyline with a tangent circular arc of radius <= bend_r."""
    pts = [np.asarray(p, dtype=np.float64) for p in waypoints]
    if len(pts) <= 2:
        return pts

    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p_prev, p_cur, p_next = pts[i - 1], pts[i], pts[i + 1]
        v1 = p_prev - p_cur
        v2 = p_next - p_cur
        l1 = float(np.linalg.norm(v1))
        l2 = float(np.linalg.norm(v2))
        if l1 < 1e-3 or l2 < 1e-3:
            continue
        u1 = v1 / l1
        u2 = v2 / l2
        dot = float(np.clip(np.dot(u1, u2), -0.9999, 0.9999))
        theta = math.acos(dot)
        if theta > math.radians(176.0) or theta < math.radians(4.0):
            out.append(p_cur)
            continue

        # Tangent distance d = R / tan(theta / 2), capped at 42% of shorter adjacent segment
        half = theta / 2.0
        max_d = 0.42 * min(l1, l2)
        d = min(bend_r / math.tan(half), max_d)
        r_eff = d * math.tan(half)
        if r_eff < 0.5:
            out.append(p_cur)
            continue

        t1 = p_cur + u1 * d
        t2 = p_cur + u2 * d
        bis = u1 + u2
        bis_n = float(np.linalg.norm(bis))
        if bis_n < 1e-6:
            out.append(p_cur)
            continue
        bis /= bis_n
        center = p_cur + bis * (r_eff / math.sin(half))

        # Interpolate circular arc from t1 to t2 around center
        a1 = t1 - center
        a2 = t2 - center
        a1_u = a1 / np.linalg.norm(a1)
        a2_u = a2 / np.linalg.norm(a2)
        arc_ang = math.acos(float(np.clip(np.dot(a1_u, a2_u), -1.0, 1.0)))
        axis = np.cross(a1_u, a2_u)
        ax_n = float(np.linalg.norm(axis))
        if ax_n < 1e-6:
            out.append(p_cur)
            continue
        axis /= ax_n
        perp = np.cross(axis, a1_u)

        for k in range(arc_steps + 1):
            ang = arc_ang * (k / arc_steps)
            arc_pt = center + r_eff * (math.cos(ang) * a1_u + math.sin(ang) * perp)
            if np.linalg.norm(arc_pt - out[-1]) > 0.25:
                out.append(arc_pt)

    if np.linalg.norm(pts[-1] - out[-1]) > 0.25:
        out.append(pts[-1])

    # Subdivide long straight spans (> 14 mm) so SolidWorks CreateSpline2 tracks straight segments
    # without cubic-spline bow/overshoot into adjacent boards or CF cross-tubes.
    dense = [out[0]]
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        seg_len = float(np.linalg.norm(b - a))
        if seg_len > 14.0:
            n_sub = max(2, int(math.ceil(seg_len / 12.0)))
            for k in range(1, n_sub):
                dense.append(a + (b - a) * (k / n_sub))
        dense.append(b)
    return dense


_SWCONST_CACHE = []


def _swconst():
    if not _SWCONST_CACHE:
        import pythoncom
        from win32com.client import gencache
        la = pythoncom.LoadTypeLib(r'C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\swconst.tlb').GetLibAttr()
        _SWCONST_CACHE.append(gencache.EnsureModule(str(la[0]), la[1], la[3], la[4]).constants)
    return _SWCONST_CACHE[0]


def add_swept_wire(d, route):
    """Create a 3D swept circular tube in SolidWorks for one route."""
    import pythoncom
    from win32com.client import VARIANT
    import swkit as K

    # Compensate ~20% SolidWorks CreateSpline2 corner-tightening with 1.30x arc radius & denser 8-step arcs
    smooth_pts = fillet_polyline(route['waypoints'], route['min_bend_r_mm'] * 1.30, arc_steps=8)
    diam_m = float(route['bundle_od_mm']) * 1e-3

    # Build a 3D sketch with tangent-continuous spline through the arc-filleted waypoints
    sm = d.SketchManager
    sm.AddToDB = True
    sm.Insert3DSketch(True)
    try:
        flat = []
        for p in smooth_pts:
            flat.extend([float(p[0]) * 1e-3, float(p[1]) * 1e-3, float(p[2]) * 1e-3])
        arr = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, flat)
        seg = sm.CreateSpline2(arr, False)
        if seg is None:
            for i in range(len(smooth_pts) - 1):
                a, b = smooth_pts[i], smooth_pts[i + 1]
                sm.CreateLine(a[0] * 1e-3, a[1] * 1e-3, a[2] * 1e-3, b[0] * 1e-3, b[1] * 1e-3, b[2] * 1e-3)
    finally:
        sm.Insert3DSketch(True)
        sm.AddToDB = False

    sk_feat = d.FeatureByPositionReverse(0)
    sk_name = f"SK_{route['id']}"
    sk_feat.Name = sk_name

    # Create circular-profile sweep feature using SolidWorks' own swconst.swFmSweep enum
    fm = d.FeatureManager
    sc = _swconst()
    d.ClearSelection2(True)
    ok_sel = d.Extension.SelectByID2(sk_name, 'SKETCH', 0.0, 0.0, 0.0, False, 4, VARIANT(pythoncom.VT_DISPATCH, None), 0)
    if not ok_sel:
        raise RuntimeError(f"Failed to select 3D sketch {sk_name}")

    sw_data = fm.CreateDefinition(sc.swFmSweep)
    if sw_data is None:
        raise RuntimeError(f"CreateDefinition(swFmSweep={sc.swFmSweep}) returned None for {route['id']}")
    sw_data.CircularProfile = True
    sw_data.CircularProfileDiameter = diam_m
    sw_data.Merge = False  # Keep each wire as a clean solid body inside its subsystem part
    feat = fm.CreateFeature(sw_data)
    if feat is None:
        raise RuntimeError(f"Circular-profile sweep failed for {route['id']} ({route['name']})")
    feat.Name = f"WIRE_{route['id']}_{route['name']}"
    return feat.Name


def build_subsystem(sw, subsystem, routes):
    import swkit as K
    stem = SUBSYSTEM_FILE_MAP[subsystem]
    d = K.new_part(sw, ELEC_DIR / f'{stem}.SLDPRT')
    feats = []
    for r in routes:
        feats.append(add_swept_wire(d, r))
    K.save(d)
    K.export(sw, d, EXP_DIR / f'{stem}.STEP')
    K.export(sw, d, EXP_DIR / f'{stem}.STL')
    errs = K.feature_errors(d)
    info = dict(
        part=stem,
        subsystem=subsystem,
        path=f'electronics/{stem}.SLDPRT',
        routes=[r['id'] for r in routes],
        bodies=len(K.solid_bodies(d)),
        bbox=[round(v, 3) for v in K.bbox(d)],
        feature_errors=errs,
    )
    K.close(sw, d)
    if errs:
        raise RuntimeError(f'Feature errors in {stem}: {errs}')
    return info


def main():
    HS.verify_spec()
    ELEC_DIR.mkdir(parents=True, exist_ok=True)
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    WIP.mkdir(parents=True, exist_ok=True)

    grouped = defaultdict(list)
    for r in HS.ROUTES:
        grouped[r['subsystem']].append(r)

    only = None
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1]

    import swkit as K
    summary = []
    with K.job(visible=True, log_to=WIP) as j:
        sw = j.sw
        for subsys, stem in SUBSYSTEM_FILE_MAP.items():
            if only and subsys != only:
                continue
            summary.append(build_subsystem(sw, subsys, grouped[subsys]))

    (WIP / 'harness_cad_summary.json').write_text(json.dumps(summary, indent=2))
    total_bodies = sum(s['bodies'] for s in summary)
    print(f'3D HARNESS CAD COMPLETE: {len(summary)} subsystem parts, {total_bodies} swept wire bodies')


if __name__ == '__main__':
    main()

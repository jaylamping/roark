"""Clean SolidWorks helper library for Clean-Sheet North Star R01-D v2.3 Left Arm (Torso Frame, mm)."""
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np

# Reuse cad/scripts/shoulder/swk.py's battle-tested SolidWorks COM primitives!
SCRIPTS_DIR = Path(__file__).resolve().parents[1]
SHOULDER_DIR = SCRIPTS_DIR / "shoulder"
REPO = SCRIPTS_DIR.parent.parent
WIP = REPO / "cad" / "_wip" / "arm_v2"
PARTS_DIR = WIP / "parts"
STL_DIR = WIP / "stl"
STEP_DIR = WIP / "step"
for _d in (PARTS_DIR, STL_DIR, STEP_DIR):
    _d.mkdir(parents=True, exist_ok=True)

if str(SHOULDER_DIR) not in sys.path:
    sys.path.insert(0, str(SHOULDER_DIR))

os.environ.setdefault("CAD_DADDY_ROOT", r"Z:\code\cad-daddy")
os.environ.setdefault("CAD_DADDY_ALLOW_UNPINNED", "1")

import swk  # noqa: E402
from swk import (  # noqa: E402
    NUL, Sk, app, bodies, edges_where, export, extrude,
    fillet, fillet_each, finish as _sw_finish, hide_planes, log, m, new_part,
    plane, rect_pts, revolve, save, sector, stamp_props, vol,
)


def close_sw():
    try:
        app().CloseAllDocuments(True)
    except Exception:
        pass
    if os.environ.get("ARM_V2_CLOSE_SW") == "1":
        _sw_finish()

from dims import PET_GF15, PITCH_Y, PITCH_Z, X_ROLL, Y_ELBOW, Y_ROLL, Z_ARM  # noqa: E402

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


def open_copy(src_path: Path, dst_path: Path):
    """Copy a saved .SLDPRT to dst_path and open it cleanly in SolidWorks."""
    sw = app()
    sw.CloseAllDocuments(True)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, dst_path)
    from win32com.client import VARIANT
    import pythoncom
    err = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    warn = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    d = sw.OpenDoc6(str(dst_path), 1, 1, "", err, warn)
    if d is None:
        raise SystemExit(f"open_copy failed: {dst_path} err={err.value}")
    log(f"open_copy {src_path.name} -> {dst_path.name}")
    return d


def delete_body(d, bname: str):
    """Delete a single solid body by name via SelectByID2 + InsertDeleteBody2."""
    d.ClearSelection2(True)
    if d.Extension.SelectByID2(bname, "SOLIDBODY", 0, 0, 0, False, 0, NUL, 0):
        d.FeatureManager.InsertDeleteBody2(False)
        d.ForceRebuild3(False)
        return True
    return False


def keep_largest_body(d):
    """Delete any sliver bodies (< 0.5 mm3) or keep only the largest solid body."""
    bs = bodies(d)
    if len(bs) <= 1:
        return
    bs_sorted = sorted(bs, key=lambda x: x[1], reverse=True)
    for bname, bvol, _ in bs_sorted[1:]:
        if bvol < 25.0:
            delete_body(d, bname)


def zsk(d, z, name, draw):
    with Sk(d, plane(d, "Z", z, f"PZ_{name}"), name) as s:
        draw(s)
    return s.feat


def xsk(d, x, name, draw):
    with Sk(d, plane(d, "X", x, f"PX_{name}"), name) as s:
        draw(s)
    return s.feat


def ysk(d, y, name, draw):
    with Sk(d, plane(d, "Y", y, f"PY_{name}"), name) as s:
        draw(s)
    return s.feat


def rev_z(d, name, prof, cx=X_ROLL, cy=Y_ROLL, radii=None, cut=False):
    """Revolve (r, z) profile around Z-axis through (cx, cy)."""
    pl = plane(d, "Y", cy, f"PRZ_{name}")
    with Sk(d, pl, name) as s:
        s.rpoly([(cx + r, cy, z) for r, z in prof], radii or [0] * len(prof))
        s.cline((cx, cy, -150.0), (cx, cy, 150.0))
    return revolve(d, s.feat, name, cut)


def rev_x(d, name, prof, cy=PITCH_Y, cz=PITCH_Z, radii=None, cut=False):
    """Revolve (r, x) profile around X-axis through (cy, cz)."""
    pl = plane(d, "Z", cz, f"PRX_{name}")
    with Sk(d, pl, name) as s:
        s.rpoly([(x, cy + r, cz) for r, x in prof], radii or [0] * len(prof))
        s.cline((0.0, cy, cz), (350.0, cy, cz))
    return revolve(d, s.feat, name, cut)


def rev_y(d, name, prof, cx=X_ROLL, cz=Z_ARM, radii=None, cut=False):
    """Revolve (r, y) profile around Y-axis through (cx, cz)."""
    pl = plane(d, "Z", cz, f"PRY_{name}")
    with Sk(d, pl, name) as s:
        s.rpoly([(cx + r, y, cz) for r, y in prof], radii or [0] * len(prof))
        s.cline((cx, -100.0, cz), (cx, 550.0, cz))
    return revolve(d, s.feat, name, cut)


def pt_z(r, deg, z, cx=X_ROLL, cy=Y_ROLL):
    t = math.radians(deg)
    return (cx + r * math.cos(t), cy + r * math.sin(t), z)


def pt_x(r, deg, x, cy=PITCH_Y, cz=PITCH_Z):
    t = math.radians(deg)
    return (x, cy + r * math.cos(t), cz + r * math.sin(t))


def pt_y(r, deg, y, cx=X_ROLL, cz=Z_ARM):
    t = math.radians(deg)
    return (cx + r * math.cos(t), y, cz + r * math.sin(t))


def radial_rect_z(r0, r1, deg, w, z, cx=X_ROLL, cy=Y_ROLL):
    t = math.radians(deg)
    u = (math.cos(t), math.sin(t), 0.0)
    v = (-math.sin(t), math.cos(t), 0.0)
    rm = 0.5 * (r0 + r1)
    cc = (cx + rm * u[0], cy + rm * u[1], z)
    return rect_pts(cc, u, v, r1 - r0, w)


def arc_band_z(d, name, r0, r1, a0, a1, z0, z1, cut=True, cx=X_ROLL, cy=Y_ROLL, n=48):
    pts = [pt_z(r1, a, z0, cx, cy) for a in np.linspace(a0, a1, n)] + \
          [pt_z(r0, a, z0, cx, cy) for a in np.linspace(a1, a0, n)]
    sk = zsk(d, z0, name, lambda s: s.poly(pts))
    return extrude(d, sk, name, abs(z1 - z0), Z if z1 >= z0 else NZ, cut=cut)


def arc_band_x(d, name, r0, r1, a0, a1, x0, x1, cut=True, cy=Y_ELBOW, cz=Z_ARM, n=48):
    pts = [pt_x(r1, a, x0, cy, cz) for a in np.linspace(a0, a1, n)] + \
          [pt_x(r0, a, x0, cy, cz) for a in np.linspace(a1, a0, n)]
    sk = xsk(d, x0, name, lambda s: s.poly(pts))
    return extrude(d, sk, name, abs(x1 - x0), X if x1 >= x0 else NX, cut=cut)


def arc_band_y(d, name, r0, r1, a0, a1, y0, y1, cut=True, cx=X_ROLL, cz=Z_ARM, n=48):
    pts = [pt_y(r1, a, y0, cx, cz) for a in np.linspace(a0, a1, n)] + \
          [pt_y(r0, a, y0, cx, cz) for a in np.linspace(a1, a0, n)]
    sk = ysk(d, y0, name, lambda s: s.poly(pts))
    return extrude(d, sk, name, abs(y1 - y0), Y if y1 >= y0 else NY, cut=cut)


def superellipse_y(y, rxp, rxm, rzp, rzm, exp_n=2.0, cx=X_ROLL, cz=Z_ARM, n=40):
    dense = []
    for i in range(720):
        a = 2.0 * math.pi * i / 720
        c, s = math.cos(a), math.sin(a)
        dense.append((
            cx + math.copysign(abs(c) ** (2.0 / exp_n), c) * (rxp if c >= 0 else rxm),
            cz + math.copysign(abs(s) ** (2.0 / exp_n), s) * (rzp if s >= 0 else rzm),
        ))
    q = np.array(dense + dense[:1])
    sl = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0.0, sl[-1], n + 1)[:-1]
    return [(float(np.interp(v, sl, q[:, 0])), y, float(np.interp(v, sl, q[:, 1]))) for v in t]


def loft_boss(d, sketches, name, start=0, end=0, merge=True):
    v0 = vol(d)
    fm = d.FeatureManager
    tries = [(start, end, merge), (start, end, not merge), (0, 0, True), (0, 0, False)]
    for st, en, mg in tries:
        d.ClearSelection2(True)
        for k in sketches:
            k.Select2(True, 1)
        f = fm.InsertProtrusionBlend2(False, True, False, 1.0, st, en, 1.0, 1.0, True, True, False, 0, 0, 0, True, mg, mg, 0)
        if f is not None:
            f.Name = name
            d.ForceRebuild3(False)
            dv = vol(d) - v0
            if dv > 0.5 or not mg:
                log(f"  {name}: lofted +{dv:.0f} mm3")
                return f
            d.EditUndo2(1)
            d.ForceRebuild3(False)
    raise SystemExit(f"{name} loft_boss failed")


def loft_cut(d, sketches, name):
    v0 = vol(d)
    fm = d.FeatureManager
    d.ClearSelection2(True)
    for k in sketches:
        k.Select2(True, 1)
    f = fm.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
    if f is None:
        raise SystemExit(f"{name} loft_cut failed (None)")
    f.Name = name
    d.ForceRebuild3(False)
    dv = v0 - vol(d)
    if dv < 0.5:
        raise SystemExit(f"{name} loft_cut removed 0 volume")
    log(f"  {name}: loft-cut -{dv:.0f} mm3")
    return f


def loft_profile_y(d, profile, name, cut=False, inset=0.0, cx=X_ROLL, cz=Z_ARM, n=40):
    """Loft a list of (y, rx+, rx-, rz+, rz-, exp_n) superellipse cross-sections (optionally inset for hollowing)."""
    sks = []
    for idx, (y, rxp, rxm, rzp, rzm, exp_n) in enumerate(profile):
        pts = superellipse_y(
            y,
            max(rxp - inset, 4.0),
            max(rxm - inset, 4.0),
            max(rzp - inset, 4.0),
            max(rzm - inset, 4.0),
            exp_n=exp_n, cx=cx, cz=cz, n=n,
        )
        sk = ysk(d, y, f"{name}_S{idx}", lambda s, p=pts: s.spline(p, closed=True))
        sks.append(sk)
    return loft_cut(d, sks, name) if cut else loft_boss(d, sks, name)


def cut_half_space(d, axis, at, keep_sign, name, span=300.0):
    """Cut everything on the -keep_sign side of plane axis=at."""
    big = 600.0
    if axis == "Z":
        sk = zsk(d, at, name, lambda s: s.poly([(-big, -big, at), (big, -big, at), (big, big, at), (-big, big, at)]))
        extrude(d, sk, name, span, NZ if keep_sign > 0 else Z, cut=True)
    elif axis == "X":
        sk = xsk(d, at, name, lambda s: s.poly([(at, -big, -big), (at, big, -big), (at, big, big), (at, -big, big)]))
        extrude(d, sk, name, span, NX if keep_sign > 0 else X, cut=True)
    else:
        sk = ysk(d, at, name, lambda s: s.poly([(-big, at, -big), (big, at, -big), (big, at, big), (-big, at, big)]))
        extrude(d, sk, name, span, NY if keep_sign > 0 else Y, cut=True)


def finish_part(d, name: str, note: str = "", export_files: bool = True):
    d.ForceRebuild3(False)
    try:
        hide_planes(d)
    except Exception as exc:
        log(f"  planes not hidden: {exc}")
    keep_largest_body(d)
    bs = bodies(d)
    if len(bs) != 1:
        raise SystemExit(f"{name}: expected 1 solid body, got {bs}")
    stamp_props(d, dict(Material="PET-GF15", Density="1.43 g/cc", Note=note))
    save(d)
    v = vol(d)
    if export_files:
        stl_p = STL_DIR / f"{name}.STL"
        step_p = STEP_DIR / f"{name}.STEP"
        export(d, stl_p)
        export(d, step_p, stl_fine=False)
        log(f"== {name}: 1 body, {v:.0f} mm3 ({v * PET_GF15:.1f} g PET-GF15) -> {stl_p.name}")
    else:
        log(f"== {name}: 1 body, {v:.0f} mm3 ({v * PET_GF15:.1f} g PET-GF15) [SLDPRT only]")
    app().CloseDoc(d.GetTitle)
    return v

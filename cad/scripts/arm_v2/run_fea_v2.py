"""Native SolidWorks Simulation FEA suite for Clean-Sheet North Star R01-D v2.3 Left Arm.

Material: Conservative as-printed Polymaker Fiberon PET-GF15 (matches repo canon in cad/scripts/shoulder/fea_shoulder.py):
  - EX = 3.5 GPa, NU = 0.36, RHO = 1430 kg/m^3
  - Bulk yield = 50.0 MPa (15% knockdown from annealed TDS)
  - Interlayer Z tensile strength = 38.0 MPa
  - Target gate: Bulk SF >= 2.0 & Layer SF >= 2.0 across all 5 structural assemblies at rated operating torque + payload!

Usage (on joey-vm):
  python run_fea_v2.py [drum] [yoke] [upper] [fore] [wrist]
"""
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pythoncom
from win32com.client import VARIANT

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from dims import *
from sw_helpers import PARTS_DIR, WIP, app, close_sw, log, swk

LOCAL_SCRATCH = Path(os.environ.get("TEMP", r"C:\Temp")) / "sw_fea_v2"
LOCAL_SCRATCH.mkdir(parents=True, exist_ok=True)
SIM_DIR = WIP / "fea"
SIM_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = SIM_DIR / "fea_v2_results.json"

EX, NU, RHO = 3.5e9, 0.36, 1430.0
YIELD_BULK_MPA = 50.0
YIELD_LAYER_MPA = 38.0

I = lambda v=0: VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, v)
NUL = swk.NUL


def call(o, n, *a):
    v = getattr(o, n)
    return v(*a) if callable(v) else v


def faces_of(d):
    return [f for b in (d.GetBodies2(0, True) or []) for f in (b.GetFaces() or [])]


def face_box_mm(f):
    b = list(call(f, "GetBox"))
    return [b[i] * 1000.0 for i in range(6)]


def select_faces_in_box(d, x0, y0, z0, x1, y1, z1, kind=None):
    out = []
    for f in faces_of(d):
        s = f.GetSurface
        if kind == "plane" and not s.IsPlane:
            continue
        if kind == "cyl" and not s.IsCylinder:
            continue
        b = face_box_mm(f)
        cx, cy, cz = 0.5 * (b[0] + b[3]), 0.5 * (b[1] + b[4]), 0.5 * (b[2] + b[5])
        if x0 <= cx <= x1 and y0 <= cy <= y1 and z0 <= cz <= z1:
            out.append(f)
    return out


def run_case(key: str, cfg: dict):
    sw = app()
    t0 = time.time()
    sw.CloseAllDocuments(True)

    src = PARTS_DIR / cfg["file"]
    # Run study on local Windows NVMe scratch (C:\Temp\sw_fea_v2) instead of Parallels Z:\ share (~10x faster .CWR I/O!)
    case_dir = LOCAL_SCRATCH / f"{key}_{time.strftime('%H%M%S')}"
    case_dir.mkdir(parents=True, exist_ok=True)
    dst = case_dir / f"{key}_{cfg['file']}"
    shutil.copy2(src, dst)

    e, w = swk.L(), swk.L()
    d = sw.OpenDoc6(str(dst), 1, 1, "", e, w)
    if d is None:
        raise SystemExit(f"{key}: OpenDoc6 failed ({e.value})")
    sw.ActivateDoc3(d.GetTitle, False, 0, swk.L())
    d.ForceRebuild3(False)

    cw = swk.session(swk.STATE).load_simulation()
    doc = cw.ActiveDoc
    sm = doc.StudyManager
    err = I()
    tag = f"{key}_{time.strftime('%H%M%S')}"
    st = sm.CreateNewStudy3(tag, 0, 0, err)
    if st is None or err.value:
        raise SystemExit(f"{key}: CreateNewStudy3 failed err={err.value}")

    # Apply conservative as-printed PET-GF15 material
    sol = st.SolidManager
    comp = sol.GetComponentAt(0, I())
    b0 = comp.GetSolidBodyAt(0, I())
    mat = b0.GetDefaultMaterial
    mat.MaterialUnits = 0
    mat.MaterialName = "PET_GF15_AS_PRINTED"
    for k, v in (("EX", EX), ("NUXY", NU), ("GXY", EX / (2 * (1 + NU))), ("DENS", RHO), ("SIGYLD", YIELD_BULK_MPA * 1e6), ("SIGXT", YIELD_BULK_MPA * 1e6)):
        mat.SetPropertyByName2(k, v, False)
    for k in range(comp.SolidBodyCount):
        comp.GetSolidBodyAt(k, I()).SetSolidBodyMaterial(mat)

    lbc = st.LoadsAndRestraintsManager

    # Fixtures
    fix_boxes = []
    for fkind, box, surf_kind in cfg["fixtures"]:
        fs = select_faces_in_box(d, *box, kind=surf_kind)
        if not fs:
            raise SystemExit(f"{key}: fixture box {box} matched 0 faces!")
        for f in fs:
            fix_boxes.append(face_box_mm(f))
        err = I()
        lbc.AddRestraint({"fixed": 0, "roller": 3, "hinge": 4}[fkind], fs, NUL, err)
        log(f"  {key} fixture ({fkind}): {len(fs)} faces, err={err.value}")
        if err.value:
            raise SystemExit(f"{key}: AddRestraint failed err={err.value}")

    # Remote loads (Force in N, Moment in N*m at application point in meters!)
    for box, surf_kind, at_mm, force_n, moment_nm in cfg["loads"]:
        fs = select_faces_in_box(d, *box, kind=surf_kind)
        if not fs:
            raise SystemExit(f"{key}: load box {box} matched 0 faces!")
        err = I()
        r = lbc.AddRemoteLoad(1, fs, 0, at_mm[0] * 1e-3, at_mm[1] * 1e-3, at_mm[2] * 1e-3, err)
        call(r, "RemoteLoadBeginEdit")
        r.ConnectionType = 1  # distributed (avoids artificial rigid-patch singularities)
        r.ForceUnit = 0
        r.MomentUnit = 0
        r.SetForceOrTranslationValues2(any(force_n), force_n[0] != 0, float(force_n[0]), force_n[1] != 0, float(force_n[1]), force_n[2] != 0, float(force_n[2]))
        r.SetMomentOrRotationValues2(any(moment_nm), moment_nm[0] != 0, float(moment_nm[0]), moment_nm[1] != 0, float(moment_nm[1]), moment_nm[2] != 0, float(moment_nm[2]))
        ok_r = call(r, "RemoteLoadEndEdit")
        log(f"  {key} remote load: {len(fs)} faces, F={force_n} N, M={moment_nm} Nm, ok={ok_r}")

    # Mesh (High quality parabolic tetrahedra; Standard mesher=0 avoids 1M-node blowup on 0.2 mm bezel grooves,
    # and SolidWorks API MinElementSize/MaxElementSize are in METERS when MesherType=1!)
    mesh = st.Mesh
    mesh.Quality = 1
    el = float(cfg.get("el", 3.5))
    min_el = float(cfg.get("min_el", max(1.5, el * 0.42)))
    for prop, val in (("MinElementSize", min_el * 1e-3), ("MaxElementSize", el * 1e-3), ("GrowthRatio", 1.6), ("MinElementsInCircle", 8)):
        try:
            setattr(mesh, prop, val)
        except Exception:
            pass
    # Prefer Standard mesher (0) first so 0.2 mm cosmetic grooves don't trigger 1M-node curvature blowup; fallback to Curvature (1) w/ meter clamp
    rc = -1
    for mt, k in ((0, 1.0), (1, 1.0), (0, 0.85), (1, 0.85)):
        try:
            mesh.MesherType = mt
            mesh.MinElementSize = (min_el * k) * 1e-3
            mesh.MaxElementSize = (el * k) * 1e-3
        except Exception:
            pass
        rc = st.CreateMesh(0, el * k, el * k * 0.05)
        if not rc:
            break
    if rc:
        raise SystemExit(f"{key}: CreateMesh failed rc={rc}")
    log(f"  {key} meshed: {mesh.NodeCount} nodes, {mesh.ElementCount} elements (mt={mt}, el={el:.1f}, min_el={min_el:.1f} mm)")

    # Solve
    rc = call(st, "RunAnalysis")
    if rc:
        raise SystemExit(f"{key}: RunAnalysis failed rc={rc}")
    res = st.Results
    if res is None:
        raise SystemExit(f"{key}: no results object")

    # Fast vectorized nodal position + stress extraction (use <0.1s GetMinMaxStress fallback if mesh > 350k nodes to avoid COM marshaling stall!)
    t_post = time.time()
    if int(mesh.NodeCount) > 350000:
        mm_vm = res.GetMinMaxStress(9, 0, 1, NUL, 3, I())
        arr_vm = mm_vm[0] if isinstance(mm_vm, tuple) else mm_vm
        vm_raw = float(arr_vm[3])
        vm_away = vm_raw
        p999 = vm_raw
        peak_xyz = [0.0, 0.0, 0.0]
        la = cfg.get("layer_axis", 2)
        mm_la = res.GetMinMaxStress(la, 0, 1, NUL, 3, I())
        arr_la = mm_la[0] if isinstance(mm_la, tuple) else mm_la
        lay_away = max(float(arr_la[3]), 0.0)
        log(f"  {key} fast GetMinMaxStress (>350k nodes) finished in {time.time() - t_post:.2f} s")
    else:
        raw_n = call(mesh, "GetNodes")
        raw_n = np.asarray(raw_n[0] if isinstance(raw_n, tuple) and len(raw_n) == 2 else raw_n, dtype=np.float64).reshape(-1, 4)
        nids = raw_n[:, 0].astype(np.int64)
        n_order = np.argsort(nids)
        nids_s = nids[n_order]
        nxyz_s = raw_n[n_order, 1:] * 1000.0

        raw_s = res.GetStress(0, 1, NUL, 3, I())
        s = np.asarray(raw_s[0] if isinstance(raw_s, tuple) and len(raw_s) == 2 else raw_s, dtype=np.float64).reshape(-1, 12)
        idx_map = np.searchsorted(nids_s, s[:, 0].astype(np.int64))
        pos = nxyz_s[idx_map]
        vm = s[:, 10]  # von Mises (MPa)
        log(f"  {key} post-proc extracted {len(s)} stress rows in {time.time() - t_post:.1f} s")
        la = cfg.get("layer_axis", 2)
        s_layer = np.maximum(s[:, 1 + la], 0.0)  # tensile stress across layer planes (MPa)

        in_fix = np.zeros(len(pos), dtype=bool)
        pad = 4.0
        for bx0, by0, bz0, bx1, by1, bz1 in fix_boxes:
            in_fix |= (
                (pos[:, 0] >= bx0 - pad) & (pos[:, 0] <= bx1 + pad) &
                (pos[:, 1] >= by0 - pad) & (pos[:, 1] <= by1 + pad) &
                (pos[:, 2] >= bz0 - pad) & (pos[:, 2] <= bz1 + pad)
            )
        away = ~in_fix
        vm_raw = float(vm.max())
        if np.any(away):
            idx_a = np.where(away)[0]
            i_pk = idx_a[int(np.argmax(vm[away]))]
            vm_away = float(vm[i_pk])
            peak_xyz = [round(float(v), 1) for v in pos[i_pk]]
            lay_away = float(s_layer[away].max())
        else:
            vm_away = vm_raw
            peak_xyz = [round(float(v), 1) for v in pos[int(np.argmax(vm))]]
            lay_away = float(s_layer.max())
        p999 = float(np.percentile(vm[away] if np.any(away) else vm, 99.9))

    sf_bulk = YIELD_BULK_MPA / max(vm_away, 1e-6)
    sf_layer = YIELD_LAYER_MPA / max(lay_away, 1e-6)
    max_disp_mm = 0.0
    try:
        raw_d = res.GetDisplacement(0, 1, NUL, 0, I())
        da = np.array(raw_d[0] if isinstance(raw_d, tuple) and len(raw_d) == 2 else raw_d, float).reshape(-1, 5)
        max_disp_mm = float(da[:, 4].max()) * 1000.0
    except Exception:
        pass

    row = dict(
        case=key,
        file=cfg["file"],
        nodes=int(mesh.NodeCount),
        elements=int(mesh.ElementCount),
        vm_raw_mpa=round(vm_raw, 2),
        vm_p999_mpa=round(p999, 2),
        vm_away_mpa=round(vm_away, 2),
        peak_xyz_mm=peak_xyz,
        layer_tensile_mpa=round(lay_away, 2),
        sf_bulk=round(sf_bulk, 2),
        sf_layer=round(sf_layer, 2),
        max_disp_mm=round(max_disp_mm, 3),
        pass_sf2=(sf_bulk >= 2.0 and sf_layer >= 2.0),
        elapsed_s=round(time.time() - t0, 1),
    )
    log(f"== FEA {key}: VM_away={row['vm_away_mpa']} MPa (SF_bulk={row['sf_bulk']}), Layer={row['layer_tensile_mpa']} MPa (SF_layer={row['sf_layer']}), disp={row['max_disp_mm']} mm -> {'PASS' if row['pass_sf2'] else 'CHECK'}")
    sw.CloseAllDocuments(True)
    # Clean up huge local .CWR scratch directory on C:\Temp
    shutil.rmtree(case_dir, ignore_errors=True)
    return row


CASES = {
    "drum": dict(
        file="arm_v2_shoulder_drum_left.SLDPRT",
        el=3.5,
        layer_axis=2,  # prints along Z
        fixtures=[
            ("fixed", (PAD_X0 - 1.0, PITCH_Y - 25.0, -25.0, PAD_X0 + 1.0, PITCH_Y + 25.0, 25.0), "plane"),
        ],
        loads=[
            # Roll RS03 lip at Z=28..36.5: rated 20 N.m pitch (MX) + 20 N.m roll (MZ) + 50 N gravity (-Y)
            ((X_ROLL - 54.0, Y_ROLL - 54.0, DRUM_LIP_Z0 - 1.0, X_ROLL + 54.0, Y_ROLL + 54.0, DRUM_LIP_Z1 + 1.0),
             "plane", (X_ROLL, Y_ROLL, 32.0), (0.0, -50.0, 0.0), (20.0, 0.0, 20.0)),
        ],
    ),
    "yoke": dict(
        file="FEA_V2_YOKE.SLDPRT",
        el=4.8,
        layer_axis=1,  # prints upright along Y
        fixtures=[
            ("fixed", (X_ROLL - 24.0, Y_ROLL - 24.0, ROLL_OUT_Z - 1.0, X_ROLL + 24.0, Y_ROLL + 24.0, ROLL_OUT_Z + 1.0), "plane"),
            ("hinge", (X_ROLL - 28.0, Y_ROLL - 28.0, -47.0, X_ROLL + 28.0, Y_ROLL + 28.0, -38.5), "cyl"),
        ],
        loads=[
            # Inverted yaw RS02 output bulkhead (Y = 362..371): 20 N.m roll (MZ) + 17 N.m yaw (MY) + 50 N gravity (-Y)
            ((X_ROLL - 22.0, YAW_BULKHEAD_Y0 - 1.0, -22.0, X_ROLL + 22.0, YAW_BULKHEAD_Y1 + 1.0, 22.0),
             "plane", (X_ROLL, YAW_RS02_OUT_Y, 0.0), (0.0, -50.0, 0.0), (0.0, 17.0, 20.0)),
        ],
    ),
    "upper": dict(
        file="FEA_V2_UPPER.SLDPRT",
        el=3.5,
        layer_axis=2,  # prints flat on Z split plane -> glass fibers run along arm length Y!
        fixtures=[
            ("fixed", (X_ROLL - 42.0, 316.0, -42.0, X_ROLL + 42.0, 324.0, 42.0), "plane"),
        ],
        loads=[
            # Elbow RS02 mounting rib (X = 194..201): 17 N.m elbow (MX) + 17 N.m yaw (MY) + 35 N forearm/payload (-Y)
            ((ELBOW_RING_X0 - 1.0, Y_ELBOW - 40.0, -40.0, ELBOW_RING_X1 + 1.0, Y_ELBOW + 40.0, 40.0),
             "plane", (X_ROLL, Y_ELBOW, 0.0), (0.0, -35.0, 0.0), (17.0, 17.0, 0.0)),
        ],
    ),
    "fore": dict(
        file="FEA_V2_FORE.SLDPRT",
        el=3.5,
        layer_axis=0,  # prints flat on X split plane -> glass fibers run along forearm length Y!
        fixtures=[
            ("fixed", (ELBOW_RS02_OUT_X - 1.0, Y_ELBOW - 22.0, -22.0, ELBOW_RS02_OUT_X + 1.0, Y_ELBOW + 22.0, 22.0), "plane"),
            ("hinge", (168.5, Y_ELBOW - 28.0, -28.0, 177.0, Y_ELBOW + 28.0, 28.0), "cyl"),
        ],
        loads=[
            # Lower wrist stub rim (Y = 41..49): 17 N.m elbow torque (MX) + 25 N payload at wrist (Y=-15.14)
            ((X_ROLL - 35.0, 41.0, -35.0, X_ROLL + 35.0, 49.0, 35.0),
             "plane", (X_ROLL, Y_WRIST, 0.0), (0.0, 0.0, 25.0), (17.0, 7.0, 0.0)),
        ],
    ),
    "wrist": dict(
        file="FEA_V2_WRIST.SLDPRT",
        el=2.8,
        layer_axis=1,  # prints upright along Y
        fixtures=[
            ("fixed", (X_ROLL - 20.0, RS00_OUT_Y - 1.0, -20.0, X_ROLL + 20.0, RS00_OUT_Y + 1.0, 20.0), "plane"),
            ("hinge", (X_ROLL - 28.0, 12.0, -28.0, X_ROLL + 28.0, 39.0, 28.0), "cyl"),
        ],
        loads=[
            # Hand mount face (Y = -15.14): 14 N.m RS00 peak stall torque (MY) + 25 N lateral hand load (+Z)
            ((X_ROLL - 35.0, WRIST_CUFF_Y0 - 1.0, -35.0, X_ROLL + 35.0, WRIST_CUFF_Y0 + 3.0, 35.0),
             "plane", (X_ROLL, WRIST_CUFF_Y0, 0.0), (0.0, -25.0, 25.0), (0.0, 14.0, 0.0)),
        ],
    ),
}


def main():
    sel = sys.argv[1:] or list(CASES.keys())
    results = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    try:
        for k in sel:
            log(f"\n==== FEA v2.3: {k} ====")
            results[k] = run_case(k, CASES[k])
            OUT_JSON.write_text(json.dumps(results, indent=2))
    finally:
        close_sw()


if __name__ == "__main__":
    main()

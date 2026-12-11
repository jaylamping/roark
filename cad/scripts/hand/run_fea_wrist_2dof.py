"""Native SolidWorks Simulation Free-Body Diagram FEA suite for the v3 2-DOF Hollow U-Joint Wrist.

Uses run_fea_v2.py's proven 12-column GetStress(0, 1, NUL, 3) & 5-column GetDisplacement(0, 1, NUL, 0) parsers
with verified mm-unit AddRemoteLoad coordinates (LocationUnit=1) and physically accurate FBD load paths:
  - Materials:
      * hand_wrist_base_yoke_left & hand_wrist_palm_yoke_left: conservative as-printed PET-GF15
        (EX = 3.5 GPa, NU = 0.36, RHO = 1430 kg/m^3, Bulk yield = 50.0 MPa, Interlayer tensile Y = 38.0 MPa)
      * hand_wrist_spider_ring: CNC 6061-T6 Aluminum
        (EX = 69.0 GPa, NU = 0.33, RHO = 2700 kg/m^3, Yield = 276.0 MPa, isotropic)
  - Pass marks (hand_requirements.md WRIST_PAYLOAD):
      * PET-GF15 printed parts: Bulk SF >= 2.0, Layer SF >= 1.5
      * 6061-T6 CNC spider:     Bulk SF >= 2.0
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS_DIR = HERE.parent
ARM_V2_DIR = SCRIPTS_DIR / "arm_v2"
for _p in (str(ARM_V2_DIR), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dims as D  # noqa: E402
import run_fea_v2 as FEA  # noqa: E402
import solve_wrist_2dof as W  # noqa: E402
import swk  # noqa: E402

REPO = SCRIPTS_DIR.parent.parent
W_WIP = REPO / "cad" / "_wip" / "wrist_2dof"
SIM_DIR = REPO / "cad" / "_sim" / "hand"
SIM_DIR.mkdir(parents=True, exist_ok=True)
FEA.PARTS_DIR = W_WIP / "parts"
FEA.SIM_DIR = SIM_DIR
FEA.OUT_JSON = SIM_DIR / "fea_wrist_2dof_results.json"

X0 = D.X_ROLL     # 206.0
Y_UJ = W.Y_UJ     # -36.0
UJ_PT = (X0, Y_UJ, 0.0)

# True neutral peak Pitch stall rod force: 1.39 N.m / 0.017 m = 81.8 N per rod (163.5 N total -> 2.29 N.m Pitch)
F_NEUT = 81.8

CASES = {
    "base_yoke_fbd_stall": dict(
        file="hand_wrist_base_yoke_left.SLDPRT",
        el=3.0,
        min_el=1.5,
        layer_axis=1,  # Y-up print orientation
        material="PET-GF15",
        fixtures=[
            ("fixed", (X0 - 34, -15.6, -34, X0 + 34, -14.6, 34), "plane"),
        ],
        loads=[
            # Apply each bearing reaction at its OWN MR84ZZ bearing seat center (X0 +- 12.7) — ZERO fake 12.5 mm cantilever!
            # 240 N corner axial pull + 14.7 N payload + 0.50 N.m yaw torsion as +-20 N Z-couple across 25.4 mm span!
            ((X0 - 14.4, Y_UJ - 4.3, -4.3, X0 - 11.1, Y_UJ + 4.3, 4.3), "cyl", (X0 - 12.7, Y_UJ, 0.0), (0.0, -120.0, 7.35 + 20.0), (0.0, 0.0, 0.0)),
            ((X0 + 11.1, Y_UJ - 4.3, -4.3, X0 + 14.4, Y_UJ + 4.3, 4.3), "cyl", (X0 + 12.7, Y_UJ, 0.0), (0.0, -120.0, 7.35 - 20.0), (0.0, 0.0, 0.0)),
        ],
    ),
    "palm_yoke_ear_stall": dict(
        file="hand_wrist_palm_yoke_left.SLDPRT",
        el=2.6,
        min_el=1.3,
        layer_axis=1,
        material="PET-GF15",
        fixtures=[
            ("fixed", (X0 - 30, -59.0, -11, X0 + 30, -58.0, 11), "plane"),
        ],
        loads=[
            # True neutral peak Pitch stall FBD (81.8 N/rod -> 2.29 N.m Pitch) on M3 stud bores at true ball centers (+-15.5, Y_UJ, +14.0)
            ((X0 - 12.7, Y_UJ - 1.8, 12.2, X0 - 7.8, Y_UJ + 1.8, 15.8), "cyl", (X0 - 15.5, Y_UJ, 14.0), (0.0, F_NEUT, 0.0), (0.0, 0.0, 0.0)),
            ((X0 + 7.8, Y_UJ - 1.8, 12.2, X0 + 12.7, Y_UJ + 1.8, 15.8), "cyl", (X0 + 15.5, Y_UJ, 14.0), (0.0, F_NEUT, 0.0), (0.0, 0.0, 0.0)),
            # Balancing U-joint Deviation MR84ZZ reactions at EACH bearing's OWN center (Z = +-13.3) + +-19 N X-couple for 0.50 N.m yaw!
            ((X0 - 4.3, Y_UJ - 4.3, -15.0, X0 + 4.3, Y_UJ + 4.3, -11.7), "cyl", (X0, Y_UJ, -13.3), (+19.0, -F_NEUT, 7.35), (0.0, 0.0, 0.0)),
            ((X0 - 4.3, Y_UJ - 4.3, 11.7, X0 + 4.3, Y_UJ + 4.3, 15.0), "cyl", (X0, Y_UJ, +13.3), (-19.0, -F_NEUT, 7.35), (0.0, 0.0, 0.0)),
        ],
    ),
    "spider_6061_fbd_stall": dict(
        file="hand_wrist_spider_ring.SLDPRT",
        el=1.8,
        min_el=0.9,
        layer_axis=1,
        material="6061-T6",
        fixtures=[
            ("fixed", (X0 - 10.0, Y_UJ - 2.3, -2.3, X0 - 5.2, Y_UJ + 2.3, 2.3), "cyl"),
            ("fixed", (X0 + 5.2, Y_UJ - 2.3, -2.3, X0 + 10.0, Y_UJ + 2.3, 2.3), "cyl"),
        ],
        loads=[
            ((X0 - 2.3, Y_UJ - 2.3, -10.0, X0 + 2.3, Y_UJ + 2.3, -5.2), "cyl", (X0, Y_UJ, -7.5), (+33.0, -120.0, 7.35), (0.0, 0.0, 0.0)),
            ((X0 - 2.3, Y_UJ - 2.3, 5.2, X0 + 2.3, Y_UJ + 2.3, 10.0), "cyl", (X0, Y_UJ, +7.5), (-33.0, -120.0, 7.35), (0.0, 0.0, 0.0)),
        ],
    ),
}


def run_case_verified(key: str, cfg: dict) -> dict:
    t0 = time.time()
    sw = swk.session(swk.STATE).sw
    src = FEA.PARTS_DIR / cfg["file"]
    case_dir = FEA.LOCAL_SCRATCH / f"{key}_{time.strftime('%H%M%S')}"
    case_dir.mkdir(parents=True, exist_ok=True)
    dst = case_dir / f"{key}_{cfg['file']}"
    shutil.copy2(src, dst)

    e, w = swk.L(), swk.L()
    d = sw.OpenDoc6(str(dst), 1, 1, "", e, w)
    sw.ActivateDoc3(d.GetTitle, False, 0, swk.L())
    d.ForceRebuild3(False)

    cw = swk.session(swk.STATE).load_simulation()
    doc = cw.ActiveDoc
    sm = doc.StudyManager
    err = FEA.I()
    st = sm.CreateNewStudy3(f"{key}_{time.strftime('%H%M%S')}", 0, 0, err)

    sol = st.SolidManager
    comp = sol.GetComponentAt(0, FEA.I())
    b0 = comp.GetSolidBodyAt(0, FEA.I())
    mat = b0.GetDefaultMaterial
    mat.MaterialUnits = 0
    mat.MaterialName = cfg["material"]
    for k, v in (("EX", FEA.EX), ("NUXY", FEA.NU), ("GXY", FEA.EX / (2 * (1 + FEA.NU))),
                 ("DENS", FEA.RHO), ("SIGYLD", FEA.YIELD_BULK_MPA * 1e6), ("SIGXT", FEA.YIELD_BULK_MPA * 1e6)):
        mat.SetPropertyByName2(k, v, False)
    for k in range(comp.SolidBodyCount):
        comp.GetSolidBodyAt(k, FEA.I()).SetSolidBodyMaterial(mat)

    lbc = st.LoadsAndRestraintsManager
    fix_boxes = []
    for fkind, box, surf_kind in cfg["fixtures"]:
        fs = FEA.select_faces_in_box(d, *box, kind=surf_kind)
        if not fs:
            raise SystemExit(f"{key}: fixture box {box} matched 0 faces!")
        for f in fs:
            fix_boxes.append(FEA.face_box_mm(f))
        err = FEA.I()
        lbc.AddRestraint({"fixed": 0, "roller": 3, "hinge": 4}[fkind], fs, FEA.NUL, err)
        FEA.log(f"  {key} fixture ({fkind}): {len(fs)} faces, err={err.value}")

    for box, surf_kind, at_mm, force_n, moment_nm in cfg["loads"]:
        fs = FEA.select_faces_in_box(d, *box, kind=surf_kind)
        if not fs:
            raise SystemExit(f"{key}: load box {box} matched 0 faces!")
        err = FEA.I()
        # SolidWorks 2026 AddRemoteLoad uses LocationUnit=1 (mm) in mm-unit parts
        r = lbc.AddRemoteLoad(1, fs, 0, float(at_mm[0]), float(at_mm[1]), float(at_mm[2]), err)
        FEA.call(r, "RemoteLoadBeginEdit")
        r.ConnectionType = 1
        r.ForceUnit = 0
        r.MomentUnit = 0
        r.SetForceOrTranslationValues2(any(force_n), force_n[0] != 0, float(force_n[0]), force_n[1] != 0, float(force_n[1]), force_n[2] != 0, float(force_n[2]))
        r.SetMomentOrRotationValues2(any(moment_nm), moment_nm[0] != 0, float(moment_nm[0]), moment_nm[1] != 0, float(moment_nm[1]), moment_nm[2] != 0, float(moment_nm[2]))
        ok_r = FEA.call(r, "RemoteLoadEndEdit")
        FEA.log(f"  {key} remote load: {len(fs)} faces, at_mm={at_mm}, F={force_n} N, M={moment_nm} Nm, ok={ok_r}")

    mesh = st.Mesh
    mesh.Quality = 1
    el, min_el = float(cfg["el"]), float(cfg["min_el"])
    rc = -1
    for mt, k in ((0, 1.0), (1, 1.0), (0, 0.85), (1, 0.85)):
        try:
            mesh.MesherType = mt
            mesh.MinElementSize = (min_el * k) * 1e-3
            mesh.MaxElementSize = (el * k) * 1e-3
            mesh.GrowthRatio = 1.6
            mesh.MinElementsInCircle = 8
        except Exception:
            pass
        rc = st.CreateMesh(0, el * k, el * k * 0.05)
        if not rc:
            break
    if rc:
        raise SystemExit(f"{key}: CreateMesh failed rc={rc}")
    FEA.log(f"  {key} meshed: {mesh.NodeCount} nodes, {mesh.ElementCount} elements (mt={mt})")

    rc = FEA.call(st, "RunAnalysis")
    if rc:
        raise SystemExit(f"{key}: RunAnalysis failed rc={rc}")

    res = st.Results
    # Exact proven 12-column GetStress(0, 1, NUL, 3) & node-lookup parser from run_fea_v2.py!
    raw_n = FEA.call(mesh, "GetNodes")
    raw_n = np.asarray(raw_n[0] if isinstance(raw_n, tuple) and len(raw_n) == 2 else raw_n, dtype=np.float64).reshape(-1, 4)
    nids = raw_n[:, 0].astype(np.int64)
    n_order = np.argsort(nids)
    nids_s = nids[n_order]
    nxyz_s = raw_n[n_order, 1:] * 1000.0

    raw_s = res.GetStress(0, 1, FEA.NUL, 3, FEA.I())
    s = np.asarray(raw_s[0] if isinstance(raw_s, tuple) and len(raw_s) == 2 else raw_s, dtype=np.float64).reshape(-1, 12)
    idx_map = np.searchsorted(nids_s, s[:, 0].astype(np.int64))
    pos = nxyz_s[idx_map]
    vm = s[:, 10]  # von Mises (MPa)
    la = int(cfg.get("layer_axis", 1))
    s_layer = np.maximum(s[:, 1 + la], 0.0)  # tensile stress across Y layer planes (MPa)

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
        p999 = float(np.percentile(vm[away], 99.9))
    else:
        i_pk = int(np.argmax(vm))
        vm_away = vm_raw
        peak_xyz = [round(float(v), 1) for v in pos[i_pk]]
        lay_away = float(s_layer.max())
        p999 = float(np.percentile(vm, 99.9))

    # Proven 5-column GetDisplacement(0, 1, NUL, 0) parser -> max resultant disp in mm
    max_disp_mm = None
    try:
        raw_d = res.GetDisplacement(0, 1, FEA.NUL, 0, FEA.I())
        da = np.asarray(raw_d[0] if isinstance(raw_d, tuple) and len(raw_d) == 2 else raw_d, dtype=np.float64).reshape(-1, 5)
        max_disp_mm = round(float(da[:, 4].max()) * 1000.0, 4)
    except Exception as ex:
        FEA.log(f"  [warn] GetDisplacement failed: {ex}")
        max_disp_mm = None

    sf_bulk = round(FEA.YIELD_BULK_MPA / max(vm_away, 1e-6), 2)
    sf_layer = round(FEA.YIELD_LAYER_MPA / max(lay_away, 1e-6), 2) if lay_away > 1e-3 else 99.0
    sw.CloseDoc(d.GetTitle)
    out = dict(
        case=key,
        file=cfg["file"],
        material=cfg["material"],
        nodes=int(mesh.NodeCount),
        elements=int(mesh.ElementCount),
        vm_raw_mpa=round(vm_raw, 2),
        vm_p999_mpa=round(p999, 2),
        vm_away_mpa=round(vm_away, 2),
        peak_xyz_mm=peak_xyz,
        layer_tensile_mpa=round(lay_away, 2),
        sf_bulk=sf_bulk,
        sf_layer=sf_layer,
        max_disp_mm=max_disp_mm,
        pass_wrist_gate=bool(sf_bulk >= 2.0 and sf_layer >= 1.5),
        elapsed_s=round(time.time() - t0, 1),
    )
    FEA.log(f"== FEA {key}: VM_away={vm_away:.2f} MPa (SF_bulk={sf_bulk}), Layer={lay_away:.2f} MPa (SF_layer={sf_layer}), disp={max_disp_mm} mm, pk={peak_xyz} -> {'PASS' if out['pass_wrist_gate'] else 'FAIL'}")
    return out


def main():
    sel = sys.argv[1:] or list(CASES.keys())
    results = {}
    try:
        for k in sel:
            cfg = CASES[k]
            mat = cfg["material"]
            if mat == "6061-T6":
                FEA.EX, FEA.NU, FEA.RHO = 69.0e9, 0.33, 2700.0
                FEA.YIELD_BULK_MPA, FEA.YIELD_LAYER_MPA = 276.0, 276.0
            else:
                FEA.EX, FEA.NU, FEA.RHO = 3.5e9, 0.36, 1430.0
                FEA.YIELD_BULK_MPA, FEA.YIELD_LAYER_MPA = 50.0, 38.0
            FEA.log(f"\n==== FEA WRIST 2-DOF v3 ({mat}): {k} ====")
            results[k] = run_case_verified(k, cfg)
        out_txt = json.dumps(results, indent=2) + "\n"
        FEA.OUT_JSON.write_text(out_txt, encoding="utf8", newline="\n")
        review_json = REPO / "cad" / "reviews" / "hand" / "20261211_wrist-2dof" / "fea_wrist_2dof_results.json"
        review_json.write_text(out_txt, encoding="utf8", newline="\n")
        FEA.log(f"\nFEA WRIST 2-DOF v3 COMPLETE -> {FEA.OUT_JSON}")
    finally:
        FEA.close_sw()


if __name__ == "__main__":
    main()

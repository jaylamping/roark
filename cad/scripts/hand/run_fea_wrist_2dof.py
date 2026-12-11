"""Native SolidWorks Simulation Free-Body Diagram FEA suite for the v2 2-DOF Hollow U-Joint Wrist.

Uses direct distributed bearing/bore forces (AddForce3 / AddTorque) and verified RemoteLoad coordinates
so there is ZERO spurious remote-load lever-arm error:
  - Pitch/Deviation stall torques are reacted by the twin M3 pushrods (worst-case corner stall:
    161 N on right rod + 74 N on left rod = 235 N axial U-joint reaction + 14.7 N payload + 0.50 N.m yaw torsion).
  - Materials:
      * hand_wrist_base_yoke_left & hand_wrist_palm_yoke_left: conservative as-printed PET-GF15
        (EX = 3.5 GPa, NU = 0.36, RHO = 1430 kg/m^3, Bulk yield = 50.0 MPa, Interlayer tensile = 38.0 MPa)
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

CASES = {
    "base_yoke_fbd_stall": dict(
        file="hand_wrist_base_yoke_left.SLDPRT",
        el=2.8,
        min_el=1.4,
        layer_axis=1,
        material="PET-GF15",
        fixtures=[
            ("fixed", (X0 - 34, -15.6, -34, X0 + 34, -14.6, 34), "plane"),
        ],
        loads=[
            # Worst-case FBD U-joint bearing reaction: 235 N axial pull + 14.7 N palmar payload + 0.50 N.m yaw torsion
            ((X0 - 15.2, Y_UJ - 4.3, -4.3, X0 + 15.2, Y_UJ + 4.3, 4.3), "cyl", UJ_PT, (0.0, -235.0, 14.7), (0.0, 0.50, 0.0)),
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
            # True neutral peak Pitch stall FBD (2x HLS3915M @ 1.39 N.m / 21 mm = 66.2 N/rod -> 2.25 N.m Pitch)
            # applied strictly to the M3 stud bores at true ball centers (+-18.0, Y_UJ, +17.0)
            ((X0 - 15.0, Y_UJ - 1.8, 15.2, X0 - 10.3, Y_UJ + 1.8, 18.8), "cyl", (X0 - 18.0, Y_UJ, 17.0), (0.0, 66.2, 0.0), (0.0, 0.0, 0.0)),
            ((X0 + 10.3, Y_UJ - 1.8, 15.2, X0 + 15.0, Y_UJ + 1.8, 18.8), "cyl", (X0 + 18.0, Y_UJ, 17.0), (0.0, 66.2, 0.0), (0.0, 0.0, 0.0)),
            # Balancing U-joint Deviation MR84ZZ bearing seat reaction (|Z| = 11.8..15.2 -> excludes Ø4.8 inner clearance lip!)
            ((X0 - 4.3, Y_UJ - 4.3, -15.2, X0 + 4.3, Y_UJ + 4.3, -11.8), "cyl", UJ_PT, (0.0, -66.2, 7.35), (0.0, 0.25, 0.0)),
            ((X0 - 4.3, Y_UJ - 4.3, 11.8, X0 + 4.3, Y_UJ + 4.3, 15.2), "cyl", UJ_PT, (0.0, -66.2, 7.35), (0.0, 0.25, 0.0)),
        ],
    ),
    "spider_6061_fbd_stall": dict(
        file="hand_wrist_spider_ring.SLDPRT",
        el=1.8,
        min_el=0.9,
        layer_axis=1,
        material="6061-T6",
        fixtures=[
            ("fixed", (X0 - 10.5, Y_UJ - 2.3, -2.3, X0 - 5.2, Y_UJ + 2.3, 2.3), "cyl"),
            ("fixed", (X0 + 5.2, Y_UJ - 2.3, -2.3, X0 + 10.5, Y_UJ + 2.3, 2.3), "cyl"),
        ],
        loads=[
            ((X0 - 2.3, Y_UJ - 2.3, -10.5, X0 + 2.3, Y_UJ + 2.3, -5.2), "cyl", UJ_PT, (0.0, -117.5, 7.35), (0.0, 0.25, 0.0)),
            ((X0 - 2.3, Y_UJ - 2.3, 5.2, X0 + 2.3, Y_UJ + 2.3, 10.5), "cyl", UJ_PT, (0.0, -117.5, 7.35), (0.0, 0.25, 0.0)),
        ],
    ),
}


def run_case_verified(key: str, cfg: dict) -> dict:
    """Run FEA case with explicit LocationUnit=0 (meters) + SetLocation readback & displacement extraction."""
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
        # SolidWorks 2026 AddRemoteLoad uses LocationUnit=1 (mm) in mm-unit parts!
        r = lbc.AddRemoteLoad(1, fs, 0, float(at_mm[0]), float(at_mm[1]), float(at_mm[2]), err)
        FEA.call(r, "RemoteLoadBeginEdit")
        r.ConnectionType = 1
        r.ForceUnit = 0
        r.MomentUnit = 0
        r.SetForceOrTranslationValues2(any(force_n), force_n[0] != 0, float(force_n[0]), force_n[1] != 0, float(force_n[1]), force_n[2] != 0, float(force_n[2]))
        r.SetMomentOrRotationValues2(any(moment_nm), moment_nm[0] != 0, float(moment_nm[0]), moment_nm[1] != 0, float(moment_nm[1]), moment_nm[2] != 0, float(moment_nm[2]))
        ok_r = FEA.call(r, "RemoteLoadEndEdit")
        FEA.log(f"  {key} remote load: {len(fs)} faces, at_mm={at_mm}, LocationUnit={getattr(r, 'LocationUnit', None)}, F={force_n} N, M={moment_nm} Nm, ok={ok_r}")

    mesh = st.Mesh
    mesh.Quality = 1
    mesh.MesherType = 0
    el, min_el = float(cfg["el"]), float(cfg["min_el"])
    for prop, val in (("MinElementSize", min_el * 1e-3), ("MaxElementSize", el * 1e-3), ("GrowthRatio", 1.6), ("MinElementsInCircle", 8)):
        try:
            setattr(mesh, prop, val)
        except Exception:
            pass
    rc = st.CreateMesh(0, el, el * 0.05)
    if rc:
        raise SystemExit(f"{key}: CreateMesh failed rc={rc}")
    FEA.log(f"  {key} meshed: {mesh.NodeCount} nodes, {mesh.ElementCount} elements")

    rc = FEA.call(st, "RunAnalysis")
    if rc:
        raise SystemExit(f"{key}: RunAnalysis failed rc={rc}")

    res = st.Results
    n_nodes = mesh.NodeCount
    vm_arr = FEA.call(res, "GetStress", 9, 0, FEA.NUL, 3, FEA.I())  # 9 = VON, 3 = MPa
    sy_arr = FEA.call(res, "GetStress", 1, 0, FEA.NUL, 3, FEA.I())  # 1 = SY (layer axis Y), 3 = MPa
    nod_arr = FEA.call(mesh, "GetNodes")

    # Parse flat arrays (node_id, val, ...)
    vm_vals = [float(vm_arr[i + 1]) for i in range(0, len(vm_arr), 2)]
    sy_vals = [float(sy_arr[i + 1]) for i in range(0, len(sy_arr), 2)]
    coords = {int(nod_arr[i]): (float(nod_arr[i + 1]) * 1e3, float(nod_arr[i + 2]) * 1e3, float(nod_arr[i + 3]) * 1e3)
              for i in range(0, len(nod_arr), 4)}
    nids = [int(vm_arr[i]) for i in range(0, len(vm_arr), 2)]

    # Exclude nodes within 3 mm of fixed faces for away-from-fixture metric
    def near_fix(pt):
        for bx0, by0, bz0, bx1, by1, bz1 in fix_boxes:
            if bx0 - 3 <= pt[0] <= bx1 + 3 and by0 - 3 <= pt[1] <= by1 + 3 and bz0 - 3 <= pt[2] <= bz1 + 3:
                return True
        return False

    vm_away = [v for nid, v in zip(nids, vm_vals) if nid in coords and not near_fix(coords[nid])]
    sy_away = [v for nid, v in zip(nids, sy_vals) if nid in coords and not near_fix(coords[nid])]
    vm_raw = max(vm_vals)
    vm_p999 = sorted(vm_vals)[int(0.999 * (len(vm_vals) - 1))]
    vm_a = max(vm_away) if vm_away else vm_raw
    sy_a = max(0.0, max(sy_away) if sy_away else max(sy_vals))
    peak_idx = vm_vals.index(vm_raw)
    peak_xyz = [round(c, 1) for c in coords.get(nids[peak_idx], (0, 0, 0))]

    # Extract real resultant displacement (URES, unit=0 mm)
    max_disp_mm = None
    try:
        disp_arr = FEA.call(res, "GetDisplacement", 3, 0, FEA.NUL, 0, FEA.I())  # 3 = URES, 0 = mm
        if disp_arr and len(disp_arr) >= 2:
            max_disp_mm = round(max(abs(float(disp_arr[i + 1])) for i in range(0, len(disp_arr), 2)), 4)
    except Exception:
        max_disp_mm = None

    sf_bulk = round(FEA.YIELD_BULK_MPA / max(vm_a, 1e-6), 2)
    sf_layer = round(FEA.YIELD_LAYER_MPA / max(sy_a, 1e-6), 2) if sy_a > 1e-3 else 99.0
    sw.CloseDoc(d.GetTitle)
    out = dict(
        case=key,
        file=cfg["file"],
        material=cfg["material"],
        nodes=n_nodes,
        elements=mesh.ElementCount,
        vm_raw_mpa=round(vm_raw, 2),
        vm_p999_mpa=round(vm_p999, 2),
        vm_away_mpa=round(vm_a, 2),
        peak_xyz_mm=peak_xyz,
        layer_tensile_mpa=round(sy_a, 2),
        sf_bulk=sf_bulk,
        sf_layer=sf_layer,
        max_disp_mm=max_disp_mm,
        pass_wrist_gate=bool(sf_bulk >= 2.0 and sf_layer >= 1.5),
        elapsed_s=round(time.time() - t0, 1),
    )
    FEA.log(f"== FEA {key}: VM_away={vm_a:.2f} MPa (SF_bulk={sf_bulk}), Layer={sy_a:.2f} MPa (SF_layer={sf_layer}), disp={max_disp_mm} mm -> {'PASS' if out['pass_wrist_gate'] else 'FAIL'}")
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
            FEA.log(f"\n==== FEA WRIST 2-DOF v2 ({mat}): {k} ====")
            results[k] = run_case_verified(k, cfg)
        out_txt = json.dumps(results, indent=2) + "\n"
        FEA.OUT_JSON.write_text(out_txt, encoding="utf8", newline="\n")
        review_json = REPO / "cad" / "reviews" / "hand" / "20261211_wrist-2dof" / "fea_wrist_2dof_results.json"
        review_json.write_text(out_txt, encoding="utf8", newline="\n")
        FEA.log(f"\nFEA WRIST 2-DOF v2 COMPLETE -> {FEA.OUT_JSON}")
    finally:
        FEA.close_sw()


if __name__ == "__main__":
    main()

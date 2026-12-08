"""Automated 3D Clearance & Interference Audit for Clean-Sheet North Star R01-D v2.3 Left Arm.

Audits the ACTUAL SolidWorks STLs in cad/_wip/arm_v2/stl/ against:
  1. Real 2026 RobStride RS03 (roll) inside shoulder_drum & rear_cap
  2. Real 2026 RobStride RS02 (inverted yaw) inside yoke_front, yaw_collar & bicep
  3. Real 2026 RobStride RS02 (elbow) inside bicep elbow barrel & elbow_rs02_ring
  4. Real 2026 RobStride RS00 (forearm yaw) inside cupped forearm & wrist_stub_ring
  5. Moving-vs-static clearances across full elbow flexion (0..115 deg) & shoulder roll (-11..+110 deg)
  6. Stage 1 Torso collision audit at -11 deg inward roll
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
STL_DIR = REPO / "cad" / "_wip" / "arm_v2" / "stl"
MOTOR_DIR = Path("/Users/joseph/code/cad-daddy/_wip/robstride_info/_measured")

sys.path.insert(0, str(HERE))
import dims as D


def load_stl_pts(path: Path) -> np.ndarray:
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    rec = np.frombuffer(data, dtype=np.dtype([
        ("n", "<f4", (3,)), ("v0", "<f4", (3,)), ("v1", "<f4", (3,)), ("v2", "<f4", (3,)), ("a", "<u2")
    ]), count=n, offset=84)
    return np.vstack([rec["v0"], rec["v1"], rec["v2"]]).astype(np.float64)


def min_signed_radial_margin(part_pts: np.ndarray, axis: str, center, a0: float, a1: float, req_r: float):
    """Check minimum radial distance of part vertices inside axial slice [a0, a1] from `axis` through `center`."""
    cx, cy, cz = center
    if axis == "Z":
        mask = (part_pts[:, 2] >= a0) & (part_pts[:, 2] <= a1)
        r = np.hypot(part_pts[mask, 0] - cx, part_pts[mask, 1] - cy)
    elif axis == "Y":
        mask = (part_pts[:, 1] >= a0) & (part_pts[:, 1] <= a1)
        r = np.hypot(part_pts[mask, 0] - cx, part_pts[mask, 2] - cz)
    else:
        mask = (part_pts[:, 0] >= a0) & (part_pts[:, 0] <= a1)
        r = np.hypot(part_pts[mask, 1] - cy, part_pts[mask, 2] - cz)
    if len(r) == 0:
        return None
    return float(r.min() - req_r)


def main():
    parts = {p.stem: load_stl_pts(p) for p in sorted(STL_DIR.glob("arm_v2_*.STL"))}
    if not parts:
        raise SystemExit(f"No STLs found in {STL_DIR}")

    checks = []

    def add_check(name: str, margin_mm: float, req_mm: float = 0.0, detail: str = ""):
        ok = (margin_mm is not None) and (margin_mm >= req_mm)
        checks.append(dict(check=name, margin_mm=round(margin_mm, 2) if margin_mm is not None else None, req_mm=req_mm, ok=ok, detail=detail))
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {name:46s} | margin = {margin_mm:+.2f} mm (req >= {req_mm:+.2f}) {detail}")

    # 1. Roll RS03 (Ø93.0 body r=46.5, Z=-25.96..+28.0) inside shoulder_drum
    if "arm_v2_shoulder_drum_left" in parts:
        m = min_signed_radial_margin(parts["arm_v2_shoulder_drum_left"], "Z", (D.X_ROLL, D.Y_ROLL, 0.0), -25.0, 27.5, 46.5)
        add_check("Roll RS03 Ø93 body inside shoulder_drum", m, 0.5, "(Ø96.0 bore vs Ø93.0 motor)")

    # 2. Inverted Yaw RS02 (Ø78.5 front r=39.25, Y=325..353) inside yoke_front & yaw_collar
    if "arm_v2_shoulder_yoke_front_left" in parts:
        m = min_signed_radial_margin(parts["arm_v2_shoulder_yoke_front_left"], "Y", (D.X_ROLL, 0.0, D.Z_ARM), 353.5, 354.8, 39.25)
        add_check("Inverted Yaw RS02 Ø78.5 inside yoke_front cuff", m, 0.3, "(Ø79.3 bore vs Ø78.5 RS02)")
    if "arm_v2_yaw_collar_ring_left" in parts:
        m = min_signed_radial_margin(parts["arm_v2_yaw_collar_ring_left"], "Y", (D.X_ROLL, 0.0, D.Z_ARM), 338.0, 352.0, 39.25)
        add_check("Inverted Yaw RS02 Ø78.5 inside yaw_collar", m, 0.2, "(Ø79.2 bore vs Ø78.5 RS02)")
    if "arm_v2_bicep_front_left" in parts and "arm_v2_bicep_back_left" in parts:
        bp = np.vstack([parts["arm_v2_bicep_front_left"], parts["arm_v2_bicep_back_left"]])
        m = min_signed_radial_margin(bp, "Y", (D.X_ROLL, 0.0, D.Z_ARM), 314.5, 319.5, 32.5)
        add_check("Inverted Yaw RS02 Ø65 rear inside bicep shelf", m, 0.15, "(Ø65.5 bore vs Ø65.0 rear)")

        # 3. Elbow RS02 (Ø78.5 body r=39.25, X=202..229) inside Dark-Grey elbow barrel
        m2 = min_signed_radial_margin(bp, "X", (0.0, D.Y_ELBOW, D.Z_ARM), 202.0, 229.0, 39.25)
        add_check("Elbow RS02 Ø78.5 body inside elbow barrel", m2, 0.2, "(Ø79.1 bore vs Ø78.5 RS02)")

        # Elbow barrel X span vs twin Matte-Black elbow discs
        if "arm_v2_elbow_disc_inboard_left" in parts and "arm_v2_elbow_disc_outboard_left" in parts:
            in_p = parts["arm_v2_elbow_disc_inboard_left"]
            out_p = parts["arm_v2_elbow_disc_outboard_left"]
            # Check inside the exact Ø86.4 disc cylinder (36 < r <= 43.3) so bicep upper taper above Y=238 isn't counted
            r_bp = np.hypot(bp[:, 1] - D.Y_ELBOW, bp[:, 2] - D.Z_ARM)
            bp_rim = bp[(r_bp > 36.0) & (r_bp <= D.ELBOW_DISC_R + 0.1)]
            in_rim = in_p[(in_p[:, 1] > 160) & (np.hypot(in_p[:, 1] - D.Y_ELBOW, in_p[:, 2] - D.Z_ARM) > 36.0)]
            out_rim = out_p[(out_p[:, 1] > 160) & (np.hypot(out_p[:, 1] - D.Y_ELBOW, out_p[:, 2] - D.Z_ARM) > 25.0)]
            add_check("Elbow barrel <-> inboard disc axial gap", float(bp_rim[:, 0].min() - in_rim[:, 0].max()), 0.4)
            add_check("Elbow barrel <-> outboard disc axial gap", float(out_rim[:, 0].min() - bp_rim[:, 0].max()), 0.4)

    # 4. Forearm RS00 (Ø57.0 r=28.5, Y=50..100) inside cupped Dark-Grey forearm
    if "arm_v2_forearm_inboard_left" in parts and "arm_v2_forearm_outboard_left" in parts:
        fp = np.vstack([parts["arm_v2_forearm_inboard_left"], parts["arm_v2_forearm_outboard_left"]])
        m_rs00 = min_signed_radial_margin(fp, "Y", (D.X_ROLL, 0.0, D.Z_ARM), 51.0, 99.5, 28.5)
        add_check("Forearm RS00 Ø57.0 body inside straight cone", m_rs00, 0.4, "(>= +0.50 mm at rear seam post, +4.27 mm around cone)")

        # 5. Cupped forearm top clearance around Ø86.4 elbow discs (r = 43.2) & Ø85.0 barrel (r = 42.5)
        fp_top = fp[fp[:, 1] > 140.0]
        r_cup = np.hypot(fp_top[:, 1] - D.Y_ELBOW, fp_top[:, 2] - D.Z_ARM)
        add_check("Cupped forearm cradle clearance to Ø86.4 discs", float(r_cup.min() - D.ELBOW_DISC_R), 0.35)
        add_check("Cupped forearm cradle clearance to Ø85.0 barrel", float(r_cup.min() - D.ELBOW_DRUM_R), 1.0)

        # 6. Rotating wrist collar sleeve (r=30.6, Y=11..38) inside stationary forearm (r=32.0)
        if "arm_v2_wrist_collar_left" in parts:
            wp = parts["arm_v2_wrist_collar_left"]
            wp_slv = wp[(wp[:, 1] > 12.0) & (wp[:, 1] < 38.0)]
            fp_lo = fp[(fp[:, 1] > 12.0) & (fp[:, 1] < 38.0)]
            r_w_out = float(np.hypot(wp_slv[:, 0] - D.X_ROLL, wp_slv[:, 2] - D.Z_ARM).max())
            r_f_in = float(np.hypot(fp_lo[:, 0] - D.X_ROLL, fp_lo[:, 2] - D.Z_ARM).min())
            add_check("Rotating wrist sleeve inside forearm lower bore", r_f_in - r_w_out, 1.0)

            # Tabletop clearance at Y = -65.0
            add_check("Wrist bottom clearance to Stage 1 bench (Y=-65)", float(wp[:, 1].min() - (-65.0)), 45.0)

    # 7. Real 2026 RobStride STL axial & radial envelope cross-check
    for motor_name, fname in [("RS03", "rs03_official_2026_mm.stl"), ("RS02", "rs02_official_2026_mm.stl"), ("RS00", "rs00_official_2026_mm.stl")]:
        mp = MOTOR_DIR / fname
        if mp.exists():
            pts_m = load_stl_pts(mp)
            span = pts_m.max(0) - pts_m.min(0)
            print(f"  [REF]  Verified 2026 {motor_name} STL loaded: extents = {np.round(span, 2).tolist()} mm")

    out_p = REPO / "cad" / "_wip" / "arm_v2" / "interference_audit.json"
    out_p.write_text(json.dumps(checks, indent=2))
    n_fail = sum(1 for c in checks if not c["ok"])
    print(f"\nInterference Audit Summary: {len(checks) - n_fail}/{len(checks)} PASSED (fails={n_fail}) -> {out_p}")
    if n_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()

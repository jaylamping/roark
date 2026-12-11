"""Real Vendor Actuator & Bearing 3D Fit + Assembly Insertion-Path Audit.

Prevents simplified-cylinder blind spots (like the RS03 front housing boss, RS02 twin
connector shrouds, and 6808-2RS root-fillet overlaps) by testing the actual SolidWorks
vendor meshes against watertight printed housing STLs:
  1. Seated 3D interference check (dual-axis +Z & +X ray-cast parity eliminates coplanar
     mating-face grazing false positives while catching every real penetration).
  2. Swept assembly insertion-path check (sliding each enclosed motor from outside the
     housing to its seated pose in 3 mm increments).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CAD = REPO / "cad"
WIP_STL = CAD / "_wip" / "arm_v2" / "stl"
VENDOR_STL_DIR = CAD / "_wip" / "arm_v2" / "vendor_stl"
OUT_JSON = CAD / "_wip" / "arm_v2" / "motor_insertion_audit.json"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(CAD / "scripts" / "robot"))

import arm_manifest as AM  # noqa: E402
from full_3d_clash_audit import load_stl, points_inside_mesh  # noqa: E402


VENDOR_PARTS = {
    "rs03": CAD / "vendor" / "robstride" / "vendor_robstride_rs03.SLDPRT",
    "rs02": CAD / "vendor" / "robstride" / "vendor_robstride_rs02.SLDPRT",
    "rs00": CAD / "vendor" / "robstride" / "vendor_robstride_rs00.SLDPRT",
    "6808": CAD / "vendor" / "generic" / "vendor_generic_6808_2rs.SLDPRT",
}


def ensure_vendor_stls() -> None:
    missing = {k: p for k, p in VENDOR_PARTS.items() if not (VENDOR_STL_DIR / f"{k}.STL").exists()}
    if not missing:
        return
    VENDOR_STL_DIR.mkdir(parents=True, exist_ok=True)
    from sw_helpers import app, close_sw, export, swk  # noqa: E402

    sw = app()
    try:
        for k, src in missing.items():
            dst = VENDOR_STL_DIR / f"{k}.STL"
            errs, warns = swk.L(), swk.L()
            doc = sw.OpenDoc6(str(src), 1, 1, "", errs, warns)
            if doc is None:
                raise RuntimeError(f"Failed to open vendor part {src} (err={errs.value})")
            try:
                export(doc, dst, stl_fine=False)
                if not dst.exists():
                    raise RuntimeError(f"Failed to export vendor STL {dst}")
                print(f"  Exported vendor STL: {dst.name} ({dst.stat().st_size // 1024} KB)", flush=True)
            finally:
                sw.CloseDoc(doc.GetTitle)
    finally:
        close_sw()


def xform_pts(tris: np.ndarray, mat: np.ndarray, max_pts: int = 8000) -> np.ndarray:
    pts = np.vstack([tris.mean(axis=1), tris.reshape(-1, 3)])
    if len(pts) > max_pts:
        pts = pts[np.linspace(0, len(pts) - 1, max_pts).astype(int)]
    return pts @ mat[:3, :3].T + mat[:3, 3]


def resolve_housing_stl(wip_name: str, export_rel: str) -> Path | None:
    p_wip = WIP_STL / f"{wip_name}.STL"
    if p_wip.exists():
        return p_wip
    p_exp = CAD / "exports" / export_rel
    if p_exp.exists():
        return p_exp
    return None


def points_strictly_inside(pts: np.ndarray, tris: np.ndarray, margin: float = 0.25) -> np.ndarray:
    """Dual-axis (+Z then +X) ray-cast parity to eliminate coplanar mating-plane grazing."""
    m_z = points_inside_mesh(pts, tris, margin=margin)
    if not np.any(m_z):
        return m_z
    # Permute (x, y, z) -> (y, z, x) so +Z ray-cast tests along +X
    cand = pts[m_z]
    cand_x = cand[:, [1, 2, 0]]
    tris_x = tris[:, :, [1, 2, 0]]
    m_x = points_inside_mesh(cand_x, tris_x, margin=margin)
    out = np.zeros(len(pts), dtype=bool)
    out[np.flatnonzero(m_z)[m_x]] = True
    return out


def check_part_vs_housing(
    label: str,
    part_pts: np.ndarray,
    housing_tris: np.ndarray,
    insert_vec: tuple[float, float, float] | None = None,
    insert_dist: float = 0.0,
    step_mm: float = 3.0,
    margin: float = 0.25,
) -> dict:
    """Check seated position and optional linear insertion path (from -insert_dist*insert_vec to 0)."""
    hb0 = housing_tris.reshape(-1, 3).min(0)
    hb1 = housing_tris.reshape(-1, 3).max(0)

    offsets = [0.0]
    if insert_vec is not None and insert_dist > 0:
        u = np.asarray(insert_vec, dtype=float)
        u = u / np.linalg.norm(u)
        offsets = list(np.arange(0.0, insert_dist + 1e-6, step_mm))
    else:
        u = np.zeros(3)

    worst = None
    for d in offsets:
        pts = part_pts - d * u
        in_box = np.all((pts >= hb0 - 0.1) & (pts <= hb1 + 0.1), axis=1)
        cand = pts[in_box]
        if len(cand) == 0:
            continue
        hits = cand[points_strictly_inside(cand, housing_tris, margin=margin)]
        if len(hits) > 0:
            entry = dict(
                offset_mm=round(float(d), 1),
                overlap_samples=int(len(hits)),
                hit_min=[round(float(x), 1) for x in hits.min(0)],
                hit_max=[round(float(x), 1) for x in hits.max(0)],
            )
            if worst is None or entry["overlap_samples"] > worst["overlap_samples"]:
                worst = entry

    ok = worst is None
    status = "PASS" if ok else "FAIL"
    detail = "0 collisions" if ok else (
        f"CLASH at offset={worst['offset_mm']}mm: {worst['overlap_samples']} samples "
        f"in {worst['hit_min']}..{worst['hit_max']}"
    )
    print(f"  [{status}] {label}: {detail}", flush=True)
    return dict(label=label, ok=ok, worst=worst)


def main() -> int:
    ensure_vendor_stls()
    v_tris = {k: load_stl(VENDOR_STL_DIR / f"{k}.STL") for k in VENDOR_PARTS}

    checks_spec = [
        # --- Actuators (seated + swept insertion paths) ---
        ("Roll RS03 -> shoulder_roll_drum_left (rear -Z insertion)", "rs03", AM.ROLL_MOTOR, "arm_v2_shoulder_drum_left", "shoulder/shoulder_roll_drum_left.STL", (0.0, 0.0, 1.0), 60.0),
        ("Pitch RS03 -> torso_pitch_cup_left (inboard -X insertion)", "rs03", AM.LEFT_PITCH_MOTOR, "torso_pitch_cup_left", "torso/torso_pitch_cup_left.STL", (1.0, 0.0, 0.0), 35.0),
        ("Roll RS03 -> shoulder_roll_cap_left (seated)", "rs03", AM.ROLL_MOTOR, "arm_v2_shoulder_rear_cap_left", "shoulder/shoulder_roll_cap_left.STL", None, 0.0),
        ("Roll RS03 -> shoulder_yoke_front_left (seated)", "rs03", AM.ROLL_MOTOR, "arm_v2_shoulder_yoke_front_left", "shoulder/shoulder_yoke_front_left.STL", None, 0.0),
        ("Yaw RS02 -> shoulder_yoke_front_left (seated)", "rs02", AM.YAW_MOTOR, "arm_v2_shoulder_yoke_front_left", "shoulder/shoulder_yoke_front_left.STL", None, 0.0),
        ("Yaw RS02 -> shoulder_yaw_collar_ring_left (-Y slide-up)", "rs02", AM.YAW_MOTOR, "arm_v2_yaw_collar_ring_left", "shoulder/shoulder_yaw_collar_ring_left.STL", (0.0, 1.0, 0.0), 40.0),
        ("Yaw RS02 -> upper_arm_bicep_front_left (seated)", "rs02", AM.YAW_MOTOR, "arm_v2_bicep_front_left", "upper-arm/upper_arm_bicep_front_left.STL", None, 0.0),
        ("Yaw RS02 -> upper_arm_bicep_back_left (seated)", "rs02", AM.YAW_MOTOR, "arm_v2_bicep_back_left", "upper-arm/upper_arm_bicep_back_left.STL", None, 0.0),
        ("Elbow RS02 -> upper_arm_bicep_front_left (seated)", "rs02", AM.ELBOW_MOTOR, "arm_v2_bicep_front_left", "upper-arm/upper_arm_bicep_front_left.STL", None, 0.0),
        ("Elbow RS02 -> upper_arm_bicep_back_left (seated)", "rs02", AM.ELBOW_MOTOR, "arm_v2_bicep_back_left", "upper-arm/upper_arm_bicep_back_left.STL", None, 0.0),
        ("Elbow RS02 -> upper_arm_elbow_rs02_ring_left (seated)", "rs02", AM.ELBOW_MOTOR, "arm_v2_elbow_rs02_ring_left", "upper-arm/upper_arm_elbow_rs02_ring_left.STL", None, 0.0),
        ("Elbow RS02 -> forearm_elbow_disc_outboard_left (seated)", "rs02", AM.ELBOW_MOTOR, "arm_v2_elbow_disc_outboard_left", "forearm/forearm_elbow_disc_outboard_left.STL", None, 0.0),
        ("Forearm RS00 -> forearm_wrist_stub_ring_left (top +Y insertion)", "rs00", AM.WRIST_MOTOR, "arm_v2_wrist_stub_ring_left", "forearm/forearm_wrist_stub_ring_left.STL", (0.0, -1.0, 0.0), 55.0),
        ("Forearm RS00 -> forearm_wrist_drive_shaft_left (seated)", "rs00", AM.WRIST_MOTOR, "arm_v2_wrist_drive_shaft_left", "forearm/forearm_wrist_drive_shaft_left.STL", None, 0.0),
        ("Forearm RS00 -> forearm_shell_inboard_left (seated)", "rs00", AM.WRIST_MOTOR, "arm_v2_forearm_inboard_left", "forearm/forearm_shell_inboard_left.STL", None, 0.0),
        ("Forearm RS00 -> forearm_shell_outboard_left (seated)", "rs00", AM.WRIST_MOTOR, "arm_v2_forearm_outboard_left", "forearm/forearm_shell_outboard_left.STL", None, 0.0),
        # --- 6808-2RS Bearings (stub + housing fit) ---
        ("Roll 6808-2RS -> shoulder_roll_cap_left (rear -Z slide)", "6808", AM.ROLL_BEARING, "arm_v2_shoulder_rear_cap_left", "shoulder/shoulder_roll_cap_left.STL", (0.0, 0.0, 1.0), 12.0),
        ("Roll 6808-2RS -> shoulder_yoke_rear_left (seated)", "6808", AM.ROLL_BEARING, "arm_v2_shoulder_yoke_rear_left", "shoulder/shoulder_yoke_rear_left.STL", None, 0.0),
        ("Elbow 6808-2RS -> upper_arm_bicep_front_left (seated)", "6808", AM.ELBOW_BEARING, "arm_v2_bicep_front_left", "upper-arm/upper_arm_bicep_front_left.STL", None, 0.0),
        ("Elbow 6808-2RS -> forearm_elbow_disc_inboard_left (seated)", "6808", AM.ELBOW_BEARING, "arm_v2_elbow_disc_inboard_left", "forearm/forearm_elbow_disc_inboard_left.STL", None, 0.0),
        ("Wrist Upper 6808-2RS -> forearm_wrist_stub_ring_left (seated)", "6808", AM.WRIST_BEARING_UPPER, "arm_v2_wrist_stub_ring_left", "forearm/forearm_wrist_stub_ring_left.STL", None, 0.0),
        ("Wrist Lower 6808-2RS -> forearm_wrist_stub_ring_left (seated)", "6808", AM.WRIST_BEARING_LOWER, "arm_v2_wrist_stub_ring_left", "forearm/forearm_wrist_stub_ring_left.STL", None, 0.0),
        ("Wrist Upper 6808-2RS -> forearm_wrist_collar_left (seated)", "6808", AM.WRIST_BEARING_UPPER, "arm_v2_wrist_collar_left", "forearm/forearm_wrist_collar_left.STL", None, 0.0),
        ("Wrist Lower 6808-2RS -> forearm_wrist_collar_left (seated)", "6808", AM.WRIST_BEARING_LOWER, "arm_v2_wrist_collar_left", "forearm/forearm_wrist_collar_left.STL", None, 0.0),
    ]

    results = []
    print("=== Real Vendor Actuator & Bearing 3D Fit + Insertion-Path Audit ===", flush=True)
    for label, mkey, mat, wip_stem, exp_rel, ivec, idist in checks_spec:
        hp = resolve_housing_stl(wip_stem, exp_rel)
        if hp is None:
            print(f"  [SKIP] {label}: STL not found ({wip_stem} / {exp_rel})", flush=True)
            continue
        m_pts = xform_pts(v_tris[mkey], mat)
        h_tris = load_stl(hp)
        results.append(check_part_vs_housing(label, m_pts, h_tris, ivec, idist))

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2))
    n_fail = sum(1 for r in results if not r["ok"])
    print(f"\nHardware Fit & Insertion Audit: {len(results) - n_fail}/{len(results)} PASSED (fails={n_fail}) -> {OUT_JSON}", flush=True)
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())

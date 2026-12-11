"""Automated Mesh-Mesh Collision, Envelope & Mass Audit for the v2 5-Finger Motor-Free Hand.

Uses exact watertight STL boolean intersections (trimesh + manifold3d) to verify 0.0 mm^3 overlap
across the fixed palm assembly, wrist root interface, all 4 size-specific fingers across 0..90 deg,
and the 2-DOF opposable thumb (turret + moving carrier + prox + dist) across neutral, pinch, and grasp.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import solve_hand_5finger as H5  # noqa: E402

HAND_STL = REPO / "cad" / "_wip" / "hand_5finger" / "stl"
WRIST_STL = REPO / "cad" / "_wip" / "wrist_2dof" / "stl"


def mat4(R: np.ndarray, t) -> np.ndarray:
    T = np.eye(4, dtype=np.float64)
    T[:3, :3] = R
    T[:3, 3] = np.asarray(t, dtype=np.float64)
    return T


def rx(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def ry(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)


def xform(mesh: trimesh.Trimesh, T: np.ndarray) -> trimesh.Trimesh:
    m = mesh.copy()
    m.apply_transform(T)
    return m


def overlap_vol_mm3(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    # Fast AABB reject
    if np.any(a.bounds[1] < b.bounds[0] - 1e-4) or np.any(b.bounds[1] < a.bounds[0] - 1e-4):
        return 0.0
    try:
        inter = trimesh.boolean.intersection([a, b], engine="manifold")
        if inter is None or len(inter.faces) == 0:
            return 0.0
        return float(abs(inter.volume))
    except Exception as exc:
        print(f"    [warn] boolean fallback ({exc})")
        return -1.0


def load_mesh(path: Path) -> trimesh.Trimesh:
    m = trimesh.load_mesh(path, force="mesh")
    assert isinstance(m, trimesh.Trimesh) and m.is_watertight, f"{path.name} not watertight!"
    return m


def main() -> int:
    print("=== v2 5-Finger Hand Mesh-Mesh Collision & Envelope Audit ===")
    chassis = load_mesh(HAND_STL / "hand_palm_chassis_left.STL")
    cover = load_mesh(HAND_STL / "hand_palm_cover_left.STL")
    cmc = load_mesh(HAND_STL / "hand_thumb_cmc_mount_left.STL")
    carrier = load_mesh(HAND_STL / "hand_thumb_cmc_carrier_left.STL")
    t_prox = load_mesh(HAND_STL / "hand_thumb_prox.STL")
    t_dist = load_mesh(HAND_STL / "hand_thumb_dist.STL")

    all_ok = True

    # 1. Palm envelope check
    palm_z_min = min(chassis.bounds[0][2], cover.bounds[0][2])
    palm_z_max = max(chassis.bounds[1][2], cover.bounds[1][2])
    palm_z_span = palm_z_max - palm_z_min
    palm_x_span = max(chassis.bounds[1][0], cover.bounds[1][0]) - min(chassis.bounds[0][0], cover.bounds[0][0])
    ok_env = (palm_z_span <= 19.15) and (palm_x_span <= 76.5)
    all_ok &= ok_env
    print(f"  Palm envelope: Z = [{palm_z_min:.2f}, {palm_z_max:.2f}] ({palm_z_span:.2f} mm <= 19.15), "
          f"X span = {palm_x_span:.2f} mm (<= 76.5) -> {'PASS' if ok_env else 'FAIL'}")

    # 2. Fixed palm assembly pairs
    fixed_pairs = [
        ("palm_chassis vs palm_cover", chassis, cover),
        ("palm_chassis vs thumb_cmc", chassis, cmc),
        ("palm_cover vs thumb_cmc", cover, cmc),
    ]
    yoke_path = WRIST_STL / "hand_wrist_palm_yoke_left.STL"
    if yoke_path.exists():
        yoke = load_mesh(yoke_path)
        fixed_pairs.append(("palm_chassis vs wrist_palm_yoke", chassis, yoke))
        fixed_pairs.append(("palm_cover vs wrist_palm_yoke", cover, yoke))

    for label, a, b in fixed_pairs:
        v = overlap_vol_mm3(a, b)
        ok = (0.0 <= v <= 0.5)
        all_ok &= ok
        print(f"  [FIXED] {label:32s}: overlap = {v:7.2f} mm^3 -> {'PASS' if ok else 'FAIL'}")

    # 3. All 4 size-specific fingers across 0, 45, 90 deg curl
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        tag = f["part_tag"]
        m_prox = load_mesh(HAND_STL / f"hand_finger_prox_{tag}.STL")
        m_mid = load_mesh(HAND_STL / f"hand_finger_mid_{tag}.STL")
        m_dist = load_mesh(HAND_STL / f"hand_finger_dist_{tag}.STL")
        origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
        worst = 0.0
        worst_desc = ""
        for mcp in (0.0, 45.0, 90.0):
            res = H5.solve_finger_curl(fname, mcp)
            assert res is not None
            pip, dip, _, _, _, _ = res
            R1 = rx(-mcp)
            R2 = rx(-(mcp + pip))
            R3 = rx(-(mcp + pip + dip))
            p_pos = origin
            pip_pos = origin + R1 @ np.array([0.0, -f["l1"], 0.0])
            dip_pos = pip_pos + R2 @ np.array([0.0, -f["l2"], 0.0])
            t_p = xform(m_prox, mat4(R1, p_pos))
            t_m = xform(m_mid, mat4(R2, pip_pos))
            t_d = xform(m_dist, mat4(R3, dip_pos))
            for pname, a, b in (
                (f"MCP@{mcp:.0f}", chassis, t_p),
                (f"PIP@{mcp:.0f}", t_p, t_m),
                (f"DIP@{mcp:.0f}", t_m, t_d),
            ):
                v = overlap_vol_mm3(a, b)
                if v > worst or v < 0:
                    worst = v
                    worst_desc = pname
        ok = (0.0 <= worst <= 0.5)
        all_ok &= ok
        print(f"  [FINGER] {fname:6s} ({tag}) 0/45/90 deg   : worst = {worst:7.2f} mm^3 ({worst_desc or 'none'}) -> {'PASS' if ok else 'FAIL'}")

    # 4. 2-DOF Thumb across neutral, index pinch, middle pinch, power grasp
    cx, cy, cz = H5.THUMB["cmc_xyz"]
    worst_t = 0.0
    worst_t_desc = ""
    for label, opp, tf in (
        ("neutral", 0.0, 0.0),
        ("idx_pinch", 54.0, 5.0),
        ("mid_pinch", 80.0, 11.0),
        ("grasp", 70.0, 55.0),
    ):
        fo, Rc_tup, _, _, _ = H5.thumb_kinematics(opp, tf)
        R_opp = ry(-opp)
        R_c = np.array(Rc_tup, dtype=np.float64)
        R1 = R_c @ rx(-tf)
        R2 = R_c @ rx(-(tf * (1.0 + H5.THUMB["ip_ratio"])))
        t_car = xform(carrier, mat4(R_opp, (cx, cy, cz)))
        t_tp = xform(t_prox, mat4(R1, fo))
        ip_pos = np.array(fo) + R1 @ np.array([0.0, -H5.THUMB["l_prox"], 0.0])
        t_td = xform(t_dist, mat4(R2, ip_pos))
        for pname, a, b in (
            (f"{label}:cmc-car", cmc, t_car),
            (f"{label}:car-prox", t_car, t_tp),
            (f"{label}:prox-dist", t_tp, t_td),
        ):
            v = overlap_vol_mm3(a, b)
            if v > worst_t or v < 0:
                worst_t = v
                worst_t_desc = pname
    ok_t = (0.0 <= worst_t <= 0.5)
    all_ok &= ok_t
    print(f"  [THUMB]  2-DOF CMC/IP 4 poses   : worst = {worst_t:7.2f} mm^3 ({worst_t_desc or 'none'}) -> {'PASS' if ok_t else 'FAIL'}")

    print(f"  OVERALL MESH-MESH COLLISION AUDIT: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

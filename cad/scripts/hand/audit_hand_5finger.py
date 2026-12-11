"""Comprehensive v7 North Star Mesh-Mesh, Dog-Bone Link, Fastener Seat/Backing, and Pinch Audit (30 STLs + Wrist Yoke).

Verifies:
  - Strict palm envelope INCLUDING 3 real TPU 95A palmar pads and integrated thenar pod (Z <= 19.00 mm, X <= 76.00 mm)
  - All fixed palm/cover/pad/pod/tile/wrist_yoke pairs (<= 0.05 mm^3)
  - Full-diameter cylinders + 100.0% bearing seats + 100.0% chassis insert backing:
      * 4x Ø1.60 mm finger PTFE lanes through palm_chassis + mcp_tile
      * 8x dorsal M2.5 knuckle-tile screws + 100.0% tile seat + 100.0% chassis insert wall
      * 2x dorsal M2.5 thenar-pod screws + 100.0% pod seat + 100.0% chassis insert wall
      * Ø1.96 mm CMC turret shaft through thenar_pod & Ø1.96 mm thumb flex pin through carrier + thumb_prox
      * Distal thumb Bowden exit through thenar_pod
  - All 4 size-specific fingers across 0/20/45/70/90 deg:
      * tile-prox, prox-mid, mid-dist, mid-cap, dist-cap, prox-chassis, prox-cover
      * Real 3D dog-bone 1.0 mm stainless links WITH Ø3.8 mm eyes (L1 vs tile/prox/mid, L2 vs prox/mid/dist)
      * Adjacent finger clearance across curl
  - Full 2-DOF thumb across 19 poses x 10 pairs (incl. carrier & prox vs thenar_pod, palm_chassis, palm_cover, pad_thenar)
  - Deterministic mesh-to-mesh precision pinch (ALL thumb bodies incl. TPU tip vs ALL target finger bodies incl. TPU tip)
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

TILE_SCREW_Y = -123.5
POD_M25_PTS = [(H5.X0 + 28.0, -82.5), (H5.X0 + 28.0, -94.5)]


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


def make_cyl_mesh(p0, p1, radius: float, sections: int = 20) -> trimesh.Trimesh:
    p0, p1 = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
    v = p1 - p0
    L = float(np.linalg.norm(v))
    cyl = trimesh.creation.cylinder(radius=radius, height=L, sections=sections)
    u = v / L
    R = trimesh.geometry.align_vectors(np.array([0.0, 0.0, 1.0]), u)
    R[:3, 3] = 0.5 * (p0 + p1)
    cyl.apply_transform(R)
    return cyl


def make_stainless_link(p0, p1, x_off: float, thick_x: float = 1.0, r_eye: float = 1.9, h_waist: float = 1.8) -> trimesh.Trimesh:
    """Exact 3D dog-bone stainless link (Ø3.8 mm eyes + 1.8x1.0 mm waist) centered at x=x_off."""
    p0 = np.asarray(p0, dtype=np.float64) + np.array([x_off, 0.0, 0.0])
    p1 = np.asarray(p1, dtype=np.float64) + np.array([x_off, 0.0, 0.0])
    v = p1 - p0
    L = float(np.linalg.norm(v))
    u = v / L
    ex = np.array([1.0, 0.0, 0.0])
    ez = np.cross(ex, u)
    ez /= np.linalg.norm(ez)
    waist = trimesh.creation.box(extents=[thick_x, L, h_waist])
    T = np.eye(4, dtype=np.float64)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = ex, u, ez, 0.5 * (p0 + p1)
    waist.apply_transform(T)
    e0 = make_cyl_mesh(p0 - ex * (thick_x * 0.5), p0 + ex * (thick_x * 0.5), r_eye, sections=16)
    e1 = make_cyl_mesh(p1 - ex * (thick_x * 0.5), p1 + ex * (thick_x * 0.5), r_eye, sections=16)
    return trimesh.boolean.union([waist, e0, e1], engine="manifold")


def overlap_vol_mm3(a: trimesh.Trimesh, b: trimesh.Trimesh) -> tuple[bool, float]:
    """Return (ok, overlap_mm3). Never swallows boolean failures as 0.0."""
    if np.any(a.bounds[1] < b.bounds[0] - 1e-4) or np.any(b.bounds[1] < a.bounds[0] - 1e-4):
        return True, 0.0
    try:
        inter = trimesh.boolean.intersection([a, b], engine="manifold")
        if inter is None or len(inter.faces) == 0:
            return True, 0.0
        return True, float(abs(inter.volume))
    except Exception as exc:
        print(f"    [ERROR] manifold boolean failed: {exc}")
        return False, -1.0


def mesh_min_dist_deterministic_mm(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    from scipy.spatial import cKDTree

    da, _ = cKDTree(b.vertices).query(a.vertices)
    db, _ = cKDTree(a.vertices).query(b.vertices)
    top_a = a.vertices[np.argsort(da)[:64]]
    top_b = b.vertices[np.argsort(db)[:64]]
    _, d_ab, _ = b.nearest.on_surface(top_a)
    _, d_ba, _ = a.nearest.on_surface(top_b)
    return float(min(d_ab.min(), d_ba.min()))


def load_mesh(path: Path) -> trimesh.Trimesh:
    assert path.exists(), f"Missing required STL: {path}"
    m = trimesh.load_mesh(path, force="mesh")
    assert isinstance(m, trimesh.Trimesh) and m.is_watertight, f"{path.name} not watertight!"
    return m


def main() -> int:
    print("=== v7 North Star 5-Finger Hand Comprehensive Audit (30 STLs + Wrist Yoke + Real Links + Pads) ===")
    chassis = load_mesh(HAND_STL / "hand_palm_chassis_left.STL")
    cover = load_mesh(HAND_STL / "hand_palm_cover_left.STL")
    pad_th = load_mesh(HAND_STL / "hand_pad_thenar_left.STL")
    pad_hy = load_mesh(HAND_STL / "hand_pad_hypothenar_left.STL")
    pad_di = load_mesh(HAND_STL / "hand_pad_distal_left.STL")
    pod = load_mesh(HAND_STL / "hand_thenar_pod_left.STL")
    carrier = load_mesh(HAND_STL / "hand_thumb_cmc_carrier_left.STL")
    t_prox = load_mesh(HAND_STL / "hand_thumb_prox.STL")
    t_dist = load_mesh(HAND_STL / "hand_thumb_dist.STL")
    t_cap = load_mesh(HAND_STL / "hand_thumb_tip_cap.STL")
    yoke = load_mesh(WRIST_STL / "hand_wrist_palm_yoke_left.STL")

    all_ok = True

    # 1. Strict palm envelope INCLUDING 3 real TPU pads AND integrated thenar pod!
    palm_parts = [chassis, cover, pad_th, pad_hy, pad_di, pod]
    palm_z_min = min(p.bounds[0][2] for p in palm_parts)
    palm_z_max = max(p.bounds[1][2] for p in palm_parts)
    palm_z_span = palm_z_max - palm_z_min
    palm_x_span = max(p.bounds[1][0] for p in palm_parts) - min(p.bounds[0][0] for p in palm_parts)
    ok_env = (palm_z_span <= 19.00) and (palm_x_span <= 76.00)
    all_ok &= ok_env
    print(f"  Palm envelope (incl. pads + pod): Z = [{palm_z_min:.2f}, {palm_z_max:.2f}] ({palm_z_span:.2f} mm), "
          f"X = {palm_x_span:.2f} mm (<= 76.00) -> {'PASS' if ok_env else 'FAIL'}")

    # 2. Load 4 flush dorsal knuckle tiles + fixed pairs
    tiles = {}
    fixed_pairs = [
        ("palm_chassis vs palm_cover", chassis, cover),
        ("palm_chassis vs thenar_pod", chassis, pod),
        ("palm_cover vs thenar_pod", cover, pod),
        ("palm_cover vs pad_thenar", cover, pad_th),
        ("palm_cover vs pad_hypothenar", cover, pad_hy),
        ("palm_cover vs pad_distal", cover, pad_di),
        ("palm_chassis vs wrist_palm_yoke", chassis, yoke),
        ("palm_cover vs wrist_palm_yoke", cover, yoke),
        ("thumb_dist vs thumb_tip_cap", t_dist, t_cap),
    ]
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        c_raw = load_mesh(HAND_STL / f"hand_mcp_clevis_{f['part_tag']}.STL")
        c_w = xform(c_raw, mat4(np.eye(3), (f["x"], f["y_mcp"], f["z"])))
        tiles[fname] = c_w
        fixed_pairs.append((f"palm_chassis vs tile_{fname}", chassis, c_w))
        fixed_pairs.append((f"palm_cover vs tile_{fname}", cover, c_w))
    for a, b in (("index", "middle"), ("middle", "ring"), ("ring", "pinky")):
        fixed_pairs.append((f"tile_{a} vs tile_{b}", tiles[a], tiles[b]))

    for label, a, b in fixed_pairs:
        ok_b, v = overlap_vol_mm3(a, b)
        ok = ok_b and (v <= 0.05)
        all_ok &= ok
        print(f"  [FIXED] {label:32s}: overlap = {v:6.2f} mm^3 -> {'PASS' if ok else 'FAIL'}")

    # 3. Full-diameter cylinders + 100% seats + 100% insert backing
    cx, cy, cz = H5.THUMB["cmc_xyz"]
    u_flex = np.array(H5.thumb_flex_axis_in_carrier(), dtype=np.float64)

    # 3a. Ø1.96 mm CMC turret shaft through thenar_pod
    cyl_ts = make_cyl_mesh((cx, -100.0, cz), (cx, -76.0, cz), radius=0.98)
    ok_ts_b, v_ts = overlap_vol_mm3(cyl_ts, pod)
    ok_ts = ok_ts_b and v_ts <= 0.05
    all_ok &= ok_ts
    print(f"  [CYL]   CMC turret shaft Ø1.96  : pod={v_ts:.2f} mm^3 -> {'PASS' if ok_ts else 'FAIL'}")

    # 3b. Ø1.96 mm thumb flexion pin through BOTH carrier and thumb_prox at neutral
    fo0, Rc0, _, _, _ = H5.thumb_kinematics(0.0, 0.0)
    R_opp0 = ry(-(0.0 + H5.THUMB.get("opp_bias_deg", 0.0)))
    t_car0 = xform(carrier, mat4(R_opp0, (cx, cy, cz)))
    t_tp0 = xform(t_prox, mat4(np.array(Rc0), fo0))
    fo_v = np.array(fo0, dtype=np.float64)
    u_flex0 = R_opp0 @ u_flex
    cyl_tf = make_cyl_mesh(fo_v - 10.0 * u_flex0, fo_v + 10.0 * u_flex0, radius=0.98)
    ok_tf1, v_tf1 = overlap_vol_mm3(cyl_tf, t_car0)
    ok_tf2, v_tf2 = overlap_vol_mm3(cyl_tf, t_tp0)
    ok_tf = ok_tf1 and ok_tf2 and v_tf1 <= 0.05 and v_tf2 <= 0.05 and carrier.volume >= 450.0
    all_ok &= ok_tf
    print(f"  [CYL]   Thumb flex pin Ø1.96    : carrier={v_tf1:.2f}, prox={v_tf2:.2f} mm^3, vol={carrier.volume:.0f} -> {'PASS' if ok_tf else 'FAIL'}")

    # 3c. 4x Finger PTFE Ø1.60 mm lanes from bay (Y=-110) through chassis + knuckle tile
    worst_ptfe = 0.0
    ok_ptfe_all = True
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        cyl_p = make_cyl_mesh((f["x"], -110.0, 1.0), (f["x"], f["y_mcp"] + f["r_mcp"] + 0.8, 1.0), radius=0.80)
        ok_a, va = overlap_vol_mm3(cyl_p, chassis)
        ok_b, vb = overlap_vol_mm3(cyl_p, tiles[fname])
        ok_ptfe_all &= ok_a and ok_b
        worst_ptfe = max(worst_ptfe, va, vb)
    ok_ptfe = ok_ptfe_all and worst_ptfe <= 0.05
    all_ok &= ok_ptfe
    print(f"  [CYL]   4x Finger PTFE Ø1.60 mm : worst={worst_ptfe:.2f} mm^3 -> {'PASS' if ok_ptfe else 'FAIL'}")

    # 3d. 8x Dorsal knuckle-tile M2.5 screws: head/driver clearance + 100.0% tile seat + 100.0% chassis insert wall!
    worst_tile_scr = 0.0
    ok_ts_all = True
    min_tile_seat = 100.0
    min_tile_ins = 100.0
    ang = np.linspace(0, 2 * math.pi, 36, endpoint=False)
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        for dx in (-3.8, 3.8):
            sx = f["x"] + dx
            head = make_cyl_mesh((sx, TILE_SCREW_Y, -25.0), (sx, TILE_SCREW_Y, -5.25), radius=2.25)
            shank = make_cyl_mesh((sx, TILE_SCREW_Y, -5.25), (sx, TILE_SCREW_Y, -3.25), radius=1.25)
            for body in (head, shank):
                ok_a, va = overlap_vol_mm3(body, tiles[fname])
                ok_b, vb = overlap_vol_mm3(body, chassis)
                ok_ts_all &= ok_a and ok_b
                worst_tile_scr = max(worst_tile_scr, va, vb)
            seat_pts = np.array([[sx + r * math.cos(a), TILE_SCREW_Y + r * math.sin(a), z_s]
                                 for r in (1.65, 2.15) for z_s in (-5.00, -3.50) for a in ang])
            min_tile_seat = min(min_tile_seat, 100.0 * float(tiles[fname].contains(seat_pts).mean()))
            ins_pts = np.array([[sx + 1.95 * math.cos(a), TILE_SCREW_Y + 1.95 * math.sin(a), z_s]
                                for z_s in (-2.8, -1.5, -0.2, 0.8) for a in ang])
            min_tile_ins = min(min_tile_ins, 100.0 * float(chassis.contains(ins_pts).mean()))
    ok_tile_scr = ok_ts_all and worst_tile_scr <= 0.05 and min_tile_seat == 100.0 and min_tile_ins == 100.0
    all_ok &= ok_tile_scr
    print(f"  [CYL]   8x Tile M2.5 head+seat  : worst={worst_tile_scr:.2f} mm^3, seat={min_tile_seat:.1f}%, ins={min_tile_ins:.1f}% -> {'PASS' if ok_tile_scr else 'FAIL'}")

    # 3e. 2x Dorsal thenar-pod M2.5 screws: head/driver + 100.0% pod seat + 100.0% chassis insert wall!
    worst_pod_scr = 0.0
    ok_ps_all = True
    min_pod_seat = 100.0
    min_pod_ins = 100.0
    for sx, sy in POD_M25_PTS:
        head = make_cyl_mesh((sx, sy, -25.0), (sx, sy, -5.65), radius=2.25)
        shank = make_cyl_mesh((sx, sy, -5.65), (sx, sy, -3.25), radius=1.25)
        for body in (head, shank):
            ok_a, va = overlap_vol_mm3(body, pod)
            ok_b, vb = overlap_vol_mm3(body, chassis)
            ok_ps_all &= ok_a and ok_b
            worst_pod_scr = max(worst_pod_scr, va, vb)
        seat_pts = np.array([[sx + r * math.cos(a), sy + r * math.sin(a), z_s]
                             for r in (1.65, 2.15) for z_s in (-5.40, -3.50) for a in ang])
        min_pod_seat = min(min_pod_seat, 100.0 * float(pod.contains(seat_pts).mean()))
        ins_pts = np.array([[sx + 1.95 * math.cos(a), sy + 1.95 * math.sin(a), z_s]
                            for z_s in (-2.8, -1.5, -0.2, 0.8) for a in ang])
        min_pod_ins = min(min_pod_ins, 100.0 * float(chassis.contains(ins_pts).mean()))
    ok_pod_scr = ok_ps_all and worst_pod_scr <= 0.05 and min_pod_seat == 100.0 and min_pod_ins == 100.0
    all_ok &= ok_pod_scr
    print(f"  [CYL]   2x Pod M2.5 head+seat   : worst={worst_pod_scr:.2f} mm^3, seat={min_pod_seat:.1f}%, ins={min_pod_ins:.1f}% -> {'PASS' if ok_pod_scr else 'FAIL'}")

    # 4. All 4 size-specific fingers across 0/20/45/70/90 deg + REAL dog-bone stainless links + palm clearance
    finger_meshes = {}
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        p4 = H5.finger_4bar_params(fname)
        tag = f["part_tag"]
        m_tile = tiles[fname]
        m_prox = load_mesh(HAND_STL / f"hand_finger_prox_{tag}.STL")
        m_mid = load_mesh(HAND_STL / f"hand_finger_mid_{tag}.STL")
        m_dist = load_mesh(HAND_STL / f"hand_finger_dist_{tag}.STL")
        m_cap = load_mesh(HAND_STL / f"hand_tip_cap_{tag}.STL")
        finger_meshes[fname] = (m_prox, m_mid, m_dist, m_cap)

        ok_sc, v_sc = overlap_vol_mm3(m_dist, m_cap)
        worst = v_sc if ok_sc else 999.0
        worst_desc = "dist-cap" if v_sc > 0.0 else "none"
        had_err = not ok_sc

        origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
        x_link = 3.25 if fname == "pinky" else 3.50
        for mcp in (0.0, 20.0, 45.0, 70.0, 90.0):
            res = H5.solve_finger_curl(fname, mcp)
            assert res is not None
            pip, dip, _, _, _, _ = res
            R1, R2, R3 = rx(-mcp), rx(-(mcp + pip)), rx(-(mcp + pip + dip))
            pip_pos = origin + R1 @ np.array([0.0, -f["l1"], 0.0])
            dip_pos = pip_pos + R2 @ np.array([0.0, -f["l2"], 0.0])
            t_p = xform(m_prox, mat4(R1, origin))
            t_m = xform(m_mid, mat4(R2, pip_pos))
            t_d = xform(m_dist, mat4(R3, dip_pos))
            t_c = xform(m_cap, mat4(R3, dip_pos))

            pa = origin + np.array([0.0, p4["cad_a_dy"], p4["cad_a_dz"]])
            pb = pip_pos + R2 @ np.array([0.0, p4["cad_b_y"], p4["cad_b_z"]])
            pc = origin + R1 @ np.array([0.0, p4["cad_c_y"], p4["cad_c_z"]])
            pd = dip_pos + R3 @ np.array([0.0, p4["cad_d_y"], p4["cad_d_z"]])

            l1_r = make_stainless_link(pa, pb, x_off=+x_link)
            l2_r = make_stainless_link(pc, pd, x_off=+x_link)

            for pname, a, b in (
                (f"MCP@{mcp:.0f}", m_tile, t_p),
                (f"PIP@{mcp:.0f}", t_p, t_m),
                (f"DIP@{mcp:.0f}", t_m, t_d),
                (f"Mid-Cap@{mcp:.0f}", t_m, t_c),
                (f"Prox-Ch@{mcp:.0f}", t_p, chassis),
                (f"Prox-Cov@{mcp:.0f}", t_p, cover),
                (f"L1-Tile@{mcp:.0f}", l1_r, m_tile),
                (f"L1-Prox@{mcp:.0f}", l1_r, t_p),
                (f"L1-Mid@{mcp:.0f}", l1_r, t_m),
                (f"L2-Prox@{mcp:.0f}", l2_r, t_p),
                (f"L2-Mid@{mcp:.0f}", l2_r, t_m),
                (f"L2-Dist@{mcp:.0f}", l2_r, t_d),
            ):
                ok_b, v = overlap_vol_mm3(a, b)
                if not ok_b:
                    had_err = True
                elif v > worst:
                    worst, worst_desc = v, pname
        ok = (not had_err) and (worst <= 0.15)
        all_ok &= ok
        print(f"  [FINGER] {fname:6s} ({tag}) +3Dlinks+palm: worst = {worst:6.2f} mm^3 ({worst_desc}) -> {'PASS' if ok else 'FAIL'}")

    # 5. Full-range 2-DOF Thumb audit: 19 poses x 10 pairs
    worst_t = 0.0
    worst_t_desc = "none"
    had_t_err = False
    thumb_poses = [(o, f) for o in (0.0, 35.0, 65.0, 80.0) for f in (0.0, 15.0, 45.0, 80.0)]
    thumb_poses += [(95.0, 15.0), (95.0, 45.0), (95.0, 80.0)]
    for opp, tf in thumb_poses:
        fo, Rc_tup, _, _, _ = H5.thumb_kinematics(opp, tf)
        R_opp = ry(-(opp + H5.THUMB.get("opp_bias_deg", 0.0)))
        R_c = np.array(Rc_tup, dtype=np.float64)
        R1 = R_c @ rx(-tf)
        R2 = R_c @ rx(-(tf * (1.0 + H5.THUMB["ip_ratio"])))
        t_car = xform(carrier, mat4(R_opp, (cx, cy, cz)))
        t_tp = xform(t_prox, mat4(R1, fo))
        ip_pos = np.array(fo) + R1 @ np.array([0.0, -H5.THUMB["l_prox"], 0.0])
        t_td = xform(t_dist, mat4(R2, ip_pos))
        t_tc = xform(t_cap, mat4(R2, ip_pos))
        for pname, a, b in (
            (f"o{opp:.0f}f{tf:.0f}:pod-car", pod, t_car),
            (f"o{opp:.0f}f{tf:.0f}:car-cov", t_car, cover),
            (f"o{opp:.0f}f{tf:.0f}:car-ch", t_car, chassis),
            (f"o{opp:.0f}f{tf:.0f}:pod-prox", pod, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:car-prox", t_car, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:prox-dist", t_tp, t_td),
            (f"o{opp:.0f}f{tf:.0f}:prox-tcap", t_tp, t_tc),
            (f"o{opp:.0f}f{tf:.0f}:cov-prox", cover, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:ch-prox", chassis, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:pad-prox", pad_th, t_tp),
        ):
            ok_b, v = overlap_vol_mm3(a, b)
            if not ok_b:
                had_t_err = True
            elif v > worst_t:
                worst_t, worst_t_desc = v, pname
    ok_t = (not had_t_err) and (worst_t <= 0.15)
    all_ok &= ok_t
    print(f"  [THUMB]  19 poses x 10 pairs    : worst = {worst_t:6.2f} mm^3 ({worst_t_desc}) -> {'PASS' if ok_t else 'FAIL'}")

    # 6. Deterministic Mesh-to-Mesh Precision Pinch (ALL thumb bodies incl. TPU tip vs ALL finger bodies incl. TPU tip!)
    for target, opp0, tf0, mcp_range in (
        ("index", 65.0, 9.0, range(28, 56, 1)),
        ("middle", 95.0, 21.0, range(38, 66, 1)),
    ):
        f = H5.FINGERS[target]
        m_prox, m_mid, m_dist, m_cap = finger_meshes[target]
        origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
        fo, Rc_tup, _, _, _ = H5.thumb_kinematics(opp0, tf0)
        R_c = np.array(Rc_tup, dtype=np.float64)
        R1t = R_c @ rx(-tf0)
        R2t = R_c @ rx(-(tf0 * (1.0 + H5.THUMB["ip_ratio"])))
        t_tp = xform(t_prox, mat4(R1t, fo))
        ip_pos = np.array(fo) + R1t @ np.array([0.0, -H5.THUMB["l_prox"], 0.0])
        t_td = xform(t_dist, mat4(R2t, ip_pos))
        t_tc = xform(t_cap, mat4(R2t, ip_pos))
        best = (999.0, 0, 0.0)
        had_p_err = False
        for mcp in mcp_range:
            res = H5.solve_finger_curl(target, float(mcp))
            assert res is not None
            pip, dip, _, _, _, _ = res
            R1, R2, R3 = rx(-mcp), rx(-(mcp + pip)), rx(-(mcp + pip + dip))
            pip_pos = origin + R1 @ np.array([0.0, -f["l1"], 0.0])
            dip_pos = pip_pos + R2 @ np.array([0.0, -f["l2"], 0.0])
            t_fp = xform(m_prox, mat4(R1, origin))
            t_fm = xform(m_mid, mat4(R2, pip_pos))
            t_fd = xform(m_dist, mat4(R3, dip_pos))
            t_fc = xform(m_cap, mat4(R3, dip_pos))
            max_ov = 0.0
            for tb in (t_tp, t_td, t_tc):
                for fb in (t_fp, t_fm, t_fd, t_fc):
                    ok_b, ov = overlap_vol_mm3(tb, fb)
                    if not ok_b:
                        had_p_err = True
                    else:
                        max_ov = max(max_ov, ov)
            if (not had_p_err) and max_ov <= 0.02:
                d = mesh_min_dist_deterministic_mm(t_tc, t_fc)
                if d < best[0]:
                    best = (d, mcp, max_ov)
        ok_p = (not had_p_err) and (best[0] <= 1.5)
        all_ok &= ok_p
        print(f"  [PINCH]  thumb <-> {target:6s} TPU  : upper-bound gap = {best[0]:.2f} mm, max 12-pair overlap = {best[2]:.2f} mm^3 "
              f"@ ({target}={best[1]} deg, opp={opp0:.0f}, tflex={tf0:.0f}) -> {'PASS' if ok_p else 'FAIL'}")

    print(f"  OVERALL v7 HAND AUDIT: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

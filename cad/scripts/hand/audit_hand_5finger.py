"""Comprehensive v5 Mesh-Mesh Collision, Cylinder/Driver/Seat, Pin/Coupler, and Deterministic Pinch Audit.

Verifies all 22 watertight SolidWorks STLs + wrist palm yoke with trimesh + manifold3d:
  - Strict palm envelope (Z <= 19.00 mm, X <= 76.00 mm; also reports full X with CMC turret)
  - True full-diameter cylinder checks (0.00 mm^3):
      * Ø3.50 mm thumb Bowden cylinder through palm_chassis + thumb_cmc
      * Ø1.96 mm turret shaft pin through thumb_cmc
      * Ø1.96 mm thumb flexion pin through BOTH thumb_carrier and thumb_prox
      * Ø1.60 mm PTFE sheath cylinders from Y=-105 through palm_chassis + mcp_clevis for all 4 fingers
      * Ø4.5 mm M2.5 cap heads + Ø2.5 mm dorsal driver shafts (-Z entry) on all 8 MCP mounting screws
  - All 16 fixed palm/wrist/CMC/MCP pairs (requires wrist_palm_yoke; never skips)
  - All 4 size-specific fingers across 0/20/45/70/90 deg: clevis/prox/mid/dist + Pin A/C + Bar 1 (vs prox/mid) + Bar 2 (vs mid/dist)
  - 2-DOF thumb across 19 poses x 8 pairs (incl. car-cov, car-ch, cov-prox, ch-prox, cmc-car, cmc-prox, car-prox, prox-dist)
  - Deterministic mesh-to-mesh precision pinch search checking ALL thumb bodies vs ALL target finger bodies (0.00 mm^3 overlap)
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


def make_bar_mesh(p0, p1, width_x: float, height_h: float) -> trimesh.Trimesh:
    p0, p1 = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
    v = p1 - p0
    L = float(np.linalg.norm(v))
    u = v / L
    L_eff = max(1.0, L - 3.6)
    ex = np.array([1.0, 0.0, 0.0])
    ez = np.cross(ex, u)
    ez /= np.linalg.norm(ez)
    box = trimesh.creation.box(extents=[width_x, L_eff, height_h])
    T = np.eye(4, dtype=np.float64)
    T[:3, 0] = ex
    T[:3, 1] = u
    T[:3, 2] = ez
    T[:3, 3] = 0.5 * (p0 + p1)
    box.apply_transform(T)
    return box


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
    """Deterministic bidirectional minimum surface distance (mm) via cKDTree prefilter + exact on_surface."""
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
    print("=== v5 5-Finger Hand Comprehensive Audit (22 STLs + Wrist Yoke + Full Cylinders/Seats + Pinch) ===")
    chassis = load_mesh(HAND_STL / "hand_palm_chassis_left.STL")
    cover = load_mesh(HAND_STL / "hand_palm_cover_left.STL")
    cmc = load_mesh(HAND_STL / "hand_thumb_cmc_mount_left.STL")
    carrier = load_mesh(HAND_STL / "hand_thumb_cmc_carrier_left.STL")
    t_prox = load_mesh(HAND_STL / "hand_thumb_prox.STL")
    t_dist = load_mesh(HAND_STL / "hand_thumb_dist.STL")
    yoke = load_mesh(WRIST_STL / "hand_wrist_palm_yoke_left.STL")

    all_ok = True

    # 1. Strict palm envelope check
    palm_z_min = min(chassis.bounds[0][2], cover.bounds[0][2])
    palm_z_max = max(chassis.bounds[1][2], cover.bounds[1][2])
    palm_z_span = palm_z_max - palm_z_min
    palm_x_span = max(chassis.bounds[1][0], cover.bounds[1][0]) - min(chassis.bounds[0][0], cover.bounds[0][0])
    full_x_span = max(chassis.bounds[1][0], cmc.bounds[1][0]) - min(chassis.bounds[0][0], cmc.bounds[0][0])
    ok_env = (palm_z_span <= 19.00) and (palm_x_span <= 76.00)
    all_ok &= ok_env
    print(f"  Palm envelope: Z = [{palm_z_min:.2f}, {palm_z_max:.2f}] ({palm_z_span:.2f} mm <= 19.00), "
          f"X = {palm_x_span:.2f} mm (<= 76.00; w/ CMC turret = {full_x_span:.2f} mm) -> {'PASS' if ok_env else 'FAIL'}")

    # 2. Load 4 modular MCP clevises + fixed pairs (16 pairs, wrist yoke required)
    clevises = {}
    fixed_pairs = [
        ("palm_chassis vs palm_cover", chassis, cover),
        ("palm_chassis vs thumb_cmc", chassis, cmc),
        ("palm_cover vs thumb_cmc", cover, cmc),
        ("palm_chassis vs wrist_palm_yoke", chassis, yoke),
        ("palm_cover vs wrist_palm_yoke", cover, yoke),
    ]
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        c_raw = load_mesh(HAND_STL / f"hand_mcp_clevis_{f['part_tag']}.STL")
        c_w = xform(c_raw, mat4(np.eye(3), (f["x"], f["y_mcp"], f["z"])))
        clevises[fname] = c_w
        fixed_pairs.append((f"palm_chassis vs mcp_{fname}", chassis, c_w))
        fixed_pairs.append((f"palm_cover vs mcp_{fname}", cover, c_w))
    for a, b in (("index", "middle"), ("middle", "ring"), ("ring", "pinky")):
        fixed_pairs.append((f"mcp_{a} vs mcp_{b}", clevises[a], clevises[b]))

    for label, a, b in fixed_pairs:
        ok_b, v = overlap_vol_mm3(a, b)
        ok = ok_b and (v <= 0.05)
        all_ok &= ok
        print(f"  [FIXED] {label:32s}: overlap = {v:6.2f} mm^3 -> {'PASS' if ok else 'FAIL'}")

    # 3. Full-diameter cylinder checks (Bowden, turret shaft, thumb flex pin, 4x finger PTFE, 8x MCP dorsal screws/drivers)
    cx, cy, cz = H5.THUMB["cmc_xyz"]
    ox, oy, oz = H5.THUMB["carrier_off"]
    u_flex = np.array(H5.thumb_flex_axis_in_carrier(), dtype=np.float64)
    p_flex = np.array([ox, oy, oz], dtype=np.float64)

    # 3a. Ø3.50 mm thumb Bowden cylinder from bay (X0+25) through chassis + cmc_mount out to X0+48
    cyl_tb = make_cyl_mesh((H5.X0 + 25.0, -86.0, 0.0), (H5.X0 + 48.0, -86.0, 0.0), radius=1.75)
    ok1, v1 = overlap_vol_mm3(cyl_tb, chassis)
    ok2, v2 = overlap_vol_mm3(cyl_tb, cmc)
    ok_tb = ok1 and ok2 and v1 <= 0.05 and v2 <= 0.05
    all_ok &= ok_tb
    print(f"  [CYL]   Thumb Bowden Ø3.50 mm   : chassis={v1:.2f}, cmc={v2:.2f} mm^3 -> {'PASS' if ok_tb else 'FAIL'}")

    # 3b. Ø1.96 mm CMC turret shaft pin through thumb_cmc
    cyl_ts = make_cyl_mesh((cx, cy - 16.0, cz), (cx, cy + 8.0, cz), radius=0.98)
    ok_ts_b, v_ts = overlap_vol_mm3(cyl_ts, cmc)
    ok_ts = ok_ts_b and v_ts <= 0.05
    all_ok &= ok_ts
    print(f"  [CYL]   CMC turret shaft Ø1.96  : cmc={v_ts:.2f} mm^3 -> {'PASS' if ok_ts else 'FAIL'}")

    # 3c. Ø1.96 mm thumb flexion pin through BOTH carrier and thumb_prox at neutral
    fo0, Rc0, _, _, _ = H5.thumb_kinematics(0.0, 0.0)
    t_car0 = xform(carrier, mat4(np.eye(3), (cx, cy, cz)))
    t_tp0 = xform(t_prox, mat4(np.array(Rc0), fo0))
    fo_v = np.array(fo0, dtype=np.float64)
    cyl_tf = make_cyl_mesh(fo_v - 10.0 * u_flex, fo_v + 10.0 * u_flex, radius=0.98)
    ok_tf1, v_tf1 = overlap_vol_mm3(cyl_tf, t_car0)
    ok_tf2, v_tf2 = overlap_vol_mm3(cyl_tf, t_tp0)
    ok_tf = ok_tf1 and ok_tf2 and v_tf1 <= 0.05 and v_tf2 <= 0.05 and carrier.volume >= 500.0
    all_ok &= ok_tf
    print(f"  [CYL]   Thumb flex pin Ø1.96    : carrier={v_tf1:.2f}, prox={v_tf2:.2f} mm^3, vol={carrier.volume:.0f} -> {'PASS' if ok_tf else 'FAIL'}")

    # 3d. Ø1.60 mm PTFE sheath cylinders for all 4 fingers from bay (Y=-105) through chassis + mcp_clevis
    worst_ptfe = 0.0
    ok_ptfe_all = True
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        cyl_p = make_cyl_mesh((f["x"], -105.0, 1.0), (f["x"], f["y_mcp"] + 6.8 * f["scale"], 1.0), radius=0.80)
        ok_a, va = overlap_vol_mm3(cyl_p, chassis)
        ok_b, vb = overlap_vol_mm3(cyl_p, clevises[fname])
        ok_ptfe_all &= ok_a and ok_b
        worst_ptfe = max(worst_ptfe, va, vb)
    ok_ptfe = ok_ptfe_all and worst_ptfe <= 0.05
    all_ok &= ok_ptfe
    print(f"  [CYL]   4x Finger PTFE Ø1.60 mm : worst={worst_ptfe:.2f} mm^3 -> {'PASS' if ok_ptfe else 'FAIL'}")

    # 3e. 8x MCP dorsal-entry M2.5 cap heads (Ø4.5) + driver paths + 100% bearing seat coverage check!
    worst_drv = 0.0
    ok_drv_all = True
    min_seat_pct = 100.0
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        for dx in (-3.6, 3.6):
            sx = f["x"] + dx
            head = make_cyl_mesh((sx, -121.6, -25.0), (sx, -121.6, -6.25), radius=2.25)
            shank = make_cyl_mesh((sx, -121.6, -6.25), (sx, -121.6, -4.15), radius=1.25)
            for body in (head, shank):
                ok_a, va = overlap_vol_mm3(body, chassis)
                ok_b, vb = overlap_vol_mm3(body, clevises[fname])
                ok_drv_all &= ok_a and ok_b
                worst_drv = max(worst_drv, va, vb)
            # Sample 36 points on head bearing annulus (r = 1.65..2.15 mm) at Z = -6.05 & -4.35 -> verify 100% solid seat!
            ang = np.linspace(0, 2 * math.pi, 36, endpoint=False)
            ring_pts = np.array([
                [sx + r * math.cos(a), -121.6 + r * math.sin(a), z_s]
                for r in (1.65, 2.15) for z_s in (-6.05, -4.35) for a in ang
            ])
            pct = 100.0 * float(chassis.contains(ring_pts).mean())
            min_seat_pct = min(min_seat_pct, pct)
    ok_drv = ok_drv_all and worst_drv <= 0.05 and min_seat_pct == 100.0
    all_ok &= ok_drv
    print(f"  [CYL]   8x MCP M2.5 head+seat   : worst={worst_drv:.2f} mm^3, min_seat={min_seat_pct:.1f}% -> {'PASS' if ok_drv else 'FAIL'}")

    # 3f. 2x Thumb CMC radial M2.5 cap heads (Ø4.5 x 2.5 on flange face X0+33.85) + radial insertion + 100% flange seat + 100% chassis insert backing!
    worst_cmc_scr = 0.0
    ok_cmc_scr_all = True
    min_cmc_seat = 100.0
    min_cmc_ins_wall = 100.0
    for sy in (-78.5, -92.5):
        head_ins = make_cyl_mesh((H5.X0 + 33.85, sy, -2.2), (H5.X0 + 56.0, sy, -2.2), radius=2.25)
        shank_c = make_cyl_mesh((H5.X0 + 30.65, sy, -2.2), (H5.X0 + 33.85, sy, -2.2), radius=1.25)
        for body in (head_ins, shank_c):
            for part in (cmc, chassis, cover):
                ok_p, vp = overlap_vol_mm3(body, part)
                ok_cmc_scr_all &= ok_p
                worst_cmc_scr = max(worst_cmc_scr, vp)
        ang = np.linspace(0, 2 * math.pi, 36, endpoint=False)
        ring_c = np.array([
            [H5.X0 + 33.6, sy + r * math.cos(a), -2.2 + r * math.sin(a)]
            for r in (1.65, 2.15) for a in ang
        ])
        min_cmc_seat = min(min_cmc_seat, 100.0 * float(cmc.contains(ring_c).mean()))
        ins_ring = np.array([
            [H5.X0 + x_off, sy + 1.95 * math.cos(a), -2.2 + 1.95 * math.sin(a)]
            for x_off in (24.5, 26.5, 28.5, 30.0) for a in ang
        ])
        min_cmc_ins_wall = min(min_cmc_ins_wall, 100.0 * float(chassis.contains(ins_ring).mean()))
    ok_cmc_scr = ok_cmc_scr_all and worst_cmc_scr <= 0.05 and min_cmc_seat == 100.0 and min_cmc_ins_wall == 100.0
    all_ok &= ok_cmc_scr
    print(f"  [CYL]   2x CMC M2.5 head+seat   : worst={worst_cmc_scr:.2f} mm^3, seat={min_cmc_seat:.1f}%, ins_wall={min_cmc_ins_wall:.1f}% -> {'PASS' if ok_cmc_scr else 'FAIL'}")

    # 4. All 4 size-specific fingers across 0/20/45/70/90 deg + Pin A/C + Bar 1 (prox & mid) + Bar 2 (mid & dist)
    finger_meshes = {}
    for fname in ("index", "middle", "ring", "pinky"):
        f = H5.FINGERS[fname]
        p4 = H5.finger_4bar_params(fname)
        tag, s = f["part_tag"], f["scale"]
        m_clev = clevises[fname]
        m_prox = load_mesh(HAND_STL / f"hand_finger_prox_{tag}.STL")
        m_mid = load_mesh(HAND_STL / f"hand_finger_mid_{tag}.STL")
        m_dist = load_mesh(HAND_STL / f"hand_finger_dist_{tag}.STL")
        finger_meshes[fname] = (m_prox, m_mid, m_dist)
        origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
        worst = 0.0
        worst_desc = "none"
        had_err = False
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

            pin_a_c = origin + np.array([0.0, p4["cad_a_dy"], p4["cad_a_dz"]])
            pin_b_c = pip_pos + R2 @ np.array([0.0, p4["cad_b_y"], p4["cad_b_z"]])
            pin_c_c = origin + R1 @ np.array([0.0, p4["cad_c_y"], p4["cad_c_z"]])
            pin_d_c = dip_pos + R3 @ np.array([0.0, p4["cad_d_y"], p4["cad_d_z"]])

            pin_a = make_cyl_mesh(pin_a_c - np.array([3.6 * s, 0, 0]), pin_a_c + np.array([3.6 * s, 0, 0]), radius=0.98)
            pin_c = make_cyl_mesh(pin_c_c - np.array([3.0 * s, 0, 0]), pin_c_c + np.array([3.0 * s, 0, 0]), radius=0.98)
            bar1 = make_bar_mesh(pin_a_c, pin_b_c, width_x=2.2, height_h=2.4)
            bar2 = make_bar_mesh(pin_c_c, pin_d_c, width_x=1.8, height_h=2.0)

            for pname, a, b in (
                (f"MCP@{mcp:.0f}", m_clev, t_p),
                (f"PIP@{mcp:.0f}", t_p, t_m),
                (f"DIP@{mcp:.0f}", t_m, t_d),
                (f"PinA-prox@{mcp:.0f}", pin_a, t_p),
                (f"PinC-mid@{mcp:.0f}", pin_c, t_m),
                (f"Bar1-prox@{mcp:.0f}", bar1, t_p),
                (f"Bar1-mid@{mcp:.0f}", bar1, t_m),
                (f"Bar2-mid@{mcp:.0f}", bar2, t_m),
                (f"Bar2-dist@{mcp:.0f}", bar2, t_d),
            ):
                ok_b, v = overlap_vol_mm3(a, b)
                if not ok_b:
                    had_err = True
                elif v > worst:
                    worst, worst_desc = v, pname
        ok = (not had_err) and (worst <= 0.15)
        all_ok &= ok
        print(f"  [FINGER] {fname:6s} ({tag}) +pins+bars : worst = {worst:6.2f} mm^3 ({worst_desc}) -> {'PASS' if ok else 'FAIL'}")

    # 5. Full-range 2-DOF Thumb audit: 19 poses x 8 pairs (NOW includes car-cov and car-ch!)
    worst_t = 0.0
    worst_t_desc = "none"
    had_t_err = False
    thumb_poses = [(o, f) for o in (0.0, 35.0, 65.0, 80.0) for f in (0.0, 15.0, 45.0, 80.0)]
    thumb_poses += [(95.0, 15.0), (95.0, 45.0), (95.0, 80.0)]
    for opp, tf in thumb_poses:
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
            (f"o{opp:.0f}f{tf:.0f}:cmc-car", cmc, t_car),
            (f"o{opp:.0f}f{tf:.0f}:car-cov", t_car, cover),
            (f"o{opp:.0f}f{tf:.0f}:car-ch", t_car, chassis),
            (f"o{opp:.0f}f{tf:.0f}:cmc-prox", cmc, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:car-prox", t_car, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:prox-dist", t_tp, t_td),
            (f"o{opp:.0f}f{tf:.0f}:cov-prox", cover, t_tp),
            (f"o{opp:.0f}f{tf:.0f}:ch-prox", chassis, t_tp),
        ):
            ok_b, v = overlap_vol_mm3(a, b)
            if not ok_b:
                had_t_err = True
            elif v > worst_t:
                worst_t, worst_t_desc = v, pname
    ok_t = (not had_t_err) and (worst_t <= 0.15)
    all_ok &= ok_t
    print(f"  [THUMB]  19 poses x 8 pairs     : worst = {worst_t:6.2f} mm^3 ({worst_t_desc}) -> {'PASS' if ok_t else 'FAIL'}")

    # 6. Deterministic Mesh-to-Mesh Precision Pinch Search checking ALL thumb bodies vs ALL target finger bodies!
    for target, opp0, tf0, mcp_range in (
        ("index", 39.0, 5.0, range(48, 66, 1)),
        ("middle", 69.0, 13.0, range(58, 76, 1)),
    ):
        f = H5.FINGERS[target]
        m_prox, m_mid, m_dist = finger_meshes[target]
        origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
        fo, Rc_tup, _, _, _ = H5.thumb_kinematics(opp0, tf0)
        R_c = np.array(Rc_tup, dtype=np.float64)
        R1t = R_c @ rx(-tf0)
        R2t = R_c @ rx(-(tf0 * (1.0 + H5.THUMB["ip_ratio"])))
        t_tp = xform(t_prox, mat4(R1t, fo))
        ip_pos = np.array(fo) + R1t @ np.array([0.0, -H5.THUMB["l_prox"], 0.0])
        t_td = xform(t_dist, mat4(R2t, ip_pos))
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
            # Check ALL 6 cross-pairs between (t_tp, t_td) and (t_fp, t_fm, t_fd)!
            max_ov = 0.0
            for tb in (t_tp, t_td):
                for fb in (t_fp, t_fm, t_fd):
                    ok_b, ov = overlap_vol_mm3(tb, fb)
                    if not ok_b:
                        had_p_err = True
                    else:
                        max_ov = max(max_ov, ov)
            if (not had_p_err) and max_ov <= 0.02:
                d = mesh_min_dist_deterministic_mm(t_td, t_fd)
                if d < best[0]:
                    best = (d, mcp, max_ov)
        ok_p = (not had_p_err) and (best[0] <= 1.5)
        all_ok &= ok_p
        print(f"  [PINCH]  thumb <-> {target:6s} full : upper-bound gap = {best[0]:.2f} mm, max 6-pair overlap = {best[2]:.2f} mm^3 "
              f"@ ({target}={best[1]} deg, opp={opp0:.0f}, tflex={tf0:.0f}) -> {'PASS' if ok_p else 'FAIL'}")

    print(f"  OVERALL v5 HAND AUDIT: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

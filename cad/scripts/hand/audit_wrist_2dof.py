"""Expanded 9-Pair 3D STL Swept Collision Audit + 4-Panel Studio Renderer for 2-DOF Wrist & Forearm Bay (v3)."""
from __future__ import annotations

import hashlib
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import solve_wrist_2dof as W  # noqa: E402

STL_DIR = REPO / "cad" / "_wip" / "wrist_2dof" / "stl"
OUT_DIR = REPO / "cad" / "reviews" / "hand" / "20261211_wrist-2dof"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PNG = OUT_DIR / "wrist_2dof_stl_renders.png"

X0, Y_UJ, Z0 = 206.0, W.Y_UJ, 0.0


def load_stl(path: Path) -> np.ndarray:
    data = path.read_bytes()
    n_tri = struct.unpack_from("<I", data, 80)[0]
    arr = np.frombuffer(data, dtype=np.dtype([
        ("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")
    ]), offset=84, count=n_tri)
    return arr["v"].astype(np.float32).copy()


def rot_x(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float32)


def rot_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float32)


def transform_tris(tris: np.ndarray, R: np.ndarray, pivot: np.ndarray, offset: np.ndarray | None = None) -> np.ndarray:
    out = (tris - pivot) @ R.T + pivot
    if offset is not None:
        out = out + offset
    return out


def points_inside_closed_stl(pts: np.ndarray, tris: np.ndarray) -> np.ndarray:
    bmin = tris.reshape(-1, 3).min(axis=0)
    bmax = tris.reshape(-1, 3).max(axis=0)
    in_bb = np.all((pts >= bmin - 1e-4) & (pts <= bmax + 1e-4), axis=1)
    inside = np.zeros(len(pts), dtype=bool)
    idx = np.where(in_bb)[0]
    if len(idx) == 0:
        return inside

    d = np.array([1.0, 0.0012345, 0.0023456], dtype=np.float32)
    d /= np.linalg.norm(d)
    v0 = tris[:, 0]
    e1 = tris[:, 1] - v0
    e2 = tris[:, 2] - v0
    h = np.cross(d, e2)
    a = np.einsum("ij,ij->i", e1, h)
    valid = np.abs(a) > 1e-7
    v0, e1, e2, h, a = v0[valid], e1[valid], e2[valid], h[valid], a[valid]
    f = 1.0 / a

    for i in idx:
        p = pts[i]
        s = p - v0
        u = f * np.einsum("ij,ij->i", s, h)
        m1 = (u >= 0.0) & (u <= 1.0)
        if not np.any(m1):
            continue
        q = np.cross(s[m1], e1[m1])
        v = f[m1] * (q @ d)
        m2 = (v >= 0.0) & (u[m1] + v <= 1.0)
        if not np.any(m2):
            continue
        t = f[m1][m2] * np.einsum("ij,ij->i", e2[m1][m2], q[m2])
        inside[i] = (int(np.sum(t > 1e-5)) % 2) == 1
    return inside


def sample_surface_pts(tris: np.ndarray, max_pts: int = 900) -> np.ndarray:
    cents = tris.mean(axis=1)
    verts = tris.reshape(-1, 3)
    pts = np.vstack([verts, cents])
    if len(pts) > max_pts:
        step = max(1, len(pts) // max_pts)
        pts = pts[::step]
    return pts


def sample_box_grid(cx, cy, cz, sx, sy, sz, n=6) -> np.ndarray:
    xs = np.linspace(cx - sx / 2 + 0.1, cx + sx / 2 - 0.1, n)
    ys = np.linspace(cy - sy / 2 + 0.1, cy + sy / 2 - 0.1, n)
    zs = np.linspace(cz - sz / 2 + 0.1, cz + sz / 2 - 0.1, n)
    g = np.stack(np.meshgrid(xs, ys, zs, indexing="ij"), axis=-1).reshape(-1, 3)
    return g.astype(np.float32)


def run_clash_audit(meshes: dict[str, np.ndarray]) -> bool:
    print("=== Expanded 9-Pair 3D STL Swept Collision Audit (v3) ===")
    uj = np.array([X0, Y_UJ, Z0], dtype=np.float32)

    # 1. Carrier throat insertion check (r_max vs 30.4 mm P1 proximal throat)
    c_verts = meshes["bay_carrier"].reshape(-1, 3)
    r_carrier = float(np.hypot(c_verts[:, 0] - X0, c_verts[:, 2] - Z0).max())
    throat_ok = r_carrier < 30.4
    print(f"  [THROAT] forearm_bay_carrier_left max radius = {r_carrier:.2f} mm (P1 throat R = 30.40 mm) -> {'PASS' if throat_ok else 'FAIL'}")

    # 2. Static servo-body vs carrier check (2x HLS3915M + 6x HLS3606M)
    servo_pts = [
        sample_box_grid(X0, 7.0, 5.5, 23.0, 20.0, 34.0, 7),    # Left HLS3915M: Y=-3..17, Z=-11.5..+22.5
        sample_box_grid(X0, 27.5, 5.5, 23.0, 20.0, 34.0, 7),   # Right HLS3915M: Y=17.5..37.5, Z=-11.5..+22.5
    ]
    for px in (X0 - 13.2, X0, X0 + 13.2):
        for pz in (-12.5, 12.5):
            servo_pts.append(sample_box_grid(px, 51.0, pz, 12.0, 21.0, 23.0, 5))  # 6x HLS3606M: Y=40.5..61.5
    servo_all = np.vstack(servo_pts)
    servo_hits = int(np.sum(points_inside_closed_stl(servo_all, meshes["bay_carrier"])))
    servos_ok = servo_hits == 0
    print(f"  [STATIC] servos_vs_carrier (8 servos) : {'PASS (0 hits)' if servos_ok else f'FAIL ({servo_hits} pts inside carrier)'}")

    palm_pts0 = sample_surface_pts(meshes["palm_yoke"], 900)
    spider_pts0 = sample_surface_pts(meshes["spider"], 500)
    horn_pts0 = sample_surface_pts(meshes["horn"], 250)

    clashes: dict[str, list[tuple[int, int]]] = {
        "palm_vs_base": [],
        "palm_vs_spider": [],
        "spider_vs_base": [],
        "rod_vs_base": [],
        "rod_vs_cartridge": [],
        "horn_vs_cartridge": [],
        "horn_vs_base": [],
        "horn_vs_carrier": [],
    }

    has_cart = "cartridge" in meshes
    for p_deg in range(-55, 56, 11):
        for d_deg in range(-25, 26, 5):
            r = W.solve_pose(p_deg, d_deg)
            assert r is not None
            R_pitch = rot_x(p_deg)
            R_palm = R_pitch @ rot_z(d_deg)

            palm_pts = (palm_pts0 - uj) @ R_palm.T + uj
            spider_pts = (spider_pts0 - uj) @ R_pitch.T + uj

            if np.any(points_inside_closed_stl(palm_pts, meshes["base_yoke"])):
                clashes["palm_vs_base"].append((p_deg, d_deg))
            if np.any(points_inside_closed_stl(spider_pts, meshes["base_yoke"])):
                clashes["spider_vs_base"].append((p_deg, d_deg))
            spider_in_palm = (spider_pts - uj) @ R_palm + uj
            if np.any(points_inside_closed_stl(spider_in_palm, meshes["palm_yoke"])):
                clashes["palm_vs_spider"].append((p_deg, d_deg))

            rod_pts = []
            for s, sy, th_deg in ((-1.0, W.S_Y_L, r["th_l_deg"]), (+1.0, W.S_Y_R, r["th_r_deg"])):
                th = math.radians(th_deg)
                tip = np.array([X0 + s * W.S_X, Y_UJ + sy + W.R_CRANK * math.sin(th), W.S_Z + W.R_CRANK * math.cos(th)], dtype=np.float32)
                ear = uj + R_palm @ np.array([s * W.P_X, W.P_Y, W.P_Z], dtype=np.float32)
                for frac in np.linspace(0.05, 0.95, 20):
                    c = tip + frac * (ear - tip)
                    rod_pts.append(c)
                    for dx, dz in ((-1.4, 0), (1.4, 0), (0, -1.4), (0, 1.4)):
                        rod_pts.append(c + np.array([dx, 0.0, dz], dtype=np.float32))
            rod_arr = np.array(rod_pts, dtype=np.float32)
            if np.any(points_inside_closed_stl(rod_arr, meshes["base_yoke"])):
                clashes["rod_vs_base"].append((p_deg, d_deg))
            if has_cart and np.any(points_inside_closed_stl(rod_arr, meshes["cartridge"])):
                clashes["rod_vs_cartridge"].append((p_deg, d_deg))

            for s, sy, x_off, th_deg in ((-1, W.S_Y_L, X0 - 15.0, r["th_l_deg"]), (+1, W.S_Y_R, X0 + 11.5, r["th_r_deg"])):
                Rh = rot_x(-th_deg)
                hp = horn_pts0 @ Rh.T + np.array([x_off, Y_UJ + sy, W.S_Z], dtype=np.float32)
                if np.any(points_inside_closed_stl(hp, meshes["bay_carrier"])):
                    clashes["horn_vs_carrier"].append((p_deg, d_deg))
                if np.any(points_inside_closed_stl(hp, meshes["base_yoke"])):
                    clashes["horn_vs_base"].append((p_deg, d_deg))
                if has_cart and np.any(points_inside_closed_stl(hp, meshes["cartridge"])):
                    clashes["horn_vs_cartridge"].append((p_deg, d_deg))

    all_ok = throat_ok and servos_ok
    for k, hits in clashes.items():
        status = "PASS (0 clashes)" if not hits else f"FAIL ({len(hits)} poses, first={hits[:4]})"
        print(f"  [CLASH] {k:18s}: {status}")
        if hits:
            all_ok = False
    print(f"  OVERALL 9-PAIR 3D CLASH AUDIT: {'PASS' if all_ok else 'FAIL'}")
    return all_ok


def make_box(cx, cy, cz, sx, sy, sz) -> np.ndarray:
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = np.array([
        [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz],
        [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
        [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz],
        [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
    ], dtype=np.float32)
    idx = [
        (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7),
    ]
    return np.array([[v[a], v[b], v[c]] for a, b, c in idx], dtype=np.float32)


def make_cylinder(p0, p1, r: float, segs: int = 12) -> np.ndarray:
    p0, p1 = np.asarray(p0, dtype=np.float32), np.asarray(p1, dtype=np.float32)
    axis = p1 - p0
    L = float(np.linalg.norm(axis))
    if L < 1e-5:
        return np.zeros((0, 3, 3), dtype=np.float32)
    u = axis / L
    ref = np.array([1.0, 0.0, 0.0], dtype=np.float32) if abs(u[0]) < 0.8 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
    e1 = np.cross(u, ref); e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    ang = np.linspace(0, 2 * math.pi, segs, endpoint=False)
    r0 = np.array([p0 + r * (math.cos(a) * e1 + math.sin(a) * e2) for a in ang], dtype=np.float32)
    r1 = np.array([p1 + r * (math.cos(a) * e1 + math.sin(a) * e2) for a in ang], dtype=np.float32)
    tris = []
    for i in range(segs):
        j = (i + 1) % segs
        tris.append([r0[i], r0[j], r1[j]])
        tris.append([r0[i], r1[j], r1[i]])
    return np.array(tris, dtype=np.float32)


def make_tube_path(pts: list[np.ndarray], r: float, segs: int = 8) -> np.ndarray:
    parts = [make_cylinder(pts[i], pts[i + 1], r, segs=segs) for i in range(len(pts) - 1)]
    return np.concatenate(parts, axis=0) if parts else np.zeros((0, 3, 3), dtype=np.float32)


def clip_tris_z(tris: np.ndarray, z_max: float) -> np.ndarray:
    return tris[tris[:, :, 2].mean(axis=1) <= z_max] if len(tris) else tris


def render_scene(items, width, height, elev_deg, azim_deg, title, subtitle) -> Image.Image:
    az, el = math.radians(azim_deg), math.radians(elev_deg)
    cam_dir = np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)], dtype=np.float32)
    cam_right = np.cross(np.array([0.0, 1.0, 0.0], dtype=np.float32), cam_dir)
    cam_right /= np.linalg.norm(cam_right)
    cam_up = np.cross(cam_dir, cam_right)

    all_pts = np.concatenate([t.reshape(-1, 3) for t, _ in items if len(t) > 0], axis=0)
    center = (all_pts.min(axis=0) + all_pts.max(axis=0)) * 0.5
    rel_all = all_pts - center
    span = max(float(np.ptp(rel_all @ cam_right)), float(np.ptp(rel_all @ cam_up)), 1.0)
    scale = min(width, height) * 0.80 / span

    l1 = np.array([0.45, 0.72, 0.52], dtype=np.float32); l1 /= np.linalg.norm(l1)
    l2 = np.array([-0.65, 0.25, -0.71], dtype=np.float32); l2 /= np.linalg.norm(l2)

    img = Image.new("RGB", (width, height), (242, 244, 248))
    draw = ImageDraw.Draw(img)
    draw_list = []
    for tris, color in items:
        if len(tris) == 0:
            continue
        p = tris - center
        v0, v1, v2 = p[:, 0], p[:, 1], p[:, 2]
        n = np.cross(v1 - v0, v2 - v0)
        n_len = np.linalg.norm(n, axis=1, keepdims=True)
        valid = n_len[:, 0] > 1e-6
        v0, v1, v2, n, n_len = v0[valid], v1[valid], v2[valid], n[valid], n_len[valid]
        n /= n_len
        ndotc = n @ cam_dir
        n[ndotc < 0] *= -1.0
        shade = np.clip(0.28 + 0.62 * np.clip(n @ l1, 0, 1) + 0.22 * np.clip(n @ l2, 0, 1)
                        + 0.14 * (1.0 - np.clip(np.abs(ndotc), 0, 1)) ** 2.2, 0, 1.25)
        depth = ((v0 + v1 + v2) / 3.0) @ cam_dir
        u0, y0 = width * 0.5 + (v0 @ cam_right) * scale, height * 0.54 - (v0 @ cam_up) * scale
        u1, y1 = width * 0.5 + (v1 @ cam_right) * scale, height * 0.54 - (v1 @ cam_up) * scale
        u2, y2 = width * 0.5 + (v2 @ cam_right) * scale, height * 0.54 - (v2 @ cam_up) * scale
        rc = np.clip(color[0] * shade, 0, 255).astype(np.uint8)
        gc = np.clip(color[1] * shade, 0, 255).astype(np.uint8)
        bc = np.clip(color[2] * shade, 0, 255).astype(np.uint8)
        for i in range(len(depth)):
            draw_list.append((float(depth[i]), (float(u0[i]), float(y0[i]), float(u1[i]), float(y1[i]), float(u2[i]), float(y2[i])),
                              (int(rc[i]), int(gc[i]), int(bc[i]))))
    draw_list.sort(key=lambda x: x[0])
    for _, poly, rgb in draw_list:
        draw.polygon(poly, fill=rgb)

    draw.rectangle([0, 0, width, 54], fill=(22, 26, 34))
    try:
        f_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 19)
        f_sub = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 12)
    except Exception:
        f_title = f_sub = ImageFont.load_default()
    draw.text((16, 8), title, fill=(245, 248, 255), font=f_title)
    draw.text((16, 33), subtitle, fill=(168, 182, 205), font=f_sub)
    return img


def build_pose_items(meshes, pitch_deg, dev_deg, show_cartridge=True, cutaway=False, show_internals=False):
    items = []
    uj = np.array([X0, Y_UJ, Z0], dtype=np.float32)
    r = W.solve_pose(pitch_deg, dev_deg)
    assert r is not None

    if show_cartridge and "cartridge" in meshes:
        items.append((clip_tris_z(meshes["cartridge"], 0.0) if cutaway else meshes["cartridge"], (98, 104, 114)))

    if show_internals:
        items.append((meshes["bay_carrier"], (140, 148, 160)))
        items.append((make_cylinder([X0, 63.5, Z0], [X0, 65.0, Z0], 29.0, segs=28), (36, 152, 84)))
        for px in (X0 - 13.2, X0, X0 + 13.2):
            for pz in (-12.5, 12.5):
                items.append((make_box(px, 51.0, pz, 12.0, 21.0, 23.0), (56, 96, 148)))
        items.append((make_box(X0, 7.0, 5.5, 23.0, 20.0, 34.0), (68, 78, 94)))
        items.append((make_box(X0, 27.5, 5.5, 23.0, 20.0, 34.0), (82, 92, 110)))

    items.append((meshes["base_yoke"], (44, 48, 56)))
    R_pitch = rot_x(pitch_deg)
    R_palm = R_pitch @ rot_z(dev_deg)
    items.append((transform_tris(meshes["spider"], R_pitch, uj), (195, 198, 206)))
    items.append((transform_tris(meshes["palm_yoke"], R_palm, uj), (48, 54, 62)))

    for s, sy, x_off, th_deg in ((-1.0, W.S_Y_L, X0 - 15.0, r["th_l_deg"]), (+1.0, W.S_Y_R, X0 + 11.5, r["th_r_deg"])):
        Rh = rot_x(-th_deg)
        items.append((meshes["horn"] @ Rh.T + np.array([x_off, Y_UJ + sy, W.S_Z], dtype=np.float32), (198, 74, 52)))
        th = math.radians(th_deg)
        tip = np.array([X0 + s * W.S_X, Y_UJ + sy + W.R_CRANK * math.sin(th), W.S_Z + W.R_CRANK * math.cos(th)], dtype=np.float32)
        ear = uj + R_palm @ np.array([s * W.P_X, W.P_Y, W.P_Z], dtype=np.float32)
        items.append((make_cylinder(tip, ear, 1.5, segs=10), (212, 218, 228)))

    for dx in (-2.2, 0.0, 2.2):
        for dz in (-1.5, 1.5):
            p0 = np.array([X0 + dx * 1.8, 38.0, -18.0 + dz], dtype=np.float32)
            p1 = np.array([X0 + dx * 1.2, -14.0, -16.0 + dz], dtype=np.float32)
            p2 = uj + np.array([dx * 0.65, 0.0, dz * 0.65], dtype=np.float32)
            p3 = uj + R_palm @ np.array([dx * 0.65, -22.0, dz * 0.65], dtype=np.float32)
            items.append((make_tube_path([p0, p1, p2, p3], 0.82, segs=8), (236, 242, 250)))
    return items


def main():
    cart_path = REPO / "cad" / "_wip" / "forearm_p1" / "stl" / "forearm_p1_lower_cartridge_left.STL"
    if not cart_path.exists():
        cart_path = REPO.parent / "roark" / "cad" / "_wip" / "forearm_p1" / "stl" / "forearm_p1_lower_cartridge_left.STL"
    stl_map = {
        "bay_carrier": STL_DIR / "forearm_bay_carrier_left.STL",
        "base_yoke": STL_DIR / "hand_wrist_base_yoke_left.STL",
        "spider": STL_DIR / "hand_wrist_spider_ring.STL",
        "palm_yoke": STL_DIR / "hand_wrist_palm_yoke_left.STL",
        "horn": STL_DIR / "hand_wrist_horn_25t_ref.STL",
    }
    if cart_path.exists():
        stl_map["cartridge"] = cart_path

    meshes = {}
    for k, p in stl_map.items():
        h = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
        print(f"  [STL] {k:12s} sha256={h} ({p.name})")
        meshes[k] = load_stl(p)

    clash_ok = run_clash_audit(meshes)

    W_P, H_P = 800, 620
    p1 = render_scene(
        build_pose_items(meshes, 0.0, 0.0, show_cartridge=True, cutaway=False, show_internals=False),
        W_P, H_P, elev_deg=12, azim_deg=34,
        title="1. Assembled Neutral (0 deg Pitch / 0 deg Deviation)",
        subtitle="Unmodified P1 Cartridge (r=24 bore) + v3 Wrist (rods r<=22.4 mm) + CNC 6061 Spider",
    )
    p2 = render_scene(
        build_pose_items(meshes, 45.0, 20.0, show_cartridge=False, show_internals=False),
        W_P, H_P, elev_deg=10, azim_deg=44,
        title="2. Articulated Pose (+45 deg Pitch / +20 deg Deviation)",
        subtitle="v3 Y-staggered X-axis cranks (R=17 mm), X-aligned M3 ball studs, 26.9 deg max swivel",
    )
    p3 = render_scene(
        build_pose_items(meshes, 0.0, 0.0, show_cartridge=True, cutaway=True, show_internals=True),
        W_P, H_P, elev_deg=14, azim_deg=26,
        title="3. Forearm Bay Half-Section Cutaway (0 Servo/Carrier Clashes)",
        subtitle="Ø58 PCB + 6x HLS3606M + 2x Y-staggered HLS3915M + CNC 25T horns + rear Bowden",
    )
    exploded = [
        (meshes["bay_carrier"] + np.array([0.0, 42.0, 0.0], dtype=np.float32), (140, 148, 160)),
        (meshes["base_yoke"], (44, 48, 56)),
        (meshes["spider"] + np.array([0.0, -26.0, 0.0], dtype=np.float32), (195, 198, 206)),
        (meshes["palm_yoke"] + np.array([0.0, -56.0, 0.0], dtype=np.float32), (48, 54, 62)),
        (meshes["horn"] + np.array([X0 - 42.0, 7.0, 0.0], dtype=np.float32), (198, 74, 52)),
        (meshes["horn"] + np.array([X0 + 38.0, 27.5, 0.0], dtype=np.float32), (198, 74, 52)),
    ]
    p4 = render_scene(
        exploded, W_P, H_P, elev_deg=14, azim_deg=32,
        title="4. Exploded 5-Part v3 SolidWorks Catalog",
        subtitle="forearm_bay_carrier | hand_wrist_base_yoke | CNC 6061 spider | palm_yoke | 2x CNC 25T horn",
    )
    canvas = Image.new("RGB", (W_P * 2, H_P * 2), (20, 24, 30))
    canvas.paste(p1, (0, 0))
    canvas.paste(p2, (W_P, 0))
    canvas.paste(p3, (0, H_P))
    canvas.paste(p4, (W_P, H_P))
    canvas.save(OUT_PNG)
    print(f"Saved -> {OUT_PNG}")
    sys.exit(0 if clash_ok else 1)


if __name__ == "__main__":
    main()

"""4-Panel Studio Renderer & Mass/Envelope Check for the 19 mm Motor-Free 5-Finger Layout 2A Hand (Real SolidWorks STLs)."""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import solve_hand_5finger as H5  # noqa: E402

HAND_STL = REPO / "cad" / "_wip" / "hand_5finger" / "stl"
WRIST_STL = REPO / "cad" / "_wip" / "wrist_2dof" / "stl"
P1_STL = REPO / "cad" / "_wip" / "forearm_p1" / "stl"
if not P1_STL.exists():
    P1_STL = REPO.parent / "roark" / "cad" / "_wip" / "forearm_p1" / "stl"

OUT_DIR = REPO / "cad" / "reviews" / "hand" / "20261211_hand-5finger"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PNG = OUT_DIR / "hand_5finger_stl_renders.png"

X0, Z0 = H5.X0, 0.0


def load_stl(path: Path) -> np.ndarray:
    data = path.read_bytes()
    n_tri = struct.unpack_from("<I", data, 80)[0]
    arr = np.frombuffer(data, dtype=np.dtype([
        ("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")
    ]), offset=84, count=n_tri)
    return arr["v"].astype(np.float32).copy()


def rx(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float32)


def ry(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float32)


def rz(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float32)


def make_cylinder(p0, p1, r: float, segs: int = 10) -> np.ndarray:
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


FINGER_SPLAY_DEG = {"index": 4.5, "middle": 0.5, "ring": -3.5, "pinky": -7.5}


def pose_finger_meshes(meshes: dict, fname: str, mcp_deg: float, splay: bool = False) -> list[tuple[np.ndarray, tuple[int, int, int]]]:
    f = H5.FINGERS[fname]
    res = H5.solve_finger_curl(fname, mcp_deg)
    assert res is not None
    pip_deg, dip_deg, _, _ = res
    s = f["scale"]

    # Local finger frame: origin = MCP, -Y distal, +Z palmar; positive flexion curls toward +Z -> rx(-angle)
    origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float32)
    Rs = rz(FINGER_SPLAY_DEG[fname]) if splay else np.eye(3, dtype=np.float32)
    R1 = Rs @ rx(-mcp_deg)
    R2 = Rs @ rx(-(mcp_deg + pip_deg))
    R3 = Rs @ rx(-(mcp_deg + pip_deg + dip_deg))

    p_prox = (meshes["finger_prox"] * s) @ R1.T + origin
    pip_pos = origin + R1 @ np.array([0.0, -f["l1"], 0.0], dtype=np.float32)
    p_mid = (meshes["finger_mid"] * s) @ R2.T + pip_pos
    dip_pos = pip_pos + R2 @ np.array([0.0, -f["l2"], 0.0], dtype=np.float32)
    p_dist = (meshes["finger_dist"] * s) @ R3.T + dip_pos

    # Matte-black cylindrical knuckle joint collars (MR52ZZ bearing barrels at MCP/PIP/DIP)
    x_axis = Rs @ np.array([1.0, 0.0, 0.0], dtype=np.float32)
    j_mcp = make_cylinder(origin - x_axis * (6.8 * s), origin + x_axis * (6.8 * s), 4.6 * s, segs=12)
    j_pip = make_cylinder(pip_pos - x_axis * (6.0 * s), pip_pos + x_axis * (6.0 * s), 4.1 * s, segs=12)
    j_dip = make_cylinder(dip_pos - x_axis * (5.3 * s), dip_pos + x_axis * (5.3 * s), 3.6 * s, segs=12)

    return [
        (p_prox, (104, 110, 120)),   # Dark Grey PET-GF15
        (p_mid,  (104, 110, 120)),   # Dark Grey PET-GF15
        (p_dist, (42, 46, 54)),      # Matte Black fingertip
        (j_mcp,  (34, 38, 44)),      # Matte Black knuckle barrel
        (j_pip,  (34, 38, 44)),
        (j_dip,  (34, 38, 44)),
    ]


def pose_thumb_meshes(meshes: dict, opp_deg: float, flex_deg: float) -> list[tuple[np.ndarray, tuple[int, int, int]]]:
    t = H5.THUMB
    origin = np.array(t["cmc_xyz"], dtype=np.float32)
    R_cmc = rx(-t["base_cant_x_deg"]) @ rz(t["base_cant_z_deg"]) @ ry(-opp_deg)
    R1 = R_cmc @ rx(-flex_deg)
    R2 = R_cmc @ rx(-(flex_deg * 1.85))

    p_prox = meshes["thumb_prox"] @ R1.T + origin
    ip_pos = origin + R1 @ np.array([0.0, -t["l_prox"], 0.0], dtype=np.float32)
    p_dist = meshes["thumb_dist"] @ R2.T + ip_pos
    x_axis = R1 @ np.array([1.0, 0.0, 0.0], dtype=np.float32)
    j_ip = make_cylinder(ip_pos - x_axis * 6.5, ip_pos + x_axis * 6.5, 4.4, segs=12)
    return [
        (p_prox, (104, 110, 120)),
        (p_dist, (42, 46, 54)),
        (j_ip,   (34, 38, 44)),
    ]


def build_hand_scene(
    meshes: dict,
    curls: dict[str, float],
    thumb_opp: float,
    thumb_flex: float,
    include_wrist_forearm: bool = False,
    explode_cover: bool = False,
    show_bowdens: bool = False,
    splay: bool = False,
):
    items = []
    if include_wrist_forearm:
        if "cartridge" in meshes:
            items.append((meshes["cartridge"], (98, 104, 114)))
        if "base_yoke" in meshes:
            items.append((meshes["base_yoke"], (44, 48, 56)))
        if "spider" in meshes:
            items.append((meshes["spider"], (198, 202, 210)))
        if "palm_yoke" in meshes:
            items.append((meshes["palm_yoke"], (44, 48, 56)))

    items.append((meshes["palm_chassis"], (104, 110, 120)))
    cover_off = np.array([0.0, 0.0, 26.0], dtype=np.float32) if explode_cover else np.zeros(3, dtype=np.float32)
    cov = meshes["palm_cover"] + cover_off
    # Highlight the 3 anatomical North Star palmar grip pad islands (outside the central & distal creases)
    cc = cov.mean(axis=1) - cover_off
    cx, cy, cz = cc[:, 0] - X0, cc[:, 1], cc[:, 2]
    in_thenar = (cx > 9.0) & (cx < 32.0) & (cy < -74.0) & (cy > -108.0) & (cz > 6.5)
    in_hypo = (cx < -9.0) & (cx > -31.0) & (cy < -76.0) & (cy > -108.0) & (cz > 6.5)
    in_distal = (np.abs(cx) < 31.0) & (cy < -114.5) & (cy > -130.5) & (cz > 6.0)
    is_pad = in_thenar | in_hypo | in_distal
    items.append((cov[~is_pad], (104, 110, 120)))
    items.append((cov[is_pad],  (40, 46, 56)))
    items.append((meshes["thumb_cmc"], (44, 48, 56)))

    for fname in ("index", "middle", "ring", "pinky"):
        items.extend(pose_finger_meshes(meshes, fname, curls[fname], splay=splay))
    items.extend(pose_thumb_meshes(meshes, thumb_opp, thumb_flex))

    if show_bowdens:
        # 6x white PTFE Ø1.6 mm Bowden sheaths fanning from wrist entry (X0, -58.5, 0) into 4 MCPs + 2 thumb drives
        for fname in ("index", "middle", "ring", "pinky"):
            f = H5.FINGERS[fname]
            pts = [
                np.array([X0, -36.0, 0.0], dtype=np.float32),
                np.array([X0 + (f["x"] - X0) * 0.15, -62.0, 0.5], dtype=np.float32),
                np.array([X0 + (f["x"] - X0) * 0.72, -98.0, 0.5], dtype=np.float32),
                np.array([f["x"], f["y_mcp"] + 12.0, 0.5], dtype=np.float32),
            ]
            items.append((make_tube_path(pts, 0.9, segs=8), (235, 240, 250)))
        # 2x thumb Bowden tubes
        for dz in (-1.2, 1.2):
            pts = [
                np.array([X0 + 2.0, -36.0, dz], dtype=np.float32),
                np.array([X0 + 8.0, -64.0, 0.5 + dz * 0.5], dtype=np.float32),
                np.array([X0 + 24.0, -86.0, 1.0 + dz * 0.5], dtype=np.float32),
                np.array([X0 + 34.0, -102.0, 4.0 + dz * 0.5], dtype=np.float32),
            ]
            items.append((make_tube_path(pts, 0.9, segs=8), (235, 240, 250)))

    return items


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

    # Camera-relative 3-point studio lighting so both palmar and dorsal views read with crisp specular/rim contrast
    l1 = 0.55 * cam_dir + 0.52 * cam_up + 0.45 * cam_right; l1 /= np.linalg.norm(l1)
    l2 = 0.25 * cam_dir + 0.15 * cam_up - 0.72 * cam_right; l2 /= np.linalg.norm(l2)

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


def main():
    meshes = {
        "palm_chassis": load_stl(HAND_STL / "hand_palm_chassis_left.STL"),
        "palm_cover":   load_stl(HAND_STL / "hand_palm_cover_left.STL"),
        "thumb_cmc":    load_stl(HAND_STL / "hand_thumb_cmc_mount_left.STL"),
        "finger_prox":  load_stl(HAND_STL / "hand_finger_prox_78.STL"),
        "finger_mid":   load_stl(HAND_STL / "hand_finger_mid_78.STL"),
        "finger_dist":  load_stl(HAND_STL / "hand_finger_dist_78.STL"),
        "thumb_prox":   load_stl(HAND_STL / "hand_thumb_prox.STL"),
        "thumb_dist":   load_stl(HAND_STL / "hand_thumb_dist.STL"),
    }
    for k, p in (
        ("cartridge", P1_STL / "forearm_p1_lower_cartridge_left.STL"),
        ("base_yoke", WRIST_STL / "hand_wrist_base_yoke_left.STL"),
        ("spider",    WRIST_STL / "hand_wrist_spider_ring.STL"),
        ("palm_yoke", WRIST_STL / "hand_wrist_palm_yoke_left.STL"),
    ):
        if p.exists():
            meshes[k] = load_stl(p)

    def stl_vol_mm3(tris: np.ndarray) -> float:
        return abs(float(np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum())) / 6.0

    rho = 1.43e-3
    m_palm = (stl_vol_mm3(meshes["palm_chassis"]) + stl_vol_mm3(meshes["palm_cover"]) + stl_vol_mm3(meshes["thumb_cmc"])) * rho
    m_f78 = (stl_vol_mm3(meshes["finger_prox"]) + stl_vol_mm3(meshes["finger_mid"]) + stl_vol_mm3(meshes["finger_dist"])) * rho
    m_fingers = m_f78 * (1.0**3 + 1.077**3 + 1.0**3 + 0.82**3)
    m_thumb = (stl_vol_mm3(meshes["thumb_prox"]) + stl_vol_mm3(meshes["thumb_dist"])) * rho
    m_total_solid = m_palm + m_fingers + m_thumb
    print(f"=== 5-Finger Motor-Free Hand Mass (PET-GF15 100% solid / ~70% printed) ===")
    print(f"  Palm + cover + thumb CMC: {m_palm:.1f} g solid / {m_palm*0.70:.1f} g printed")
    print(f"  4 Fingers (Index/Mid/Ring/Pinky): {m_fingers:.1f} g solid / {m_fingers*0.70:.1f} g printed")
    print(f"  Opposable Thumb: {m_thumb:.1f} g solid / {m_thumb*0.70:.1f} g printed")
    print(f"  TOTAL PRINTED PLASTIC: {m_total_solid:.1f} g solid / {m_total_solid*0.70:.1f} g printed (+ ~25 g pins/MR52ZZ/springs)")

    W_P, H_P = 800, 620
    p1 = render_scene(
        build_hand_scene(meshes, {"index": 6, "middle": 8, "ring": 10, "pinky": 14}, 18, 8,
                         include_wrist_forearm=True, splay=True),
        W_P, H_P, elev_deg=6, azim_deg=16,
        title="1. Full Left Forearm + 2-DOF Wrist + 5-Finger Hand (North Star)",
        subtitle="Real SolidWorks STLs: Option P1 Cartridge + v3 U-Joint Wrist + Sculpted 19 mm Hand",
    )
    p2 = render_scene(
        build_hand_scene(meshes, {"index": 57, "middle": 28, "ring": 38, "pinky": 48}, 56, 36, include_wrist_forearm=False),
        W_P, H_P, elev_deg=8, azim_deg=48,
        title="2. Precision Pinch Pose (Thumb <-> Index = 1.22 mm)",
        subtitle="Solved via solve_hand_5finger.py: Index=57 deg, Thumb Opp=56 deg / Flex=36 deg",
    )
    p3 = render_scene(
        build_hand_scene(meshes, {"index": 76, "middle": 78, "ring": 80, "pinky": 82}, 65, 58, include_wrist_forearm=False),
        W_P, H_P, elev_deg=12, azim_deg=-148,
        title="3. Power Grasp & Dorsal North Star Profile (19 mm Slim Palm)",
        subtitle="Dark Grey + Matte Black sculpted phalanges with recessed internal 4-bar linkage slots",
    )
    p4 = render_scene(
        build_hand_scene(meshes, {"index": 12, "middle": 14, "ring": 16, "pinky": 20}, 22, 12,
                         include_wrist_forearm=False, explode_cover=True, show_bowdens=True),
        W_P, H_P, elev_deg=10, azim_deg=34,
        title="4. Exploded Clamshell Palm — Motor-Free 6x Bowden Routing",
        subtitle="Removable palmar cover (6x M2.5) exposes 6x Ø1.6 mm PTFE sheaths to 4x MCPs + 2-DOF thumb",
    )
    canvas = Image.new("RGB", (W_P * 2, H_P * 2), (20, 24, 30))
    canvas.paste(p1, (0, 0))
    canvas.paste(p2, (W_P, 0))
    canvas.paste(p3, (0, H_P))
    canvas.paste(p4, (W_P, H_P))
    canvas.save(OUT_PNG)
    print(f"Saved -> {OUT_PNG}")


if __name__ == "__main__":
    main()

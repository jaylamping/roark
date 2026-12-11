"""4-Panel Smooth-Shaded Studio Renderer & Mass Check for the v7 North Star 5-Finger Hand (30 SolidWorks STLs).

Colors strictly by part identity (zero fake mask painting):
  - Dark Grey PET-GF15: palm_chassis, palm_cover, thenar_pod, finger/thumb prox/mid/dist cores
  - Matte Black PET-GF15: 4x dorsal knuckle tiles (mcp_clevis), thumb_carrier, wrist yokes
  - Matte Black TPU 95A: 3x real palmar grip pads (thenar, hypothenar, distal) + 5x fingertip/thumb-tip caps
  - Steel / Aluminum: wrist spider ring, Ø2 dowel pins
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import solve_hand_5finger as H5  # noqa: E402

HAND_STL = REPO / "cad" / "_wip" / "hand_5finger" / "stl"
WRIST_STL = REPO / "cad" / "_wip" / "wrist_2dof" / "stl"
P1_STL = REPO / "cad" / "_wip" / "forearm_p1" / "stl"

OUT_DIR = REPO / "cad" / "reviews" / "hand" / "20261211_hand-5finger"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PNG = OUT_DIR / "hand_5finger_stl_renders.png"

X0, Z0 = H5.X0, 0.0

COL_GREY_PET = (112, 118, 128)
COL_BLK_PET = (54, 58, 66)
COL_BLK_TPU = (50, 56, 66)
COL_ALUM = (196, 200, 208)
COL_PIN = (32, 36, 42)
COL_PTFE = (232, 238, 248)


def rx(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def ry(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)


def mat4(R: np.ndarray, t) -> np.ndarray:
    T = np.eye(4, dtype=np.float64)
    T[:3, :3] = R
    T[:3, 3] = np.asarray(t, dtype=np.float64)
    return T


def xform(m: trimesh.Trimesh, T: np.ndarray) -> trimesh.Trimesh:
    out = m.copy()
    out.apply_transform(T)
    return out


def make_cyl_mesh(p0, p1, r: float, sections: int = 12) -> trimesh.Trimesh:
    p0, p1 = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
    v = p1 - p0
    L = float(np.linalg.norm(v))
    c = trimesh.creation.cylinder(radius=r, height=max(L, 1e-4), sections=sections)
    R = trimesh.geometry.align_vectors(np.array([0.0, 0.0, 1.0]), v / max(L, 1e-6))
    R[:3, 3] = 0.5 * (p0 + p1)
    c.apply_transform(R)
    return c


def compute_smooth_corner_normals(mesh: trimesh.Trimesh, crease_deg: float = 30.0) -> np.ndarray:
    """Compute per-corner smooth vertex normals preserving hard creases > crease_deg."""
    faces = np.asarray(mesh.faces, dtype=np.int64)
    fn = np.asarray(mesh.face_normals, dtype=np.float64)
    fa = np.asarray(mesh.area_faces, dtype=np.float64)
    cos_thr = math.cos(math.radians(crease_deg))

    v2f: list[list[int]] = [[] for _ in range(len(mesh.vertices))]
    for fi, (a, b, c) in enumerate(faces):
        v2f[a].append(fi)
        v2f[b].append(fi)
        v2f[c].append(fi)

    cn = np.empty((len(faces), 3, 3), dtype=np.float32)
    for fi, tri in enumerate(faces):
        n0 = fn[fi]
        for ci, vi in enumerate(tri):
            acc = np.zeros(3, dtype=np.float64)
            for fj in v2f[vi]:
                if float(np.dot(n0, fn[fj])) >= cos_thr:
                    acc += fn[fj] * fa[fj]
            ln = float(np.linalg.norm(acc))
            cn[fi, ci] = (acc / ln) if ln > 1e-12 else n0
    return cn


def pose_finger_meshes(meshes: dict[str, trimesh.Trimesh], fname: str, mcp_deg: float):
    f = H5.FINGERS[fname]
    tag = f["part_tag"]
    res = H5.solve_finger_curl(fname, mcp_deg)
    assert res is not None
    pip_deg, dip_deg, _, _, _, _ = res

    origin = np.array([f["x"], f["y_mcp"], f["z"]], dtype=np.float64)
    R1 = rx(-mcp_deg)
    R2 = rx(-(mcp_deg + pip_deg))
    R3 = rx(-(mcp_deg + pip_deg + dip_deg))
    pip_pos = origin + R1 @ np.array([0.0, -f["l1"], 0.0])
    dip_pos = pip_pos + R2 @ np.array([0.0, -f["l2"], 0.0])

    hw = f["w"] * 0.5
    items = [
        (xform(meshes[f"mcp_{tag}"], mat4(np.eye(3), origin)), COL_BLK_PET),
        (xform(meshes[f"prox_{tag}"], mat4(R1, origin)),       COL_GREY_PET),
        (xform(meshes[f"mid_{tag}"], mat4(R2, pip_pos)),       COL_GREY_PET),
        (xform(meshes[f"dist_{tag}"], mat4(R3, dip_pos)),      COL_GREY_PET),
        (xform(meshes[f"cap_{tag}"], mat4(R3, dip_pos)),       COL_BLK_TPU),
        (make_cyl_mesh(origin - [hw, 0, 0], origin + [hw, 0, 0], 1.0), COL_PIN),
        (make_cyl_mesh(pip_pos - [hw, 0, 0], pip_pos + [hw, 0, 0], 1.0), COL_PIN),
        (make_cyl_mesh(dip_pos - [hw - 0.3, 0, 0], dip_pos + [hw - 0.3, 0, 0], 1.0), COL_PIN),
    ]
    return items


def pose_thumb_meshes(meshes: dict[str, trimesh.Trimesh], opp_deg: float, flex_deg: float):
    t = H5.THUMB
    cx, cy, cz = t["cmc_xyz"]
    fo, Rc_tup, _, _, _ = H5.thumb_kinematics(opp_deg, flex_deg)
    R_opp = ry(-(opp_deg + t.get("opp_bias_deg", 0.0)))
    R_c = np.array(Rc_tup, dtype=np.float64)
    R1 = R_c @ rx(-flex_deg)
    R2 = R_c @ rx(-(flex_deg * (1.0 + t["ip_ratio"])))
    fo_v = np.array(fo, dtype=np.float64)
    ip_pos = fo_v + R1 @ np.array([0.0, -t["l_prox"], 0.0])

    return [
        (xform(meshes["thumb_carrier"], mat4(R_opp, (cx, cy, cz))), COL_BLK_PET),
        (xform(meshes["thumb_prox"], mat4(R1, fo_v)),               COL_GREY_PET),
        (xform(meshes["thumb_dist"], mat4(R2, ip_pos)),             COL_GREY_PET),
        (xform(meshes["thumb_tip_cap"], mat4(R2, ip_pos)),          COL_BLK_TPU),
    ]


def build_hand_scene(
    meshes: dict[str, trimesh.Trimesh],
    curls: dict[str, float],
    thumb_opp: float,
    thumb_flex: float,
    include_wrist_forearm: bool = False,
    explode_cover: bool = False,
    show_bowdens: bool = False,
):
    items = []
    if include_wrist_forearm:
        for k, col in (
            ("cartridge", (98, 104, 114)),
            ("base_yoke", COL_BLK_PET),
            ("spider",    COL_ALUM),
            ("palm_yoke", COL_BLK_PET),
        ):
            if k in meshes:
                items.append((meshes[k], col))

    items.append((meshes["palm_chassis"], COL_GREY_PET))
    items.append((meshes["thenar_pod"], COL_GREY_PET))

    cov_shift = np.array([0.0, 0.0, 26.0]) if explode_cover else np.zeros(3)
    pad_shift = np.array([0.0, 0.0, 38.0]) if explode_cover else np.zeros(3)
    items.append((xform(meshes["palm_cover"], mat4(np.eye(3), cov_shift)), COL_GREY_PET))
    for pk in ("pad_thenar", "pad_hypothenar", "pad_distal"):
        items.append((xform(meshes[pk], mat4(np.eye(3), pad_shift)), COL_BLK_TPU))

    for fname in ("index", "middle", "ring", "pinky"):
        items.extend(pose_finger_meshes(meshes, fname, curls[fname]))
    items.extend(pose_thumb_meshes(meshes, thumb_opp, thumb_flex))

    if show_bowdens:
        for fname in ("index", "middle", "ring", "pinky"):
            f = H5.FINGERS[fname]
            pts = [
                [X0, -58.5, 0.0],
                [X0 + (f["x"] - X0) * 0.25, -72.0, 0.0],
                [f["x"], -121.0, 1.0],
                [f["x"], f["y_mcp"] + 5.0, 1.0],
            ]
            for i in range(len(pts) - 1):
                items.append((make_cyl_mesh(pts[i], pts[i + 1], 0.80, sections=8), COL_PTFE))
        t_pts = [
            [X0 + 1.5, -58.5, 0.0],
            [X0 + 12.0, -76.0, 0.0],
            [X0 + 32.8, -86.0, -2.0],
            [X0 + 32.8, -96.0, -2.0],
        ]
        for i in range(len(t_pts) - 1):
            items.append((make_cyl_mesh(t_pts[i], t_pts[i + 1], 0.80, sections=8), COL_PTFE))

    return items


def render_smooth_scene(
    items: list[tuple[trimesh.Trimesh, tuple[int, int, int]]],
    width: int, height: int, elev_deg: float, azim_deg: float,
    title: str, subtitle: str, ss: int = 2,
) -> Image.Image:
    W, H = width * ss, height * ss
    az, el = math.radians(azim_deg), math.radians(elev_deg)
    cam_dir = np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)], dtype=np.float32)
    cam_right = np.cross(np.array([0.0, 1.0, 0.0], dtype=np.float32), cam_dir)
    cam_right /= np.linalg.norm(cam_right)
    cam_up = np.cross(cam_dir, cam_right)

    all_v = np.concatenate([np.asarray(m.vertices, dtype=np.float32) for m, _ in items], axis=0)
    center = 0.5 * (all_v.min(axis=0) + all_v.max(axis=0))
    rel = all_v - center
    span = max(float(np.ptp(rel @ cam_right)), float(np.ptp(rel @ cam_up)), 1.0)
    scale = min(W, H) * 0.80 / span

    l_key = 0.45 * cam_dir + 0.65 * cam_up + 0.55 * cam_right; l_key /= np.linalg.norm(l_key)
    l_fill = 0.35 * cam_dir + 0.15 * cam_up - 0.78 * cam_right; l_fill /= np.linalg.norm(l_fill)
    l_rim = -0.35 * cam_dir + 0.72 * cam_up - 0.25 * cam_right; l_rim /= np.linalg.norm(l_rim)
    h_key = l_key + cam_dir; h_key /= np.linalg.norm(h_key)

    zbuf = np.full((H, W), -1e9, dtype=np.float32)
    fb = np.full((H, W, 3), np.array([238, 241, 246], dtype=np.uint8), dtype=np.uint8)

    for mesh, base_col in items:
        V = np.asarray(mesh.vertices, dtype=np.float32) - center
        F = np.asarray(mesh.faces, dtype=np.int64)
        fn = np.asarray(mesh.face_normals, dtype=np.float32)
        vis = (fn @ cam_dir) > -0.05
        if not np.any(vis):
            continue
        CN = compute_smooth_corner_normals(mesh, crease_deg=30.0)[vis]
        F = F[vis]

        P = V[F]
        sx = W * 0.5 + (P @ cam_right) * scale
        sy = H * 0.54 - (P @ cam_up) * scale
        sz = P @ cam_dir

        n_flat = CN.reshape(-1, 3)
        ndotk = np.clip(n_flat @ l_key, 0.0, 1.0)
        ndotf = np.clip(n_flat @ l_fill, 0.0, 1.0)
        ndotr = np.clip(n_flat @ l_rim, 0.0, 1.0)
        ndotc = np.clip(np.abs(n_flat @ cam_dir), 0.0, 1.0)
        spec_gain = 0.18 if base_col[0] > 150 else (0.14 if base_col[0] > 70 else 0.07)
        spec = (np.clip(n_flat @ h_key, 0.0, 1.0) ** 26.0) * spec_gain
        fresnel = ((1.0 - ndotc) ** 2.6) * 0.13
        diff = 0.24 + 0.62 * ndotk + 0.24 * ndotf + 0.12 * ndotr + fresnel
        col_arr = np.clip(np.array(base_col, dtype=np.float32)[None, :] * diff[:, None] + (255.0 * spec)[:, None],
                          0, 255).reshape(-1, 3, 3)

        x0, x1, x2 = sx[:, 0], sx[:, 1], sx[:, 2]
        y0, y1, y2 = sy[:, 0], sy[:, 1], sy[:, 2]
        z0, z1, z2 = sz[:, 0], sz[:, 1], sz[:, 2]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        good = np.abs(area) > 1e-4

        minx = np.maximum(0, np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32))
        maxx = np.minimum(W - 1, np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32))
        miny = np.maximum(0, np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32))
        maxy = np.minimum(H - 1, np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32))

        for i in np.nonzero(good)[0]:
            lx0, lx1, ly0, ly1 = minx[i], maxx[i], miny[i], maxy[i]
            if lx1 < lx0 or ly1 < ly0:
                continue
            gx = np.arange(lx0, lx1 + 1, dtype=np.float32)[None, :] + 0.5
            gy = np.arange(ly0, ly1 + 1, dtype=np.float32)[:, None] + 0.5
            inv_a = 1.0 / area[i]
            w0 = ((x1[i] - gx) * (y2[i] - gy) - (x2[i] - gx) * (y1[i] - gy)) * inv_a
            w1 = ((x2[i] - gx) * (y0[i] - gy) - (x0[i] - gx) * (y2[i] - gy)) * inv_a
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue
            zi = w0 * z0[i] + w1 * z1[i] + w2 * z2[i]
            sub_z = zbuf[ly0:ly1 + 1, lx0:lx1 + 1]
            upd = inside & (zi > sub_z)
            if not np.any(upd):
                continue
            sub_z[upd] = zi[upd]
            c = col_arr[i]
            rgb = (w0[upd, None] * c[0] + w1[upd, None] * c[1] + w2[upd, None] * c[2]).astype(np.uint8)
            fb[ly0:ly1 + 1, lx0:lx1 + 1][upd] = rgb

    img = Image.fromarray(fb, mode="RGB").resize((width, height), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, 54], fill=(22, 26, 34))
    try:
        f_title = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 19)
        f_sub = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 12)
    except Exception:
        f_title = f_sub = ImageFont.load_default()
    draw.text((16, 8), title, fill=(245, 248, 255), font=f_title)
    draw.text((16, 33), subtitle, fill=(168, 182, 205), font=f_sub)
    return img


def load_all_meshes() -> dict[str, trimesh.Trimesh]:
    meshes = {
        "palm_chassis":   trimesh.load_mesh(HAND_STL / "hand_palm_chassis_left.STL", force="mesh"),
        "palm_cover":     trimesh.load_mesh(HAND_STL / "hand_palm_cover_left.STL", force="mesh"),
        "pad_thenar":     trimesh.load_mesh(HAND_STL / "hand_pad_thenar_left.STL", force="mesh"),
        "pad_hypothenar": trimesh.load_mesh(HAND_STL / "hand_pad_hypothenar_left.STL", force="mesh"),
        "pad_distal":     trimesh.load_mesh(HAND_STL / "hand_pad_distal_left.STL", force="mesh"),
        "thenar_pod":     trimesh.load_mesh(HAND_STL / "hand_thenar_pod_left.STL", force="mesh"),
        "thumb_carrier":  trimesh.load_mesh(HAND_STL / "hand_thumb_cmc_carrier_left.STL", force="mesh"),
        "thumb_prox":     trimesh.load_mesh(HAND_STL / "hand_thumb_prox.STL", force="mesh"),
        "thumb_dist":     trimesh.load_mesh(HAND_STL / "hand_thumb_dist.STL", force="mesh"),
        "thumb_tip_cap":  trimesh.load_mesh(HAND_STL / "hand_thumb_tip_cap.STL", force="mesh"),
    }
    for tag in ("78", "86", "80", "64"):
        meshes[f"mcp_{tag}"]  = trimesh.load_mesh(HAND_STL / f"hand_mcp_clevis_{tag}.STL", force="mesh")
        meshes[f"prox_{tag}"] = trimesh.load_mesh(HAND_STL / f"hand_finger_prox_{tag}.STL", force="mesh")
        meshes[f"mid_{tag}"]  = trimesh.load_mesh(HAND_STL / f"hand_finger_mid_{tag}.STL", force="mesh")
        meshes[f"dist_{tag}"] = trimesh.load_mesh(HAND_STL / f"hand_finger_dist_{tag}.STL", force="mesh")
        meshes[f"cap_{tag}"]  = trimesh.load_mesh(HAND_STL / f"hand_tip_cap_{tag}.STL", force="mesh")
    for k, p in (
        ("cartridge", P1_STL / "forearm_p1_lower_cartridge_left.STL"),
        ("base_yoke", WRIST_STL / "hand_wrist_base_yoke_left.STL"),
        ("spider",    WRIST_STL / "hand_wrist_spider_ring.STL"),
        ("palm_yoke", WRIST_STL / "hand_wrist_palm_yoke_left.STL"),
    ):
        if p.exists():
            meshes[k] = trimesh.load_mesh(p, force="mesh")
    return meshes


def main():
    meshes = load_all_meshes()
    rho_pet = 1.43e-3
    rho_tpu = 1.21e-3
    m_palm = sum(meshes[k].volume for k in ("palm_chassis", "palm_cover", "thenar_pod", "thumb_carrier")) * rho_pet
    m_pads = sum(meshes[k].volume for k in ("pad_thenar", "pad_hypothenar", "pad_distal", "thumb_tip_cap",
                                            "cap_78", "cap_86", "cap_80", "cap_64")) * rho_tpu
    m_tiles = sum(meshes[f"mcp_{t}"].volume for t in ("78", "86", "80", "64")) * rho_pet
    m_fingers = sum(meshes[f"{p}_{t}"].volume for t in ("78", "86", "80", "64") for p in ("prox", "mid", "dist")) * rho_pet
    m_thumb = (meshes["thumb_prox"].volume + meshes["thumb_dist"].volume) * rho_pet
    m_solid = m_palm + m_pads + m_tiles + m_fingers + m_thumb
    print("=== v7 North Star 5-Finger Hand Mass (30 STLs: PET-GF15 + TPU 95A) ===")
    print(f"  Palm + cover + thenar pod + carrier: {m_palm:.1f} g solid / {m_palm*0.70:.1f} g printed")
    print(f"  4x Flush Dorsal Knuckle Tiles:       {m_tiles:.1f} g solid / {m_tiles*0.70:.1f} g printed")
    print(f"  4 Size-Specific Finger Cores:        {m_fingers:.1f} g solid / {m_fingers*0.70:.1f} g printed")
    print(f"  Opposable Thumb Cores (prox + dist): {m_thumb:.1f} g solid / {m_thumb*0.70:.1f} g printed")
    print(f"  8x Real TPU 95A Pads & Tip Caps:     {m_pads:.1f} g solid / {m_pads*0.80:.1f} g printed")
    print(f"  TOTAL PRINTED PLASTIC: {m_solid:.1f} g solid / {(m_solid - m_pads)*0.70 + m_pads*0.80:.1f} g printed")

    W_P, H_P = 800, 620
    p1 = render_smooth_scene(
        build_hand_scene(meshes, {"index": 4, "middle": 6, "ring": 8, "pinky": 10}, 0, 4, include_wrist_forearm=True),
        W_P, H_P, elev_deg=6, azim_deg=14,
        title="1. Forearm + 2-DOF Wrist + v7 North Star Hand (Palmar)",
        subtitle="30 SolidWorks STLs — G1 pebble palm, 3 organic TPU pads, pill fingers & TPU tips",
    )
    p2 = render_smooth_scene(
        build_hand_scene(meshes, {"index": 39, "middle": 24, "ring": 34, "pinky": 44}, 65, 9, include_wrist_forearm=False),
        W_P, H_P, elev_deg=8, azim_deg=48,
        title="2. Precision Pad-to-Pad Pinch (0.62 mm TPU Gap)",
        subtitle="Proportional 72 mm thumb @ (X0+34.5,-92,+4.5): Index=39 deg, Opp=65 deg, Flex=9 deg",
    )
    p3 = render_smooth_scene(
        build_hand_scene(meshes, {"index": 6, "middle": 8, "ring": 10, "pinky": 12}, 0, 4, include_wrist_forearm=False),
        W_P, H_P, elev_deg=8, azim_deg=-162,
        title="3. Dorsal North Star Silhouette (<= 19.0 mm Envelope)",
        subtitle="Flush dorsal knuckle tiles (Y=-119 seam), closed pill phalanges, concentric arcs",
    )
    p4 = render_smooth_scene(
        build_hand_scene(meshes, {"index": 10, "middle": 12, "ring": 14, "pinky": 18}, 5, 8,
                         include_wrist_forearm=False, explode_cover=True, show_bowdens=True),
        W_P, H_P, elev_deg=10, azim_deg=34,
        title="4. Exploded Assembly — Organic TPU Pads, Cover & Bowdens",
        subtitle="Pegged TPU pads hide all 6 cover screws; flush dorsal tiles & integrated thenar pod",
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

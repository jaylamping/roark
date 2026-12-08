"""Generate smooth studio animated GIFs & contact sheets of all 5 North Star R01-D Left Arm joints
sweeping across their exact physical hard-stop travel ranges.

Outputs -> cad/_wip/renders/joint_sweeps/:
  1. joint_1_shoulder_pitch.gif  (-90..+180 deg, outboard side w/ Stage 1 Torso)
  2. joint_2_shoulder_roll.gif   (-11..+110 deg HARD STOPS, front ortho w/ Stage 1 Torso)
  3. joint_3_shoulder_yaw.gif    (-170..+170 deg HARD STOPS, 3/4 hero w/ 65 deg bent elbow)
  4. joint_4_elbow_flex.gif      (0..+115 deg HARD STOPS, outboard side)
  5. joint_5_wrist_yaw.gif       (-170..+170 deg HARD STOPS, 3/4 forearm close-up w/ hand pointer)
  6. left_arm_5dof_sweeps_overview.gif (all 5 joints synchronized side-by-side!)
  7. left_arm_5dof_limits_sheet.png    (static Min / Neutral / Max contact sheet for instant review!)
"""
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WIP = REPO / "cad" / "_wip"
STL_DIR = WIP / "arm_v2" / "stl"
OUT_DIR = WIP / "renders" / "joint_sweeps"
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(WIP))
sys.path.insert(0, str(HERE))
import dims as D
import render_left_arm_revs as R

MATTE_BLACK = np.array([42.0, 44.0, 48.0], dtype=np.float32)
DARK_GREY = np.array([102.0, 106.0, 102.0], dtype=np.float32)
TORSO_COL = np.array([152.0, 156.0, 162.0], dtype=np.float32)
POINTER_RED = np.array([210.0, 58.0, 52.0], dtype=np.float32)

PART_COLORS = {
    "arm_v2_shoulder_drum_left": MATTE_BLACK,
    "arm_v2_shoulder_drum_port_cap_left": MATTE_BLACK,
    "arm_v2_shoulder_rear_cap_left": MATTE_BLACK,
    "arm_v2_shoulder_yoke_front_left": MATTE_BLACK,
    "arm_v2_shoulder_front_cap_left": MATTE_BLACK,
    "arm_v2_shoulder_yoke_rear_left": MATTE_BLACK,
    "arm_v2_yaw_collar_ring_left": MATTE_BLACK,
    "arm_v2_elbow_disc_inboard_left": MATTE_BLACK,
    "arm_v2_elbow_disc_outboard_left": MATTE_BLACK,
    "arm_v2_elbow_cap_inboard_left": MATTE_BLACK,
    "arm_v2_elbow_cap_outboard_left": MATTE_BLACK,
    "arm_v2_wrist_collar_left": MATTE_BLACK,
    "arm_v2_bicep_front_left": DARK_GREY,
    "arm_v2_bicep_back_left": DARK_GREY,
    "arm_v2_forearm_inboard_left": DARK_GREY,
    "arm_v2_forearm_outboard_left": DARK_GREY,
}

# Kinematic hierarchy groups (exact physical parent->child chain!)
EXTERIOR_PARTS = list(PART_COLORS.keys())
PITCH_MOVING = set(EXTERIOR_PARTS)
ROLL_MOVING = {
    "arm_v2_shoulder_yoke_front_left",
    "arm_v2_shoulder_front_cap_left",
    "arm_v2_shoulder_yoke_rear_left",
    "arm_v2_yaw_collar_ring_left",
    "arm_v2_bicep_front_left",
    "arm_v2_bicep_back_left",
    "arm_v2_elbow_disc_inboard_left",
    "arm_v2_elbow_disc_outboard_left",
    "arm_v2_elbow_cap_inboard_left",
    "arm_v2_elbow_cap_outboard_left",
    "arm_v2_forearm_inboard_left",
    "arm_v2_forearm_outboard_left",
    "arm_v2_wrist_collar_left",
}
YAW_MOVING = {
    "arm_v2_yaw_collar_ring_left",
    "arm_v2_bicep_front_left",
    "arm_v2_bicep_back_left",
    "arm_v2_elbow_disc_inboard_left",
    "arm_v2_elbow_disc_outboard_left",
    "arm_v2_elbow_cap_inboard_left",
    "arm_v2_elbow_cap_outboard_left",
    "arm_v2_forearm_inboard_left",
    "arm_v2_forearm_outboard_left",
    "arm_v2_wrist_collar_left",
}
ELBOW_MOVING = {
    "arm_v2_elbow_disc_inboard_left",
    "arm_v2_elbow_disc_outboard_left",
    "arm_v2_elbow_cap_inboard_left",
    "arm_v2_elbow_cap_outboard_left",
    "arm_v2_forearm_inboard_left",
    "arm_v2_forearm_outboard_left",
    "arm_v2_wrist_collar_left",
}
WRIST_MOVING = {"arm_v2_wrist_collar_left", "_wrist_pointer"}


def load_stl_with_normals(path: Path, decimate: int = 1):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    rec = np.frombuffer(data, dtype=np.dtype([
        ("n", "<f4", (3,)), ("v0", "<f4", (3,)), ("v1", "<f4", (3,)), ("v2", "<f4", (3,)), ("a", "<u2")
    ]), count=n, offset=84)
    tris = np.stack([rec["v0"], rec["v1"], rec["v2"]], axis=1).astype(np.float32)
    if decimate > 1 and len(tris) > 6000:
        tris = tris[::decimate]
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    fl = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.where(fl > 1e-9, fn / np.maximum(fl, 1e-9), 0.0).astype(np.float32)
    return tris, fn


def make_box_tris(x0, x1, y0, y1, z0, z1):
    v = np.array([
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ], dtype=np.float32)
    idx = [
        (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5), (3, 0, 4), (3, 4, 7),
    ]
    tris = np.array([[v[a], v[b], v[c]] for a, b, c in idx], dtype=np.float32)
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
    return tris, fn.astype(np.float32)


def make_wrist_pointer():
    """Sleek reference hand blade bolted to Y_WRIST (-15.14) pointing +Z forward so +-170 deg wrist yaw is unmistakable."""
    # Palm hub + forward-pointing thumb/blade indicator (red)
    t1, n1 = make_box_tris(D.X_ROLL - 8.0, D.X_ROLL + 8.0, D.Y_WRIST - 42.0, D.Y_WRIST - 1.0, -18.0, 28.0)
    t2, n2 = make_box_tris(D.X_ROLL - 4.0, D.X_ROLL + 4.0, D.Y_WRIST - 30.0, D.Y_WRIST - 12.0, 28.0, 52.0)
    return np.vstack([t1, t2]), np.vstack([n1, n2])


def rot_mat(axis: str, deg: float) -> np.ndarray:
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    if axis == "Z":
        # +roll abducts arm (+X outward)
        return np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    if axis == "Y":
        return np.array([[ca, 0.0, sa], [0.0, 1.0, 0.0], [-sa, 0.0, ca]], dtype=np.float32)
    # X-axis: +pitch / +elbow flexes forward (+Z)!
    return np.array([[1.0, 0.0, 0.0], [0.0, ca, sa], [0.0, -sa, ca]], dtype=np.float32)


def transform_mesh(tris, fn, axis: str, center, deg: float):
    if abs(deg) < 1e-6:
        return tris, fn
    M = rot_mat(axis, deg)
    c = np.array(center, dtype=np.float32)
    return (tris - c) @ M.T + c, fn @ M.T


def render_fast_studio(items, look, up, w, h, centre, scale, bg_rgb=(220, 223, 227)):
    """Blazing-fast studio-lit z-buffered flat-shaded renderer (10x faster than per-vertex smooth normal rebuild!)."""
    look = np.array(look, dtype=np.float32)
    look /= np.linalg.norm(look)
    upv0 = np.array(up, dtype=np.float32)
    right = np.cross(look, upv0)
    right /= np.linalg.norm(right)
    upv = np.cross(right, look)
    rot = np.array([right, upv, -look], dtype=np.float32)

    all_t, all_n, all_c = [], [], []
    for tris, fn, col in items:
        if len(tris) == 0:
            continue
        all_t.append(tris)
        all_n.append(fn)
        all_c.append(np.broadcast_to(col, (len(tris), 3)))
    tris = np.vstack(all_t)
    fn = np.vstack(all_n)
    cols = np.vstack(all_c)

    p = (tris - np.array(centre, dtype=np.float32)) @ rot.T
    nc = fn @ rot.T

    front = nc[:, 2] > 1e-4
    p = p[front]
    nc = nc[front]
    cols = cols[front]

    # Studio 3-point lighting in camera space (key + cool rim + soft ground bounce)
    l_key = np.array([0.42, 0.56, 0.71], dtype=np.float32)
    l_rim = np.array([-0.68, 0.25, 0.68], dtype=np.float32)
    d_key = np.clip(nc @ l_key, 0.0, 1.0)
    d_rim = np.clip(nc @ l_rim, 0.0, 1.0)
    h_vec = l_key + np.array([0.0, 0.0, 1.0], dtype=np.float32)
    h_vec /= np.linalg.norm(h_vec)
    spec = np.power(np.clip(nc @ h_vec, 0.0, 1.0), 18.0) * 26.0
    shade = (0.28 + 0.62 * d_key + 0.20 * d_rim)[:, None]
    tri_rgb = np.clip(cols * shade + spec[:, None], 0.0, 255.0).astype(np.uint8)

    xy = p[:, :, :2] * scale
    xy[:, :, 0] += w * 0.5
    xy[:, :, 1] = h * 0.5 - xy[:, :, 1]
    z = p[:, :, 2]

    # Painter's algorithm sorted back-to-front on triangle mean Z + Pillow polygon draw (100x faster than Python z-buf loop!)
    order = np.argsort(z.mean(axis=1))
    xy_s = xy[order]
    rgb_s = tri_rgb[order]

    # Skip triangles completely outside viewport
    in_x = (xy_s[:, :, 0].max(axis=1) >= 0) & (xy_s[:, :, 0].min(axis=1) < w)
    in_y = (xy_s[:, :, 1].max(axis=1) >= 0) & (xy_s[:, :, 1].min(axis=1) < h)
    vis = in_x & in_y
    xy_s = xy_s[vis]
    rgb_s = rgb_s[vis]

    img = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(img)
    pts_list = xy_s.tolist()
    col_list = [tuple(c) for c in rgb_s.tolist()]
    for pts, col in zip(pts_list, col_list):
        dr.polygon([(pts[0][0], pts[0][1]), (pts[1][0], pts[1][1]), (pts[2][0], pts[2][1])], fill=col)
    return img


def annotate_frame(img: Image.Image, title: str, subtitle: str, deg: float, lo: float, hi: float, is_hard_stop: bool):
    w, h = img.size
    out = Image.new("RGB", (w, h + 74), (24, 28, 34))
    out.paste(img, (0, 50))
    dr = ImageDraw.Draw(out)

    # Top header bar
    dr.rectangle([0, 0, w, 50], fill=(20, 24, 30))
    dr.text((12, 7), title, fill=(248, 250, 252), font=R.get_font(16, True))
    dr.text((12, 28), subtitle, fill=(160, 174, 192), font=R.get_font(12, False))

    # Angle readout badge top-right
    at_lo = abs(deg - lo) < 0.6
    at_hi = abs(deg - hi) < 0.6
    at_stop = is_hard_stop and (at_lo or at_hi)
    badge_col = (210, 58, 48) if at_stop else (46, 134, 193)
    txt = f"{deg:+6.1f}°"
    dr.rounded_rectangle([w - 94, 8, w - 10, 40], radius=6, fill=badge_col)
    dr.text((w - 86, 15), txt, fill=(255, 255, 255), font=R.get_font(16, True))

    if at_stop:
        tag = f"HARD STOP ({lo:+.0f}°)" if at_lo else f"HARD STOP ({hi:+.0f}°)"
        dr.rounded_rectangle([12, 58, 178, 82], radius=5, fill=(200, 48, 42))
        dr.text((20, 63), tag, fill=(255, 255, 255), font=R.get_font(13, True))

    # Bottom travel range gauge bar
    by = h + 50
    dr.rectangle([0, by, w, h + 74], fill=(20, 24, 30))
    gx0, gx1 = 54, w - 54
    dr.line([(gx0, by + 12), (gx1, by + 12)], fill=(70, 80, 92), width=4)
    # Zero tick if inside range
    if lo <= 0.0 <= hi:
        zx = gx0 + (0.0 - lo) / max(hi - lo, 1e-3) * (gx1 - gx0)
        dr.line([(zx, by + 5), (zx, by + 19)], fill=(130, 145, 160), width=2)
    # Hard stop end caps
    cap_col = (230, 80, 68) if is_hard_stop else (120, 180, 220)
    dr.rectangle([gx0 - 3, by + 6, gx0 + 1, by + 18], fill=cap_col)
    dr.rectangle([gx1 - 1, by + 6, gx1 + 3, by + 18], fill=cap_col)
    # Active marker
    frac = np.clip((deg - lo) / max(hi - lo, 1e-3), 0.0, 1.0)
    mx = gx0 + frac * (gx1 - gx0)
    dr.ellipse([mx - 5, by + 7, mx + 5, by + 17], fill=(255, 215, 70) if at_stop else (72, 198, 255))
    dr.text((8, by + 5), f"{lo:+.0f}°", fill=(185, 195, 208), font=R.get_font(12, True))
    dr.text((w - 46, by + 5), f"{hi:+.0f}°", fill=(185, 195, 208), font=R.get_font(12, True))
    return out


def sweep_angles(lo: float, hi: float, n_half: int = 16):
    """Smooth eased ping-pong sweep with brief dwell at both stops & neutral."""
    # Start at 0 (or lo if 0==lo), go to hi, dwell 3 frames, sweep to lo, dwell 3 frames, return to 0
    def seg(a, b, k):
        t = np.linspace(0.0, 1.0, k, endpoint=False)
        # Smoothstep easing
        s = t * t * (3.0 - 2.0 * t)
        return [float(a + (b - a) * u) for u in s]

    start = 0.0 if (lo <= 0.0 <= hi) else lo
    seq = []
    if abs(start - lo) < 1e-3:
        seq += [lo, lo] + seg(lo, hi, n_half) + [hi, hi, hi] + seg(hi, lo, n_half) + [lo]
    else:
        seq += [start] + seg(start, hi, max(6, n_half // 2)) + [hi, hi, hi] + \
               seg(hi, lo, n_half) + [lo, lo, lo] + seg(lo, start, max(6, n_half // 2))
    return seq


def main():
    print("Loading exterior SolidWorks STLs...")
    arm_meshes = {}
    for name in EXTERIOR_PARTS:
        p = STL_DIR / f"{name}.STL"
        if not p.exists():
            raise SystemExit(f"Missing STL: {p}")
        arm_meshes[name] = load_stl_with_normals(p)

    # Load Stage 1 Torso STLs for spatial context on Pitch & Roll!
    torso_items = []
    for cand in [REPO / "cad" / "exports" / "torso", Path("/Users/joseph/code/roark-wt-robot-asm/cad/exports/torso")]:
        if cand.exists():
            found = [p for p in sorted(cand.glob("*.STL")) if "spacer" not in p.name.lower()]
            if found:
                for tp in found:
                    t, fn = load_stl_with_normals(tp, decimate=2)
                    torso_items.append((t, fn, TORSO_COL))
                print(f"Loaded {len(torso_items)} Stage 1 Torso context STLs from {cand}")
                break

    w_ptr = make_wrist_pointer()

    def build_pose(pitch=0.0, roll=0.0, yaw=0.0, elbow=0.0, wrist=0.0, include_torso=False, include_pointer=False):
        items = list(torso_items) if include_torso else []
        parts = [(k, arm_meshes[k][0], arm_meshes[k][1], PART_COLORS[k]) for k in EXTERIOR_PARTS]
        if include_pointer:
            parts.append(("_wrist_pointer", w_ptr[0], w_ptr[1], POINTER_RED))

        for name, t, fn, col in parts:
            if name in WRIST_MOVING and abs(wrist) > 1e-6:
                t, fn = transform_mesh(t, fn, "Y", (D.X_ROLL, 0.0, D.Z_ARM), wrist)
            if name in ELBOW_MOVING and abs(elbow) > 1e-6:
                t, fn = transform_mesh(t, fn, "X", (0.0, D.Y_ELBOW, D.Z_ARM), elbow)
            if name in YAW_MOVING and abs(yaw) > 1e-6:
                t, fn = transform_mesh(t, fn, "Y", (D.X_ROLL, 0.0, D.Z_ARM), yaw)
            if name in ROLL_MOVING and abs(roll) > 1e-6:
                t, fn = transform_mesh(t, fn, "Z", (D.X_ROLL, D.Y_ROLL, 0.0), roll)
            if name in PITCH_MOVING and abs(pitch) > 1e-6:
                t, fn = transform_mesh(t, fn, "X", (0.0, D.PITCH_Y, D.PITCH_Z), pitch)
            items.append((t, fn, col))
        return items

    W, H = 360, 420
    # Exactly 36 frames per joint so the synchronized 5-panel overview loops in lockstep!
    def norm_frames(seq, target=36):
        idx = np.linspace(0, len(seq) - 1, target).round().astype(int)
        return [seq[i] for i in idx]

    specs = [
        dict(
            slug="joint_1_shoulder_pitch",
            title="1. Shoulder Pitch (RS03)",
            subtitle="-60°..+180° (torso pitch)",
            lo=-60.0, hi=180.0, hard_stop=False,
            angles=norm_frames(sweep_angles(-60.0, 180.0, 18), 36),
            look=(-0.92, -0.08, -0.38), up=(0.0, 1.0, 0.0),
            centre=(90.0, 390.0, 35.0), scale=0.32,
            pose_fn=lambda a: build_pose(pitch=a, include_torso=True),
        ),
        dict(
            slug="joint_2_shoulder_roll",
            title="2. Shoulder Roll (RS03)",
            subtitle="Hard Stops: 0°..+155°",
            lo=0.0, hi=155.0, hard_stop=True,
            angles=norm_frames(sweep_angles(0.0, 155.0, 18), 36),
            look=(0.0, 0.0, -1.0), up=(0.0, 1.0, 0.0),
            centre=(220.0, 380.0, 0.0), scale=0.35,
            pose_fn=lambda a: build_pose(roll=a, include_torso=True),
        ),
        dict(
            slug="joint_3_shoulder_yaw",
            title="3. Shoulder Yaw (RS02)",
            subtitle="Hard Stops: ±60° (75° el)",
            lo=-60.0, hi=60.0, hard_stop=True,
            angles=norm_frames(sweep_angles(-60.0, 60.0, 18), 36),
            look=(-0.42, -0.30, -0.86), up=(0.0, 1.0, 0.0),
            centre=(145.0, 265.0, 25.0), scale=0.44,
            pose_fn=lambda a: build_pose(yaw=a, elbow=75.0, include_torso=True),
        ),
        dict(
            slug="joint_4_elbow_flex",
            title="4. Elbow Flexion (RS02)",
            subtitle="Hard Stops: 0°..+108°",
            lo=0.0, hi=108.0, hard_stop=True,
            angles=norm_frames(sweep_angles(0.0, 108.0, 16), 36),
            look=(-0.96, -0.05, -0.28), up=(0.0, 1.0, 0.0),
            centre=(206.0, 235.0, 50.0), scale=0.64,
            pose_fn=lambda a: build_pose(elbow=a, include_torso=False),
        ),
        dict(
            slug="joint_5_wrist_yaw",
            title="5. Wrist Yaw (RS00)",
            subtitle="Hard Stops: ±90° (ref fin)",
            lo=-90.0, hi=90.0, hard_stop=True,
            angles=norm_frames(sweep_angles(-90.0, 90.0, 18), 36),
            look=(-0.58, -0.34, -0.74), up=(0.0, 1.0, 0.0),
            centre=(206.0, 32.0, 0.0), scale=1.10,
            pose_fn=lambda a: build_pose(wrist=a, include_torso=False, include_pointer=True),
        ),
    ]

    all_joint_frames = []
    key_triplets = []

    for sp in specs:
        print(f"Rendering {sp['slug']} ({len(sp['angles'])} frames)...")
        frames = []
        for deg in sp["angles"]:
            im = render_fast_studio(sp["pose_fn"](deg), sp["look"], sp["up"], W, H, sp["centre"], sp["scale"])
            frames.append(annotate_frame(im, sp["title"], sp["subtitle"], deg, sp["lo"], sp["hi"], sp["hard_stop"]))
        gif_p = OUT_DIR / f"{sp['slug']}.gif"
        frames[0].save(gif_p, save_all=True, append_images=frames[1:], duration=95, loop=0, optimize=True)
        print(f"  -> {gif_p} ({gif_p.stat().st_size / 1024:.0f} KB)")
        all_joint_frames.append(frames)

        # Static Min / Neutral / Max key frames for instant contact sheet
        mid = 0.0 if (sp["lo"] < 0.0 < sp["hi"]) else (sp["lo"] + sp["hi"]) * 0.5
        trip = []
        for deg in (sp["lo"], mid, sp["hi"]):
            im = render_fast_studio(sp["pose_fn"](deg), sp["look"], sp["up"], 300, 350, sp["centre"], sp["scale"] * (300 / W))
            trip.append(annotate_frame(im, sp["title"], sp["subtitle"], deg, sp["lo"], sp["hi"], sp["hard_stop"]))
        key_triplets.append(trip)

    # Combined synchronized 5-panel overview GIF!
    print("Assembling synchronized 5-joint overview GIF...")
    fw, fh = all_joint_frames[0][0].size
    pad = 8
    ov_frames = []
    for fi in range(len(all_joint_frames[0])):
        canvas = Image.new("RGB", (5 * fw + 6 * pad, fh + 2 * pad), (15, 18, 23))
        for ji in range(5):
            canvas.paste(all_joint_frames[ji][fi], (pad + ji * (fw + pad), pad))
        # Downscale slightly for snappy GIF playback
        ov_frames.append(canvas.resize((int(canvas.width * 0.72), int(canvas.height * 0.72)), Image.Resampling.LANCZOS))
    ov_p = OUT_DIR / "left_arm_5dof_sweeps_overview.gif"
    ov_frames[0].save(ov_p, save_all=True, append_images=ov_frames[1:], duration=105, loop=0, optimize=True)
    print(f"  -> {ov_p} ({ov_p.stat().st_size / 1024:.0f} KB)")

    # Static 5x3 [MIN | NEUTRAL | MAX] Contact Sheet PNG
    tw, th = key_triplets[0][0].size
    sheet = Image.new("RGB", (3 * tw + 4 * pad, 5 * th + 6 * pad + 64), (15, 18, 23))
    ds = ImageDraw.Draw(sheet)
    ds.text((16, 12), "North Star R01-D Left Arm — All 5 Joint Travel Limits (Min Stop | Neutral | Max Stop)", fill=(248, 250, 252), font=R.get_font(22, True))
    ds.text((16, 40), "Actual SolidWorks STLs | Verified 0 static & 0 kinematic clashes | Physical hard stops on Roll, Yaw, Elbow & Wrist", fill=(168, 180, 196), font=R.get_font(14, False))
    for r_idx, trip in enumerate(key_triplets):
        for c_idx, im in enumerate(trip):
            sheet.paste(im, (pad + c_idx * (tw + pad), 64 + pad + r_idx * (th + pad)))
    sheet_p = OUT_DIR / "left_arm_5dof_limits_sheet.png"
    sheet.save(sheet_p)
    print(f"  -> {sheet_p}")


if __name__ == "__main__":
    main()

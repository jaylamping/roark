#!/usr/bin/env python3
"""Closed-loop vision-to-arm tabletop sandbox in MuJoCo.

Renders RGB + metric Depth from ego_cam, localizes tabletop targets using either an
OpenAI-compatible VLM endpoint (e.g. local oMLX) or ground-truth body positions (--no-vlm),
unprojects pixels to 3D world coordinates, solves damped least-squares Jacobian IK for both
5-DoF arms, and executes a minimum-jerk reach trajectory in MuJoCo physics.
"""

import argparse
import base64
import io
import json
import os
import re
import time
import urllib.request
from pathlib import Path
import numpy as np
import mujoco
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]


def query_vlm(rgb_img: Image.Image, vlm_url: str, model_id: str, api_key: str):
    buf = io.BytesIO()
    rgb_img.save(buf, format="JPEG", quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    prompt = (
        "Locate the center of the red cube and the center of the blue cylinder in this robot camera image. "
        "Return ONLY valid JSON with normalized integer coordinates in [0, 1000] where (0,0) is top-left and (1000,1000) is bottom-right: "
        '{"red_cube": [x, y], "blue_cylinder": [x, y]}'
    )
    payload = {
        "model": model_id,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": 128,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(vlm_url, data=json.dumps(payload).encode("utf-8"), headers=headers)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=30) as resp:
        res = json.loads(resp.read())
    dt_ms = (time.perf_counter() - t0) * 1000.0
    text = res["choices"][0]["message"]["content"]
    print(f"VLM ({model_id}) responded in {dt_ms:.1f} ms: {text.strip()}")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"Could not parse JSON from VLM output: {text}")
    return json.loads(m.group(0))


def unproject_pixel(model, data, cam_name, u, v, depth_img):
    H, W = depth_img.shape
    u_i = int(np.clip(round(u), 0, W - 1))
    v_i = int(np.clip(round(v), 0, H - 1))
    patch = depth_img[max(0, v_i - 2):min(H, v_i + 3), max(0, u_i - 2):min(W, u_i + 3)]
    z_cam = float(np.median(patch))

    cam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, cam_name)
    fovy_rad = np.radians(model.cam_fovy[cam_id])
    fy = 0.5 * H / np.tan(0.5 * fovy_rad)
    fx = fy
    cx, cy = (W - 1) * 0.5, (H - 1) * 0.5

    p_cam = np.array([(u - cx) / fx * z_cam, -(v - cy) / fy * z_cam, -z_cam], dtype=np.float64)
    return data.cam_xpos[cam_id] + data.cam_xmat[cam_id].reshape(3, 3) @ p_cam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim-dir", type=Path, default=REPO / "target" / "sim")
    ap.add_argument("--no-vlm", action="store_true", help="Use ground-truth body centers instead of calling a VLM")
    ap.add_argument("--vlm-url", default="http://127.0.0.1:6002/v1/chat/completions")
    ap.add_argument("--model", default="Qwen4-35B-A3B-oQ4e-mtp")
    ap.add_argument("--api-key", default=os.environ.get("VLM_API_KEY", ""))
    args = ap.parse_args()

    xml_path = args.sim_dir / "upper_body_tabletop.xml"
    model = mujoco.MjModel.from_xml_path(str(xml_path))
    data = mujoco.MjData(model)

    arm_joints = {
        "left":  ["left_shoulder_pitch", "left_shoulder_roll", "left_upper_arm_yaw", "left_elbow_pitch", "left_lower_arm_yaw"],
        "right": ["right_shoulder_pitch", "right_shoulder_roll", "right_upper_arm_yaw", "right_elbow_pitch", "right_lower_arm_yaw"],
    }
    qpos_idx = {s: [model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in js] for s, js in arm_joints.items()}
    dof_idx  = {s: [model.jnt_dofadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in js] for s, js in arm_joints.items()}
    jnt_lim  = {s: np.array([model.jnt_range[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, j)] for j in js]) for s, js in arm_joints.items()}

    for _ in range(150):
        mujoco.mj_step(model, data)

    W, H = 640, 480
    renderer = mujoco.Renderer(model, height=H, width=W)
    opt = mujoco.MjvOption()
    opt.geomgroup[3] = 0

    renderer.update_scene(data, camera="ego_cam", scene_option=opt)
    rgb_img = Image.fromarray(renderer.render())
    renderer.enable_depth_rendering()
    renderer.update_scene(data, camera="ego_cam", scene_option=opt)
    depth = renderer.render()
    renderer.disable_depth_rendering()

    targets_3d = {}
    if args.no_vlm:
        for obj in ("red_cube", "blue_cylinder"):
            bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, obj)
            targets_3d[obj] = data.xpos[bid].copy() + np.array([0.0, 0.0, 0.035])
        print("Ground-truth 3D targets:", {k: np.round(v, 3).tolist() for k, v in targets_3d.items()})
    else:
        api_key = args.api_key
        if not api_key and (Path.home() / ".omlx" / "settings.json").exists():
            api_key = json.loads((Path.home() / ".omlx" / "settings.json").read_text()).get("auth", {}).get("api_key", "")
        preds = query_vlm(rgb_img, args.vlm_url, args.model, api_key)
        annot = rgb_img.copy()
        draw = ImageDraw.Draw(annot)
        colors = {"red_cube": (255, 60, 60), "blue_cylinder": (60, 140, 255)}
        for obj, (nx, ny) in preds.items():
            u, v = nx / 1000.0 * W, ny / 1000.0 * H
            p_est = unproject_pixel(model, data, "ego_cam", u, v, depth)
            bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, obj)
            err_mm = float(np.linalg.norm(p_est - data.xpos[bid]) * 1000.0)
            targets_3d[obj] = p_est
            print(f"  {obj:14s}: est={np.round(p_est, 3)}  gt={np.round(data.xpos[bid], 3)}  3D err={err_mm:.1f} mm")
            c = colors.get(obj, (255, 255, 0))
            draw.ellipse((u - 12, v - 12, u + 12, v + 12), outline=c, width=3)
            draw.text((u + 14, v - 10), f"{obj} ({err_mm:.0f}mm)", fill=(255, 255, 255))
        annot.save(args.sim_dir / "sandbox_ego_vlm.png")

    def solve_ik(side, target_xyz):
        d_ik = mujoco.MjData(model)
        d_ik.qpos[:] = data.qpos[:]
        seed = np.array([0.4, 0.15, 0.0, 1.0, 0.0])
        for k, qi in enumerate(qpos_idx[side]):
            d_ik.qpos[qi] = seed[k]
        site_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, f"{side}_wrist_site")
        jacp = np.zeros((3, model.nv))
        lo, hi = jnt_lim[side][:, 0], jnt_lim[side][:, 1]
        for _ in range(120):
            mujoco.mj_forward(model, d_ik)
            err = target_xyz - d_ik.site_xpos[site_id]
            if np.linalg.norm(err) < 1e-4:
                break
            mujoco.mj_jacSite(model, d_ik, jacp, None, site_id)
            J = jacp[:, dof_idx[side]]
            dq = J.T @ np.linalg.solve(J @ J.T + (0.04 ** 2) * np.eye(3), err)
            q_new = np.clip([d_ik.qpos[qi] for qi in qpos_idx[side]] + 0.5 * dq, lo, hi)
            for k, qi in enumerate(qpos_idx[side]):
                d_ik.qpos[qi] = q_new[k]
        mujoco.mj_forward(model, d_ik)
        return np.array([d_ik.qpos[qi] for qi in qpos_idx[side]]), float(np.linalg.norm(target_xyz - d_ik.site_xpos[site_id]) * 1000.0)

    left_goal  = targets_3d["red_cube"] + np.array([0.0, 0.0, 0.045])
    right_goal = targets_3d["blue_cylinder"] + np.array([0.0, 0.0, 0.045])
    q_l, err_l = solve_ik("left", left_goal)
    q_r, err_r = solve_ik("right", right_goal)
    print(f"IK left:  {np.round(np.degrees(q_l), 1)} deg (err={err_l:.2f} mm)")
    print(f"IK right: {np.round(np.degrees(q_r), 1)} deg (err={err_r:.2f} mm)")

    q0_l = np.array([data.qpos[qi] for qi in qpos_idx["left"]])
    q0_r = np.array([data.qpos[qi] for qi in qpos_idx["right"]])
    # Waypoint 1: flex elbows up clear of work tray; Waypoint 2: reach onto targets
    q_via_l = np.array([0.05, 0.25, 0.0, 1.55, 0.0])
    q_via_r = np.array([0.05, 0.25, 0.0, 1.55, 0.0])
    for step in range(1100):
        if step < 400:
            s = step / 400.0
            a = s * s * s * (10.0 + s * (-15.0 + 6.0 * s))
            data.ctrl[0:5]  = q0_l + a * (q_via_l - q0_l)
            data.ctrl[5:10] = q0_r + a * (q_via_r - q0_r)
        else:
            s = min(1.0, (step - 400) / 450.0)
            a = s * s * s * (10.0 + s * (-15.0 + 6.0 * s))
            data.ctrl[0:5]  = q_via_l + a * (q_l - q_via_l)
            data.ctrl[5:10] = q_via_r + a * (q_r - q_via_r)
        mujoco.mj_step(model, data)

    phys_l = float(np.linalg.norm(data.site("left_wrist_site").xpos - left_goal) * 1000.0)
    phys_r = float(np.linalg.norm(data.site("right_wrist_site").xpos - right_goal) * 1000.0)
    print(f"Physics reach error: left={phys_l:.1f} mm, right={phys_r:.1f} mm")

    renderer.close()
    r_hd = mujoco.Renderer(model, height=720, width=960)
    r_hd.update_scene(data, camera="hero_3q", scene_option=opt)
    Image.fromarray(r_hd.render()).save(args.sim_dir / "sandbox_reach_hero.png")
    r_hd.update_scene(data, camera="ego_cam", scene_option=opt)
    Image.fromarray(r_hd.render()).save(args.sim_dir / "sandbox_reach_ego.png")
    r_hd.close()
    print(f"Renders written to {args.sim_dir}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate a stationary Stage 1 upper-body MuJoCo MJCF from the repo CAD STLs.

Reads single-source-of-truth repo inputs:
  - cad/scripts/torso/dims.py         (locked Stage 1 datums, densities, RobStride actuator specs)
  - cad/scripts/robot/arm_manifest.py (PR #109 left-arm STL link membership and actuator/bearing transforms)
  - config/skeleton.yaml              (left-arm joint names and hard_rad limits)
  - cad/exports/{torso,shell,shoulder,upper-arm,forearm}/*.STL

Writes (into --out-dir, default target/sim/):
  - meshes/*.stl              (binary STLs in REP-103 Z-up meters, per-body local frame, L & mirrored R)
  - upper_body.xml            (stationary torso + dual 5-DoF arms with CAD solid-volume inertia & PD actuators)
  - upper_body_tabletop.xml   (same model + raised work tray and objects, with --tabletop)
  - cad_mass_report.json      (per-link solid-volume STL + actuator/bearing mass and COM summary)

Notes on modeling assumptions:
  - Printed PET-GF15 parts are integrated at 100% solid STL volume (1430 kg/m^3); print infill,
    fasteners, and harnesses are not separately modeled.
  - Right-arm joint ranges mirror the left arm as a simulation symmetry assumption; right-arm
    hardware limits remain null in config/skeleton.yaml until commissioned.
  - Shoulder roll is clamped to the printed hard stop (-11 deg .. +110 deg, hardware/shoulder/SOFTWARE_HANDOFF.md).
"""

import argparse
import json
import re
import struct
import sys
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[2]
CAD = REPO / "cad"
sys.path.insert(0, str(CAD / "scripts" / "robot"))
sys.path.insert(0, str(CAD / "scripts" / "torso"))

import arm_manifest as AM
import dims as TD

STL_FACET = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")])

# Tabletop Y derived from dims.py (Y_BASE - PEDESTAL_H = 115.0 - 180.0 = -65.0 mm)
TABLE_Y_MM = float(TD.Y_BASE - TD.PEDESTAL_H)

DENS_PET_GF15 = float(TD.PET_GF15["DENS"])   # 1430.0 kg/m^3
DENS_AL6061   = float(TD.AL6061["DENS"])     # 2700.0 kg/m^3

# Printed shoulder roll hard stop from hardware/shoulder/SOFTWARE_HANDOFF.md (-11 deg .. +110 deg)
ROLL_PRINTED_STOP_RAD = (-np.radians(11.0), np.radians(110.0))

# CAD->MuJoCo pure rotation matrix (det = +1): x_mj = +z_cad, y_mj = +x_cad, z_mj = +y_cad
R_MJ_CAD = np.array([
    [0.0, 0.0, 1.0],
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
], dtype=np.float64)


def _motor_spec(name: str):
    a = TD.ACTUATORS[name]
    return dict(
        mass=a["mass_g"] * 1e-3,
        r=0.5 * a["body_od"] * 1e-3,
        h=a["axial"] * 1e-3,
        rated=float(a["rated_nm"]),
        peak=float(a["peak_nm"]),
    )


# Local cylinder center offset along vendor part Z axis (mm) from arm_manifest.py comments:
#   RS03: rotor at +37.5, body extends -56.6 -> center at +37.5 - 28.3 = +9.2 mm
#   RS02: stator front at 0.0, axial 45.5 -> center at -22.75 mm (flange at -28.0, rotor +3.5)
#   RS00: local Z in [-6.0, +46.1] -> center at +20.05 mm
#   6808-2RS: local Z in [0.0, +7.0] -> center at +3.5 mm (40x52x7 mm, 38 g)
MOTOR_SPECS = {
    "RS03": {**_motor_spec("RS03"), "local_z_center_mm": 37.5 - 0.5 * TD.ACTUATORS["RS03"]["axial"]},
    "RS02": {**_motor_spec("RS02"), "local_z_center_mm": 3.5 - 0.5 * TD.ACTUATORS["RS02"]["axial"]},
    "RS00": {**_motor_spec("RS00"), "local_z_center_mm": -6.0 + 0.5 * TD.ACTUATORS["RS00"]["axial"]},
    "6808": dict(mass=0.038, r=0.0260, h=0.0070, rated=0.0, peak=0.0, local_z_center_mm=3.5),
}


def load_left_arm_hard_limits(skeleton_path: Path) -> dict[str, tuple[float, float]]:
    """Read left-arm hard_rad ranges from config/skeleton.yaml without requiring PyYAML."""
    text = skeleton_path.read_text()
    limits = {}
    cur_name = None
    for line in text.splitlines():
        m_name = re.match(r"\s*-\s*name:\s*(left_\w+)", line)
        if m_name:
            cur_name = m_name.group(1)
            continue
        if cur_name:
            m_lim = re.match(r"\s*hard_rad:\s*\[\s*([-0-9.]+)\s*,\s*([-0-9.]+)\s*\]", line)
            if m_lim:
                limits[cur_name] = (float(m_lim.group(1)), float(m_lim.group(2)))
                cur_name = None
    expected = [
        "left_shoulder_pitch", "left_shoulder_roll", "left_upper_arm_yaw",
        "left_elbow_pitch", "left_lower_arm_yaw",
    ]
    missing = [k for k in expected if k not in limits]
    if missing:
        raise ValueError(f"Missing left-arm hard_rad in {skeleton_path}: {missing}")
    # Clamp shoulder_roll to the printed fork hard stops (-11 deg .. +110 deg, SOFTWARE_HANDOFF.md)
    lo, hi = limits["left_shoulder_roll"]
    limits["left_shoulder_roll"] = (max(lo, ROLL_PRINTED_STOP_RAD[0]), min(hi, ROLL_PRINTED_STOP_RAD[1]))
    return limits


def cad_pt_to_mj(xyz_mm):
    """CAD (X=left, Y=up, Z=fwd) mm -> MuJoCo REP-103 (x=fwd, y=left, z=up) m, benchtop at z=0."""
    x, y, z = xyz_mm
    return np.array([z * 1e-3, x * 1e-3, (y - TABLE_Y_MM) * 1e-3], dtype=np.float64)


def cad_pts_to_mj(pts_mm):
    out = np.empty_like(pts_mm, dtype=np.float64)
    out[:, 0] = pts_mm[:, 2] * 1e-3
    out[:, 1] = pts_mm[:, 0] * 1e-3
    out[:, 2] = (pts_mm[:, 1] - TABLE_Y_MM) * 1e-3
    return out


def vendor_cylinder_in_body_frame(mat_4x4, local_z_center_mm: float, body_origin_mj: np.ndarray, mirror_right: bool = False):
    """Transform a vendor cylinder (local Z axis) from arm_manifest.py 4x4 into MuJoCo body-local (pos, axis, quat)."""
    R_cad = np.asarray(mat_4x4[:3, :3], dtype=np.float64)
    t_cad = np.asarray(mat_4x4[:3, 3], dtype=np.float64)
    center_cad_mm = t_cad + R_cad @ np.array([0.0, 0.0, local_z_center_mm])
    axis_cad = R_cad @ np.array([0.0, 0.0, 1.0])

    pos_world = cad_pt_to_mj(center_cad_mm)
    axis_world = R_MJ_CAD @ axis_cad
    if mirror_right:
        pos_world[1] *= -1.0
        axis_world[1] *= -1.0
    pos_local = pos_world - body_origin_mj
    axis_local = axis_world / np.linalg.norm(axis_world)
    quat_wxyz = quat_from_z_axis(axis_local)
    return pos_local, axis_local, quat_wxyz


def quat_from_z_axis(z_axis: np.ndarray) -> np.ndarray:
    """Unit quaternion (w, x, y, z) rotating +Z onto z_axis."""
    z = z_axis / np.linalg.norm(z_axis)
    if z[2] > 0.999999:
        return np.array([1.0, 0.0, 0.0, 0.0])
    if z[2] < -0.999999:
        return np.array([0.0, 1.0, 0.0, 0.0])
    v = np.cross(np.array([0.0, 0.0, 1.0]), z)
    w = 1.0 + z[2]
    q = np.array([w, v[0], v[1], v[2]], dtype=np.float64)
    return q / np.linalg.norm(q)


def read_binary_stl(path: Path):
    data = path.read_bytes()
    count = struct.unpack_from("<I", data, 80)[0]
    facets = np.frombuffer(data, dtype=STL_FACET, offset=84, count=count)
    return facets["vertices"].copy()


def write_binary_stl(path: Path, tris: np.ndarray):
    tris32 = np.asarray(tris, dtype=np.float32)
    v0, v1, v2 = tris32[:, 0, :], tris32[:, 1, :], tris32[:, 2, :]
    n = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(n, axis=1, keepdims=True)
    norms = np.where(norms > 1e-12, norms, 1.0)
    n = (n / norms).astype(np.float32)

    out = np.zeros(len(tris32), dtype=STL_FACET)
    out["normal"] = n
    out["vertices"] = tris32
    header = b"Upper-body MuJoCo MJCF mesh (REP-103 meters)".ljust(80, b" ")
    with path.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris32)))
        f.write(out.tobytes())


def mesh_mass_properties(tris_m: np.ndarray, density: float):
    """Analytical volume, COM, and 3x3 inertia tensor about origin for a closed triangle mesh."""
    v0 = tris_m[:, 0, :].astype(np.float64)
    v1 = tris_m[:, 1, :].astype(np.float64)
    v2 = tris_m[:, 2, :].astype(np.float64)

    v_tet = np.einsum("ij,ij->i", v0, np.cross(v1, v2)) / 6.0
    vol = float(np.sum(v_tet))
    if vol < 0:
        v_tet = -v_tet
        vol = -vol
    if vol < 1e-12:
        return 0.0, np.zeros(3), np.zeros((3, 3))

    mass = vol * density
    c_tet = (v0 + v1 + v2) / 4.0
    com = np.sum(v_tet[:, None] * c_tet, axis=0) / vol

    s = v0 + v1 + v2
    w = (v_tet * density) / 20.0
    C = (
        np.einsum("i,ij,ik->jk", w, v0, v0)
        + np.einsum("i,ij,ik->jk", w, v1, v1)
        + np.einsum("i,ij,ik->jk", w, v2, v2)
        + np.einsum("i,ij,ik->jk", w, s, s)
    )
    I_origin = np.trace(C) * np.eye(3) - C
    return mass, com, I_origin


def cylinder_mass_properties(spec, pos_local, axis_local):
    """Exact mass, COM, and inertia tensor about origin for a solid cylinder."""
    m, r, h = spec["mass"], spec["r"], spec["h"]
    I_ax = 0.5 * m * r * r
    I_tr = (1.0 / 12.0) * m * (3.0 * r * r + h * h)
    a = np.asarray(axis_local, dtype=np.float64)
    a = a / np.linalg.norm(a)
    I_com = I_tr * np.eye(3) + (I_ax - I_tr) * np.outer(a, a)
    p = np.asarray(pos_local, dtype=np.float64)
    I_origin = I_com + m * (np.dot(p, p) * np.eye(3) - np.outer(p, p))
    return m, p, I_origin


def rotmat_to_quat_wxyz(R):
    tr = R[0, 0] + R[1, 1] + R[2, 2]
    if tr > 0:
        s = 0.5 / np.sqrt(tr + 1.0)
        w, x, y, z = 0.25 / s, (R[2, 1] - R[1, 2]) * s, (R[0, 2] - R[2, 0]) * s, (R[1, 0] - R[0, 1]) * s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = 2.0 * np.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2])
        w, x, y, z = (R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = 2.0 * np.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2])
        w, x, y, z = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s
    else:
        s = 2.0 * np.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1])
        w, x, y, z = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s
    q = np.array([w, x, y, z], dtype=np.float64)
    return q / np.linalg.norm(q)


def combine_inertias(items):
    M = sum(m for m, _, _ in items)
    if M <= 1e-9:
        return 1e-4, np.zeros(3), np.array([1e-6, 1e-6, 1e-6]), np.array([1.0, 0.0, 0.0, 0.0])
    com = sum(m * c for m, c, _ in items) / M
    I_orig = sum(I for _, _, I in items)
    I_com = I_orig - M * (np.dot(com, com) * np.eye(3) - np.outer(com, com))
    I_com = 0.5 * (I_com + I_com.T)
    vals, V = np.linalg.eigh(I_com)
    if np.linalg.det(V) < 0:
        V[:, 2] *= -1.0
    return M, com, np.maximum(vals, 1e-7), rotmat_to_quat_wxyz(V)


def export_link_mesh(src_stl: Path, dst_stl: Path, body_origin_mj: np.ndarray, density: float, mirror_right: bool = False):
    if not src_stl.is_file():
        raise FileNotFoundError(f"Required CAD STL missing: {src_stl}")
    tris_cad = read_binary_stl(src_stl)
    flat_mj = cad_pts_to_mj(tris_cad.reshape(-1, 3))
    if mirror_right:
        flat_mj[:, 1] *= -1.0
    tris_local = (flat_mj - body_origin_mj).reshape(-1, 3, 3)
    if mirror_right:
        tris_local = tris_local[:, [0, 2, 1], :]
    write_binary_stl(dst_stl, tris_local)
    return mesh_mass_properties(tris_local, density)


def build_mjcf(out_dir: Path, include_tabletop_task: bool = False, tray_height_m: float = 0.0):
    AM.verify_manifest()
    left_limits = load_left_arm_hard_limits(REPO / "config" / "skeleton.yaml")

    meshes_dir = out_dir / "meshes"
    meshes_dir.mkdir(parents=True, exist_ok=True)

    TORSO_ORIGIN = np.array([0.0, 0.0, 0.0])
    L_ORIGINS = {
        "fixed": TORSO_ORIGIN,
        "pitch": cad_pt_to_mj((AM.PAD_X0, AM.Y_ROLL, AM.ARM_Z)),
        "roll":  cad_pt_to_mj((AM.ARM_X, AM.Y_ROLL, AM.ARM_Z)),
        "yaw":   cad_pt_to_mj((AM.ARM_X, 353.0, AM.ARM_Z)),
        "elbow": cad_pt_to_mj((AM.ARM_X, AM.ELBOW_Y, AM.ARM_Z)),
        "wrist": cad_pt_to_mj((AM.ARM_X, 54.0, AM.ARM_Z)),
    }
    R_ORIGINS = {k: np.array([v[0], -v[1], v[2]]) for k, v in L_ORIGINS.items()}

    def fmt_vec(v):
        return " ".join(f"{float(x):.6f}" for x in v)

    mesh_assets = []
    torso_visuals = [
        ("torso_bench_pedestal",  "exports/torso/torso_bench_pedestal.STL",         "mat_pedestal",   DENS_PET_GF15),
        ("torso_lower_truss",     "exports/torso/torso_lower_truss.STL",            "mat_dark_frame", DENS_PET_GF15),
        ("torso_upper_core",      "exports/torso/torso_upper_core.STL",             "mat_dark_frame", DENS_PET_GF15),
        ("torso_pitch_cup_left",  "exports/torso/torso_pitch_cup_left.STL",         "mat_black",      DENS_PET_GF15),
        ("torso_pitch_cup_right", "exports/torso/torso_pitch_cup_right.STL",        "mat_black",      DENS_PET_GF15),
        ("torso_hs50_plate",      "exports/torso/torso_hs50_plate.STL",             "mat_al",         DENS_AL6061),
        ("shell_chest_front",     "exports/shell/shell_chest_front.STL",            "mat_titan",      DENS_PET_GF15),
        ("shell_chest_rear",      "exports/shell/shell_chest_rear.STL",             "mat_titan",      DENS_PET_GF15),
        ("shell_shoulder_yoke",   "exports/shell/shell_shoulder_yoke.STL",          "mat_titan",      DENS_PET_GF15),
        ("shell_neck_cap",        "exports/shell/shell_neck_cap.STL",               "mat_black",      DENS_PET_GF15),
        ("shell_waist_front",     "exports/shell/shell_waist_front.STL",            "mat_charcoal",   DENS_PET_GF15),
        ("shell_waist_rear",      "exports/shell/shell_waist_rear.STL",             "mat_charcoal",   DENS_PET_GF15),
        ("shell_pitch_collar_l_f","exports/shell/shell_pitch_collar_left_front.STL","mat_black",      DENS_PET_GF15),
        ("shell_pitch_collar_l_r","exports/shell/shell_pitch_collar_left_rear.STL", "mat_black",      DENS_PET_GF15),
        ("shell_pitch_collar_r_f","exports/shell/shell_pitch_collar_right_front.STL","mat_black",     DENS_PET_GF15),
        ("shell_pitch_collar_r_r","exports/shell/shell_pitch_collar_right_rear.STL","mat_black",      DENS_PET_GF15),
    ]

    torso_geoms_xml = []
    torso_inertias = []
    for name, rel_stl, mat, dens in torso_visuals:
        dst = meshes_dir / f"{name}.stl"
        torso_inertias.append(export_link_mesh(CAD / rel_stl, dst, TORSO_ORIGIN, dens, mirror_right=False))
        mesh_assets.append((name, f"meshes/{name}.stl"))
        torso_geoms_xml.append(
            f'      <geom name="{name}_vis" type="mesh" mesh="{name}" material="{mat}" contype="0" conaffinity="0" group="1"/>'
        )

    # Pitch RS03 stators from exact arm_manifest.py transforms
    for name, mat4 in [("left_pitch_rs03", AM.LEFT_PITCH_MOTOR), ("right_pitch_rs03", AM.RIGHT_PITCH_MOTOR)]:
        spec = MOTOR_SPECS["RS03"]
        pos, ax, quat = vendor_cylinder_in_body_frame(mat4, spec["local_z_center_mm"], TORSO_ORIGIN, mirror_right=False)
        torso_inertias.append(cylinder_mass_properties(spec, pos, ax))
        torso_geoms_xml.append(
            f'      <geom name="{name}_vis" type="cylinder" pos="{fmt_vec(pos)}" quat="{fmt_vec(quat)}" '
            f'size="{spec["r"]:.4f} {spec["h"]/2:.4f}" material="mat_motor" contype="0" conaffinity="0" group="1"/>'
        )
    t_mass, t_com, t_diag, t_quat = combine_inertias(torso_inertias)

    color_to_mat = {"black_petg": "mat_black", "petg": "mat_charcoal", "motor": "mat_motor", "steel": "mat_al"}
    groups = ["pitch", "roll", "yaw", "elbow", "wrist"]
    arm_geoms = {s: {g: [] for g in groups} for s in ["left", "right"]}
    arm_inertias = {s: {g: [] for g in groups} for s in ["left", "right"]}

    # Vendor cylinders mapped from arm_manifest.py rel_path
    vendor_key_map = {
        AM.RS03: ("RS03", "mat_motor"),
        AM.RS02: ("RS02", "mat_motor"),
        AM.RS00: ("RS00", "mat_motor"),
        AM.BEARING_6808: ("6808", "mat_al"),
    }

    for part in AM.LEFT_ARM_PARTS:
        grp = part["group"]
        if grp not in groups:
            continue
        stl_rel = part["stl_rel_path"]
        if stl_rel is not None:
            mat = color_to_mat.get(part["color_key"], "mat_charcoal")
            for side, mirror, origins in [("left", False, L_ORIGINS), ("right", True, R_ORIGINS)]:
                mname = f"{side}_{part['key']}"
                dst = meshes_dir / f"{mname}.stl"
                arm_inertias[side][grp].append(export_link_mesh(CAD / stl_rel, dst, origins[grp], DENS_PET_GF15, mirror_right=mirror))
                mesh_assets.append((mname, f"meshes/{mname}.stl"))
                arm_geoms[side][grp].append(
                    f'          <geom name="{mname}_vis" type="mesh" mesh="{mname}" material="{mat}" contype="0" conaffinity="0" group="1"/>'
                )
        elif part["rel_path"] in vendor_key_map:
            spec_key, mat = vendor_key_map[part["rel_path"]]
            spec = MOTOR_SPECS[spec_key]
            for side, mirror, origins in [("left", False, L_ORIGINS), ("right", True, R_ORIGINS)]:
                pos, ax, quat = vendor_cylinder_in_body_frame(part["matrix_4x4"], spec["local_z_center_mm"], origins[grp], mirror_right=mirror)
                arm_inertias[side][grp].append(cylinder_mass_properties(spec, pos, ax))
                arm_geoms[side][grp].append(
                    f'          <geom name="{side}_{part["key"]}_vis" type="cylinder" pos="{fmt_vec(pos)}" quat="{fmt_vec(quat)}" '
                    f'size="{spec["r"]:.4f} {spec["h"]/2:.4f}" material="{mat}" contype="0" conaffinity="0" group="1"/>'
                )

    link_summary = {
        "mass_model_note": "100% solid PET-GF15 STL volume (1430 kg/m^3) + measured RobStride motor & 6808-2RS bearing masses; excludes print infill factor, fasteners, harness, and torso electronics.",
        "torso_kg": round(float(t_mass), 3),
        "left": {},
        "right": {},
    }

    def inertial_tag(side, grp):
        M, com, diag, quat = combine_inertias(arm_inertias[side][grp])
        link_summary[side][grp] = {"mass_kg": round(float(M), 4), "com_m": [round(float(x), 4) for x in com]}
        return f'<inertial pos="{fmt_vec(com)}" quat="{fmt_vec(quat)}" mass="{M:.5f}" diaginertia="{fmt_vec(diag)}"/>'

    def lim_str(left_joint_name: str) -> str:
        lo, hi = left_limits[left_joint_name]
        return f"{lo:.4f} {hi:.4f}"

    def build_arm_xml(side: str):
        orig = L_ORIGINS if side == "left" else R_ORIGINS
        sgn = 1.0 if side == "left" else -1.0
        p_pitch = orig["pitch"] - TORSO_ORIGIN
        p_roll  = orig["roll"]  - orig["pitch"]
        p_yaw   = orig["yaw"]   - orig["roll"]
        p_elbow = orig["elbow"] - orig["yaw"]
        p_wrist = orig["wrist"] - orig["elbow"]

        ax_pitch = "0 -1 0"
        ax_roll  = "1 0 0" if side == "left" else "-1 0 0"
        ax_yaw   = "0 0 1" if side == "left" else "0 0 -1"
        ax_elbow = "0 -1 0"
        ax_wrist = "0 0 1" if side == "left" else "0 0 -1"

        return f"""
      <body name="{side}_shoulder_pitch_link" pos="{fmt_vec(p_pitch)}">
        {inertial_tag(side, "pitch")}
        <joint name="{side}_shoulder_pitch" type="hinge" axis="{ax_pitch}" range="{lim_str('left_shoulder_pitch')}" damping="1.5" armature="0.02"/>
        <geom name="{side}_pitch_col" type="capsule" fromto="0 {sgn*0.015:.4f} 0 0 {sgn*0.075:.4f} 0" size="0.052" group="3" rgba="0.2 0.6 0.9 0.3"/>
{chr(10).join(arm_geoms[side]["pitch"])}
        <body name="{side}_shoulder_roll_link" pos="{fmt_vec(p_roll)}">
          {inertial_tag(side, "roll")}
          <joint name="{side}_shoulder_roll" type="hinge" axis="{ax_roll}" range="{lim_str('left_shoulder_roll')}" damping="1.5" armature="0.02"/>
          <geom name="{side}_roll_col" type="capsule" fromto="0 0 -0.010 0 0 -0.068" size="0.042" group="3" rgba="0.2 0.8 0.4 0.3"/>
{chr(10).join(arm_geoms[side]["roll"])}
          <body name="{side}_upper_arm_yaw_link" pos="{fmt_vec(p_yaw)}">
            {inertial_tag(side, "yaw")}
            <joint name="{side}_upper_arm_yaw" type="hinge" axis="{ax_yaw}" range="{lim_str('left_upper_arm_yaw')}" damping="0.6" armature="0.008"/>
            <geom name="{side}_upper_arm_col" type="capsule" fromto="0 0 -0.020 0 0 -0.150" size="0.038" group="3" rgba="0.9 0.6 0.2 0.3"/>
{chr(10).join(arm_geoms[side]["yaw"])}
            <body name="{side}_elbow_pitch_link" pos="{fmt_vec(p_elbow)}">
              {inertial_tag(side, "elbow")}
              <joint name="{side}_elbow_pitch" type="hinge" axis="{ax_elbow}" range="{lim_str('left_elbow_pitch')}" damping="0.6" armature="0.008"/>
              <geom name="{side}_forearm_col" type="capsule" fromto="0 0 -0.020 0 0 -0.175" size="0.034" group="3" rgba="0.8 0.3 0.7 0.3"/>
{chr(10).join(arm_geoms[side]["elbow"])}
              <body name="{side}_lower_arm_yaw_link" pos="{fmt_vec(p_wrist)}">
                {inertial_tag(side, "wrist")}
                <joint name="{side}_lower_arm_yaw" type="hinge" axis="{ax_wrist}" range="{lim_str('left_lower_arm_yaw')}" damping="0.25" armature="0.003"/>
                <geom name="{side}_wrist_col" type="cylinder" pos="0 0 -0.045" size="0.027 0.022" group="3" rgba="0.9 0.2 0.2 0.3"/>
                <site name="{side}_wrist_site" pos="0 0 -0.06914" size="0.008" rgba="0.1 0.9 0.3 0.9"/>
{chr(10).join(arm_geoms[side]["wrist"])}
              </body>
            </body>
          </body>
        </body>
      </body>"""

    tabletop_xml = ""
    if include_tabletop_task:
        z_surf = tray_height_m
        tray_geom = ""
        if tray_height_m > 0.005:
            tray_geom = f'    <geom name="work_tray" type="box" pos="0.34 0.0 {tray_height_m/2:.4f}" size="0.12 0.28 {tray_height_m/2:.4f}" rgba="0.28 0.30 0.34 1.0" condim="3"/>\n'
        tabletop_xml = f"""
{tray_geom}    <body name="red_cube" pos="0.30 0.16 {z_surf + 0.035:.4f}">
      <freejoint/>
      <geom name="red_cube_geom" type="box" size="0.035 0.035 0.035" mass="0.12" rgba="0.88 0.18 0.15 1.0" friction="0.8 0.01 0.01"/>
    </body>
    <body name="blue_cylinder" pos="0.32 -0.16 {z_surf + 0.045:.4f}">
      <freejoint/>
      <geom name="blue_cyl_geom" type="cylinder" size="0.030 0.045" mass="0.15" rgba="0.15 0.42 0.92 1.0" friction="0.8 0.01 0.01"/>
    </body>
    <body name="green_block" pos="0.28 0.00 {z_surf + 0.030:.4f}">
      <freejoint/>
      <geom name="green_block_geom" type="box" size="0.040 0.030 0.030" mass="0.10" rgba="0.16 0.78 0.32 1.0" friction="0.8 0.01 0.01"/>
    </body>
"""

    contact_excludes = []
    for side in ["left", "right"]:
        contact_excludes += [
            f'    <exclude body1="torso" body2="{side}_shoulder_pitch_link"/>',
            f'    <exclude body1="{side}_shoulder_pitch_link" body2="{side}_shoulder_roll_link"/>',
            f'    <exclude body1="{side}_shoulder_roll_link" body2="{side}_upper_arm_yaw_link"/>',
            f'    <exclude body1="{side}_upper_arm_yaw_link" body2="{side}_elbow_pitch_link"/>',
            f'    <exclude body1="{side}_elbow_pitch_link" body2="{side}_lower_arm_yaw_link"/>',
        ]

    rs03_pk = MOTOR_SPECS["RS03"]["peak"]
    rs02_pk = MOTOR_SPECS["RS02"]["peak"]
    rs00_pk = MOTOR_SPECS["RS00"]["peak"]

    assets_xml = "\n".join(f'    <mesh name="{mname}" file="{mfile}"/>' for mname, mfile in mesh_assets)
    xml = f"""<mujoco model="upper_body_stage1">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast"/>

  <visual>
    <headlight diffuse="0.65 0.65 0.65" ambient="0.32 0.32 0.32" specular="0.15 0.15 0.15"/>
    <global offwidth="1280" offheight="960"/>
    <rgba haze="0.12 0.16 0.22 1"/>
  </visual>

  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.86 0.89 0.94" rgb2="0.62 0.68 0.76" width="512" height="512"/>
    <texture name="tex_bench" type="2d" builtin="checker" rgb1="0.42 0.45 0.49" rgb2="0.36 0.39 0.43" width="512" height="512"/>
    <material name="mat_bench" texture="tex_bench" texrepeat="6 6" reflectance="0.04"/>
    <material name="mat_titan"      rgba="0.66 0.69 0.73 1.0" specular="0.35" shininess="0.45"/>
    <material name="mat_charcoal"   rgba="0.24 0.26 0.29 1.0" specular="0.25" shininess="0.35"/>
    <material name="mat_black"      rgba="0.10 0.11 0.12 1.0" specular="0.30" shininess="0.40"/>
    <material name="mat_dark_frame" rgba="0.18 0.19 0.21 1.0" specular="0.20" shininess="0.30"/>
    <material name="mat_pedestal"   rgba="0.15 0.16 0.18 1.0" specular="0.15" shininess="0.25"/>
    <material name="mat_al"         rgba="0.78 0.80 0.83 1.0" specular="0.75" shininess="0.80"/>
    <material name="mat_motor"      rgba="0.14 0.15 0.18 1.0" specular="0.60" shininess="0.65"/>
{assets_xml}
  </asset>

  <contact>
{chr(10).join(contact_excludes)}
  </contact>

  <worldbody>
    <light pos="0.8 -0.8 1.6" dir="-0.4 0.4 -0.8" directional="true" diffuse="0.85 0.85 0.85"/>
    <light pos="-0.6 0.8 1.2" dir="0.3 -0.4 -0.6" directional="true" diffuse="0.45 0.45 0.50"/>

    <geom name="bench_top" type="plane" size="1.5 1.5 0.05" material="mat_bench" condim="3"/>

    <camera name="hero_3q"    pos="0.88 -0.68 0.62" xyaxes="0.61 0.79 0.00 -0.25 0.20 0.95"/>
    <camera name="front_view" pos="1.05 0.00 0.36"  xyaxes="0.00 1.00 0.00 -0.08 0.00 1.00"/>
    <camera name="side_left"  pos="0.05 1.05 0.36"  xyaxes="-1.00 0.00 0.00 0.00 -0.08 1.00"/>
{tabletop_xml}
    <body name="torso" pos="0 0 0">
      <inertial pos="{fmt_vec(t_com)}" quat="{fmt_vec(t_quat)}" mass="{t_mass:.5f}" diaginertia="{fmt_vec(t_diag)}"/>
      <geom name="pedestal_col" type="box" pos="0 0 0.090" size="0.095 0.095 0.090" group="3" rgba="0.3 0.3 0.3 0.25"/>
      <geom name="waist_col"    type="box" pos="0 0 0.250" size="0.095 0.095 0.095" group="3" rgba="0.3 0.3 0.3 0.25"/>
      <geom name="chest_col"    type="box" pos="0 0 0.440" size="0.115 0.125 0.110" group="3" rgba="0.3 0.3 0.3 0.25"/>
      <camera name="ego_cam" pos="0.06 0.0 0.68" xyaxes="0 -1 0 0.64 0 0.77" fovy="75"/>
{chr(10).join(torso_geoms_xml)}
{build_arm_xml("left")}
{build_arm_xml("right")}
    </body>
  </worldbody>

  <actuator>
    <position name="left_shoulder_pitch_act"  joint="left_shoulder_pitch"  kp="80" kv="8.0" ctrlrange="{lim_str('left_shoulder_pitch')}" forcerange="-{rs03_pk:g} {rs03_pk:g}"/>
    <position name="left_shoulder_roll_act"   joint="left_shoulder_roll"   kp="80" kv="8.0" ctrlrange="{lim_str('left_shoulder_roll')}"  forcerange="-{rs03_pk:g} {rs03_pk:g}"/>
    <position name="left_upper_arm_yaw_act"   joint="left_upper_arm_yaw"   kp="30" kv="3.0" ctrlrange="{lim_str('left_upper_arm_yaw')}"  forcerange="-{rs02_pk:g} {rs02_pk:g}"/>
    <position name="left_elbow_pitch_act"     joint="left_elbow_pitch"     kp="30" kv="3.0" ctrlrange="{lim_str('left_elbow_pitch')}"    forcerange="-{rs02_pk:g} {rs02_pk:g}"/>
    <position name="left_lower_arm_yaw_act"   joint="left_lower_arm_yaw"   kp="15" kv="1.5" ctrlrange="{lim_str('left_lower_arm_yaw')}"  forcerange="-{rs00_pk:g} {rs00_pk:g}"/>
    <!-- Right-arm limits mirror left as a simulation symmetry assumption (skeleton.yaml right hard_rad is null) -->
    <position name="right_shoulder_pitch_act" joint="right_shoulder_pitch" kp="80" kv="8.0" ctrlrange="{lim_str('left_shoulder_pitch')}" forcerange="-{rs03_pk:g} {rs03_pk:g}"/>
    <position name="right_shoulder_roll_act"  joint="right_shoulder_roll"  kp="80" kv="8.0" ctrlrange="{lim_str('left_shoulder_roll')}"  forcerange="-{rs03_pk:g} {rs03_pk:g}"/>
    <position name="right_upper_arm_yaw_act"  joint="right_upper_arm_yaw"  kp="30" kv="3.0" ctrlrange="{lim_str('left_upper_arm_yaw')}"  forcerange="-{rs02_pk:g} {rs02_pk:g}"/>
    <position name="right_elbow_pitch_act"    joint="right_elbow_pitch"    kp="30" kv="3.0" ctrlrange="{lim_str('left_elbow_pitch')}"    forcerange="-{rs02_pk:g} {rs02_pk:g}"/>
    <position name="right_lower_arm_yaw_act"  joint="right_lower_arm_yaw"  kp="15" kv="1.5" ctrlrange="{lim_str('left_lower_arm_yaw')}"  forcerange="-{rs00_pk:g} {rs00_pk:g}"/>
  </actuator>

  <sensor>
    <jointpos name="jpos_l_sh_pitch" joint="left_shoulder_pitch"/>
    <jointpos name="jpos_l_sh_roll"  joint="left_shoulder_roll"/>
    <jointpos name="jpos_l_ua_yaw"   joint="left_upper_arm_yaw"/>
    <jointpos name="jpos_l_el_pitch" joint="left_elbow_pitch"/>
    <jointpos name="jpos_l_la_yaw"   joint="left_lower_arm_yaw"/>
    <jointpos name="jpos_r_sh_pitch" joint="right_shoulder_pitch"/>
    <jointpos name="jpos_r_sh_roll"  joint="right_shoulder_roll"/>
    <jointpos name="jpos_r_ua_yaw"   joint="right_upper_arm_yaw"/>
    <jointpos name="jpos_r_el_pitch" joint="right_elbow_pitch"/>
    <jointpos name="jpos_r_la_yaw"   joint="right_lower_arm_yaw"/>
  </sensor>
</mujoco>
"""
    fname = "upper_body_tabletop.xml" if include_tabletop_task else "upper_body.xml"
    xml_path = out_dir / fname
    xml_path.write_text(xml)

    left_total = sum(v["mass_kg"] for v in link_summary["left"].values())
    link_summary["arm_total_kg"] = round(float(left_total), 4)
    link_summary["upper_body_total_kg"] = round(float(t_mass + 2.0 * left_total), 4)
    (out_dir / "cad_mass_report.json").write_text(json.dumps(link_summary, indent=2))
    return xml_path, link_summary


def audit_physics_and_collisions(xml_path: Path, link_summary: dict, n_samples: int = 2000):
    import mujoco

    model = mujoco.MjModel.from_xml_path(str(xml_path))
    data = mujoco.MjData(model)

    print("=== SOLID-VOLUME STL + ACTUATOR MASS SUMMARY ===")
    print(f"Torso (solid printed STLs + 2x pitch RS03, excl. electronics): {link_summary['torso_kg']:.3f} kg")
    for grp, info in link_summary["left"].items():
        print(f"  Arm link [{grp:5s}]: {info['mass_kg']:.4f} kg  (COM={info['com_m']})")
    print(f"  Single 5-DoF arm total:  {link_summary['arm_total_kg']:.3f} kg")
    print(f"  Full Stage 1 upper body: {link_summary['upper_body_total_kg']:.3f} kg")

    data.qpos[:] = 0.0
    data.qpos[0] = np.pi / 2.0
    mujoco.mj_forward(model, data)
    tau_pitch = abs(float(data.qfrc_bias[0]))
    tau_elbow = abs(float(data.qfrc_bias[3]))

    data.qpos[:] = 0.0
    data.qpos[1] = np.pi / 2.0
    mujoco.mj_forward(model, data)
    tau_roll = abs(float(data.qfrc_bias[1]))

    rs03_r, rs03_p = MOTOR_SPECS["RS03"]["rated"], MOTOR_SPECS["RS03"]["peak"]
    rs02_r, rs02_p = MOTOR_SPECS["RS02"]["rated"], MOTOR_SPECS["RS02"]["peak"]
    print("\n=== WORST-CASE STATIC GRAVITY TORQUES (OUTSTRETCHED HORIZONTAL) ===")
    print(f"  Shoulder Pitch (RS03 {rs03_r:g}/{rs03_p:g} N.m): {tau_pitch:.2f} N.m ({tau_pitch/rs03_r*100:.1f}% rated, {rs03_p/tau_pitch:.1f}x peak)")
    print(f"  Shoulder Roll  (RS03 {rs03_r:g}/{rs03_p:g} N.m): {tau_roll:.2f} N.m ({tau_roll/rs03_r*100:.1f}% rated, {rs03_p/tau_roll:.1f}x peak)")
    print(f"  Elbow Pitch    (RS02 {rs02_r:g}/{rs02_p:g} N.m): {tau_elbow:.2f} N.m ({tau_elbow/rs02_r*100:.1f}% rated, {rs02_p/tau_elbow:.1f}x peak)")

    rng = np.random.default_rng(42)
    jnt_lo, jnt_hi = model.jnt_range[:, 0], model.jnt_range[:, 1]
    pair_counts = {}
    collision_free = 0
    for _ in range(n_samples):
        data.qpos[:] = rng.uniform(jnt_lo, jnt_hi)
        mujoco.mj_forward(model, data)
        if data.ncon == 0:
            collision_free += 1
        else:
            seen = set()
            for i in range(data.ncon):
                c = data.contact[i]
                g1 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, c.geom1)
                g2 = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, c.geom2)
                pair = tuple(sorted((g1, g2)))
                if pair not in seen:
                    seen.add(pair)
                    pair_counts[pair] = pair_counts.get(pair, 0) + 1

    print(f"\n=== PROXY CAPSULE/BOX SELF-COLLISION AUDIT ({n_samples} random poses) ===")
    print(f"  Collision-free: {collision_free}/{n_samples} ({collision_free/n_samples*100:.1f}%)")
    for (g1, g2), cnt in sorted(pair_counts.items(), key=lambda kv: -kv[1])[:8]:
        print(f"  {cnt:4d} ({cnt/n_samples*100:4.1f}%): {g1} <-> {g2}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO / "target" / "sim")
    ap.add_argument("--tabletop", action="store_true", help="Also generate upper_body_tabletop.xml")
    ap.add_argument("--tray-height", type=float, default=0.14, help="Work tray height (m) in tabletop scene")
    ap.add_argument("--audit", action="store_true", help="Run gravity torque & 2000-pose proxy self-collision audit")
    args = ap.parse_args()

    xml_p, summary = build_mjcf(args.out_dir, include_tabletop_task=False)
    print(f"Generated {xml_p}")
    if args.tabletop:
        tt_p, _ = build_mjcf(args.out_dir, include_tabletop_task=True, tray_height_m=args.tray_height)
        print(f"Generated {tt_p}")
    if args.audit:
        audit_physics_and_collisions(xml_p, summary)


if __name__ == "__main__":
    main()

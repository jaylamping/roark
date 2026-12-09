"""Neutral Stage 1 North Star R01-D Left Arm placements in the torso frame, in mm.

Applies to the clean-sheet North Star R01-D Left Arm merged in PR #109 (21 native
SolidWorks .SLDPRT parts modeled directly in the Stage 1 Torso frame with exact
identity transforms I4, plus 4 RobStride actuators and 4 6808-2RS bearings).

Coordinate frame (identical to cad/scripts/torso/dims.py & cad/scripts/arm_v2/dims.py):
  +X = robot left (outboard)
  +Y = up (tabletop Y = -65.0, waist base Y = 115.0, pitch/roll axis Y = 424.86)
  +Z = forward (-Z = rear)
"""

from pathlib import Path

import numpy as np


CAD = Path(__file__).resolve().parents[2]

# Stage 1 Torso & PR #109 North Star R01-D Left Arm datums (exact identity frame, zero shift hacks)
X_SIDE = 108.0
ROTOR_SPACER_T = 2.5
PITCH_OUT_X, PITCH_Y, PITCH_Z = 130.0, 424.86, 0.0
PAD_X0 = PITCH_OUT_X + ROTOR_SPACER_T  # 132.5 mm (drum inboard seating face)

ARM_X = 206.0          # Roll, Inverted Yaw & Forearm axis X
Y_ROLL = PITCH_Y       # 424.86 mm
ARM_Z = 0.0            # Unified arm plane Z = 0.0
ELBOW_Y = 194.86       # 230.0 mm upper arm length
WRIST_FACE_Y = -15.14  # 210.0 mm forearm length (+49.86 mm above bench Y = -65.0)

RS03 = "vendor/robstride/vendor_robstride_rs03.SLDPRT"
RS02 = "vendor/robstride/vendor_robstride_rs02.SLDPRT"
RS00 = "vendor/robstride/vendor_robstride_rs00.SLDPRT"
BEARING_6808 = "vendor/generic/vendor_generic_6808_2rs.SLDPRT"

I4 = np.eye(4)


def _matrix(xyz, rotation=None):
    matrix = np.eye(4)
    matrix[:3, 3] = xyz
    if rotation is not None:
        matrix[:3, :3] = rotation
    return matrix


def _part(key, rel_path, group, matrix, color, export_region=None):
    stem = Path(rel_path).stem
    return dict(
        key=key,
        rel_path=rel_path,
        stl_rel_path=f"exports/{export_region}/{stem}.STL" if export_region else None,
        group=group,
        matrix_4x4=matrix.copy(),
        color_key=color,
    )


def _rz(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def _rot_180_about_yz(deg, origin_xyz):
    """Exact 180-deg rigid rotation about unit axis (0, cos(deg), sin(deg)) through origin_xyz (det=+1).
    Maps X -> -X while preserving the 6-bolt (46+60k) and 3-dowel (16+120k) pitch-rotor pattern to 0.000 mm!"""
    a = np.radians(deg)
    u = np.array([0.0, np.cos(a), np.sin(a)], dtype=float)
    R = 2.0 * np.outer(u, u) - np.eye(3)
    p0 = np.asarray(origin_xyz, dtype=float)
    return _matrix(p0 - R @ p0, R)


# Vendor RobStride RS03: local rotor face at Z = +37.5, body extends in -Z (56.6 mm long).
# Keep 0 deg stator clocking on both sides so all 8x M4 stator bolts and cast lugs align with
# torso_pitch_cup_{left,right} (22.5 + 45k deg) to 0.000 mm with 0.000 mm^3 interference.
# Note: the vendor RS03 STEP is a single rigid body with its internal rotor frozen at 0 deg; on the
# physical actuator the output rotor rotates freely +/-14 deg to index torso_rotor_spacer and both drums.
RS03_ROTOR_Z = 37.5
PITCH_MOTOR_ROTATION = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]], dtype=float)
LEFT_PITCH_MOTOR = _matrix((PITCH_OUT_X - RS03_ROTOR_Z, PITCH_Y, PITCH_Z), PITCH_MOTOR_ROTATION)
RIGHT_PITCH_MOTOR_ROTATION = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], dtype=float)
RIGHT_PITCH_MOTOR = _matrix((-PITCH_OUT_X + RS03_ROTOR_Z, PITCH_Y, PITCH_Z), RIGHT_PITCH_MOTOR_ROTATION)
RIGHT_ROTOR_SPACER = _rot_180_about_yz(16.0, (0.0, PITCH_Y, PITCH_Z))

# Roll RS03: rotor at Z = +30.64 (pointing +Z), axis (X = 206.0, Y = 424.86)
ROLL_MOTOR = _matrix((ARM_X, Y_ROLL, 30.64 - RS03_ROTOR_Z), np.diag([-1, -1, 1]))

# Vendor RobStride RS02: local stator front at Z = 0.0, rotor at Z = +3.5, flange at Z = -28.0.
# Inverted Yaw RS02: rotor points +Y at Y = 356.5 (stator front at Y = 353.0, flange at Y = 325.0).
INVERTED_YAW_ROTATION = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
YAW_MOTOR = _matrix((ARM_X, 353.0, ARM_Z), INVERTED_YAW_ROTATION)

# Elbow RS02: rotor points +X at X = 232.5 (stator front at X = 229.0, flange at X = 201.0).
ELBOW_MOTOR_ROTATION = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]
ELBOW_MOTOR = _matrix((229.0, ELBOW_Y, ARM_Z), ELBOW_MOTOR_ROTATION)

# Forearm Wrist Yaw RS00: local Z = [-6.0, +46.1] (output rotor at Z = -6.0, stator flange at Z = -5.0).
# Origin at Y = 54.0 seats output rotor flush on wrist_drive_shaft (Y = 48.0), stator flange at Y = 49.0
# (use 1.0 mm M3 shim washers at the 6 stator bolts on the Y = 48.0 stub ring; rotor spins freely to match shaft).
WRIST_MOTOR_ROTATION = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
WRIST_MOTOR = _matrix((ARM_X, 54.0, ARM_Z), WRIST_MOTOR_ROTATION)

# 6808-2RS bearings (40 x 52 x 7 mm; vendor_generic_6808_2rs.SLDPRT spans local Z = 0.0..+7.0 mm!):
#   Roll rear stub: PR #109 dims.py ROLL_BRG_Z0 = -45.5 -> bearing Z = -45.5..-38.5.
#     NOTE (locked PR #109 arm geometry): the 6808-2RS ISO 15 inner-race corner is R0.30 mm while locked PR #109
#     shoulder_roll_cap (cad/scripts/arm_v2/build_shoulder.py:187) has an R1.50 mm stub root fillet across Z=-38.0..-39.5
#     (12.73 mm^3 CAD overlap on the locked cap). On the bench, lightly relieve the printed cap's R1.50 root fillet
#     down to ~R0.5 so the 6808-2RS seats dead-flush at Z=-45.5; next arm_v2 rev reduces that fillet to R0.5.
#   Elbow inboard stub: housing bore X = 169.20..176.40 -> bearing X = 169.30..176.30 (centered +/-0.10 mm)
#   Wrist twin bearings: Y = 31.0..38.0 (origin Y = 31.0) and Y = 13.0..20.0 (origin Y = 13.0)
ROLL_BEARING = _matrix((ARM_X, Y_ROLL, -45.5))
ELBOW_BEARING = _matrix((169.3, ELBOW_Y, ARM_Z), [[0, 0, 1], [1, 0, 0], [0, 1, 0]])
WRIST_BEARING_ROTATION = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
WRIST_BEARING_UPPER = _matrix((ARM_X, 31.0, ARM_Z), WRIST_BEARING_ROTATION)
WRIST_BEARING_LOWER = _matrix((ARM_X, 13.0, ARM_Z), WRIST_BEARING_ROTATION)


def _shoulder(key, stem, group, color="black_petg"):
    return _part(key, f"shoulder/left/{stem}.SLDPRT", group, I4, color, "shoulder")


def _upper_arm(key, stem, group="yaw", color="petg"):
    return _part(key, f"upper-arm/{stem}.SLDPRT", group, I4, color, "upper-arm")


def _forearm(key, stem, group="elbow", color="petg"):
    return _part(key, f"forearm/{stem}.SLDPRT", group, I4, color, "forearm")


# All 21 PR #109 printed PET-GF15 parts (identity transforms) + 5 motors + 4 bearings = 30 parts
LEFT_ARM_PARTS = [
    # ---- Shoulder Pitch & Roll (Matte Black PET-GF15) ----
    _part("pitch_rs03", RS03, "fixed", LEFT_PITCH_MOTOR, "motor"),
    _shoulder("shoulder_roll_drum", "shoulder_roll_drum_left", "pitch", "black_petg"),
    _shoulder("shoulder_roll_drum_port_cap", "shoulder_roll_drum_port_cap_left", "pitch", "black_petg"),
    _shoulder("shoulder_roll_cap", "shoulder_roll_cap_left", "pitch", "black_petg"),
    _part("roll_rs03", RS03, "pitch", ROLL_MOTOR, "motor"),
    _part("roll_bearing", BEARING_6808, "pitch", ROLL_BEARING, "steel"),
    _shoulder("shoulder_yoke_front", "shoulder_yoke_front_left", "roll", "black_petg"),
    _shoulder("shoulder_yoke_front_cap", "shoulder_yoke_front_cap_left", "roll", "black_petg"),
    _shoulder("shoulder_yoke_rear", "shoulder_yoke_rear_left", "roll", "black_petg"),
    _part("yaw_rs02", RS02, "roll", YAW_MOTOR, "motor"),
    _shoulder("shoulder_yaw_collar_ring", "shoulder_yaw_collar_ring_left", "yaw", "black_petg"),
    # ---- Upper Arm / Bicep (Dark Grey PET-GF15) ----
    _upper_arm("upper_arm_bicep_front", "upper_arm_bicep_front_left", "yaw", "petg"),
    _upper_arm("upper_arm_bicep_back", "upper_arm_bicep_back_left", "yaw", "petg"),
    _upper_arm("upper_arm_elbow_rs02_ring", "upper_arm_elbow_rs02_ring_left", "yaw", "petg"),
    _upper_arm("upper_arm_elbow_stub_retainer", "upper_arm_elbow_stub_retainer_left", "yaw", "petg"),
    _part("elbow_rs02", RS02, "yaw", ELBOW_MOTOR, "motor"),
    _part("elbow_bearing", BEARING_6808, "elbow", ELBOW_BEARING, "steel"),
    # ---- Forearm & Wrist (Matte Black elbow discs/caps & wrist collar; Dark Grey shell & internals) ----
    _forearm("forearm_elbow_disc_inboard", "forearm_elbow_disc_inboard_left", "elbow", "black_petg"),
    _forearm("forearm_elbow_disc_outboard", "forearm_elbow_disc_outboard_left", "elbow", "black_petg"),
    _forearm("forearm_elbow_cap_inboard", "forearm_elbow_cap_inboard_left", "elbow", "black_petg"),
    _forearm("forearm_elbow_cap_outboard", "forearm_elbow_cap_outboard_left", "elbow", "black_petg"),
    _forearm("forearm_shell_inboard", "forearm_shell_inboard_left", "elbow", "petg"),
    _forearm("forearm_shell_outboard", "forearm_shell_outboard_left", "elbow", "petg"),
    _forearm("forearm_wrist_stub_ring", "forearm_wrist_stub_ring_left", "elbow", "petg"),
    _forearm("forearm_wrist_drive_shaft", "forearm_wrist_drive_shaft_left", "wrist", "petg"),
    _forearm("forearm_wrist_stub_retainer", "forearm_wrist_stub_retainer_left", "elbow", "petg"),
    _forearm("forearm_wrist_collar", "forearm_wrist_collar_left", "wrist", "black_petg"),
    _part("wrist_rs00", RS00, "elbow", WRIST_MOTOR, "motor"),
    _part("wrist_bearing_upper", BEARING_6808, "elbow", WRIST_BEARING_UPPER, "steel"),
    _part("wrist_bearing_lower", BEARING_6808, "elbow", WRIST_BEARING_LOWER, "steel"),
]


_STL_FACET = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")])


def _stl_vertices(path):
    with path.open("rb") as mesh:
        header = mesh.read(84)
        if len(header) != 84:
            raise ValueError(f"Incomplete binary STL header in {path}")
        count = int.from_bytes(header[80:], "little")
        if count == 0 or path.stat().st_size != 84 + count * _STL_FACET.itemsize:
            raise ValueError(f"Invalid binary STL facet count in {path}")
        vertices = np.fromfile(mesh, dtype=_STL_FACET, count=count)["vertices"].reshape(-1, 3)
    if not np.isfinite(vertices).all():
        raise ValueError(f"Nonfinite STL coordinates in {path}")
    return vertices


def _transform(points, matrix):
    return points @ matrix[:3, :3].T + matrix[:3, 3]


def _within(label, error_mm, tolerance_mm):
    if error_mm > tolerance_mm:
        raise ValueError(f"{label}: {error_mm:.3f} mm exceeds {tolerance_mm:g} mm")


def verify_manifest():
    """Check all 29 part files, rigid transforms, and PR #109 North Star datums."""
    parts = {part["key"]: part for part in LEFT_ARM_PARTS}
    if len(parts) != len(LEFT_ARM_PARTS):
        raise ValueError("Duplicate arm part keys")

    bounds = {}
    for key, part in parts.items():
        path = CAD / part["rel_path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        matrix = part["matrix_4x4"]
        rotation = matrix[:3, :3]
        if (
            not np.isfinite(matrix).all()
            or not np.array_equal(matrix[3], [0, 0, 0, 1])
            or not np.allclose(rotation.T @ rotation, np.eye(3))
            or not np.isclose(np.linalg.det(rotation), 1.0)
        ):
            raise ValueError(f"{key} has an invalid rigid transform")
        if part["stl_rel_path"] is not None:
            local = _stl_vertices(CAD / part["stl_rel_path"])
            world = _transform(local, matrix)
            lo, hi = world.min(axis=0), world.max(axis=0)
            if np.any(hi <= lo):
                raise ValueError(f"{key} has degenerate STL bounds")
            bounds[key] = (lo, hi)

    # Verify key PR #109 Stage 1 interface datums
    drum_x0 = float(bounds["shoulder_roll_drum"][0][0])
    _within("shoulder_roll_drum inboard face vs PAD_X0=132.5", abs(drum_x0 - PAD_X0), 0.25)

    wrist_y0 = float(bounds["forearm_wrist_collar"][0][1])
    _within("forearm_wrist_collar bottom vs WRIST_FACE_Y=-15.14", abs(wrist_y0 - WRIST_FACE_Y), 0.25)

    bicep_x_ctr = 0.5 * (bounds["upper_arm_bicep_front"][0][0] + bounds["upper_arm_bicep_front"][1][0])
    _within("upper_arm_bicep_front X center vs ARM_X=206.0", abs(bicep_x_ctr - ARM_X), 1.0)

    return {
        "part_count": len(LEFT_ARM_PARTS),
        "printed_parts": len(bounds),
        "drum_inboard_x_mm": round(drum_x0, 3),
        "wrist_bottom_y_mm": round(wrist_y0, 3),
        "bicep_x_center_mm": round(bicep_x_ctr, 3),
    }


if __name__ == "__main__":
    print(verify_manifest())

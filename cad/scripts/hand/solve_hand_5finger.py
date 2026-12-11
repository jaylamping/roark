"""5-Finger Layout 2A Anthropomorphic Hand Kinematics & Pinch-Opposition Verifier (Torso Frame, mm).

Scales the verified closed-loop double-4-bar linkage (from solve_4bar.py) across all 4 fingers
matching cad/hand/hand_requirements.md:
  - Index  (78 mm: 38.0 / 22.0 / 18.0 mm, X = X0 + 27.75, Y_MCP = -139.0, W = 15.0 mm)
  - Middle (86 mm: 42.0 / 24.5 / 19.5 mm, X = X0 +  9.25, Y_MCP = -142.0, W = 15.5 mm)
  - Ring   (80 mm: 39.0 / 22.5 / 18.5 mm, X = X0 -  9.25, Y_MCP = -139.0, W = 15.0 mm)
  - Pinky  (64 mm: 31.0 / 18.0 / 15.0 mm, X = X0 - 27.75, Y_MCP = -133.0, W = 13.5 mm)
Plus the 2-DOF opposable Thumb (62 mm: 34.0 mm proximal + 28.0 mm distal):
  - Fixed CMC turret on radial (+X) palm edge: cmc_xyz = (X0 + 36.5, -96.0, +4.0), world-Y opposition axis (0..95 deg)
  - Moving CMC carrier rigidly mounted to turret shaft: offset (+6.5, -10.5, 0.0) in turret frame,
    permanently canted +40 deg radial abduction around Z, carrying the transverse flexion hinge (0..80 deg).

Verifies:
  1. Every finger reaches 0..90 deg MCP curl with transmission angle mu_min >= 40 deg.
  2. 3D thumb-to-index & thumb-to-middle precision pinch (pad-to-pad gap <= 2.5 mm, opposing pad normals).
  3. Tendon stroke (R_drum = 7.5 mm) fits inside HLS3606M spool travel (<= 23.5 mm).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import solve_4bar as S4  # noqa: E402

X0 = 206.0
Y_PALM_ROOT = -58.5  # Mates hand_wrist_palm_yoke_left bottom flange (4x M3 @ X0+-21, Z=+-4.5)

# Finger definitions (Torso Frame, Left Hand: +X radial/thumb, -X ulnar/pinky, -Y distal, +Z palmar)
FINGERS = {
    "index":  dict(x=X0 + 27.75, y_mcp=-139.0, z=0.0, w=15.0, l1=38.0, l2=22.0, l3=18.0, scale=1.000, part_tag="78"),
    "middle": dict(x=X0 +  9.25, y_mcp=-142.0, z=0.0, w=15.5, l1=42.0, l2=24.5, l3=19.5, scale=1.103, part_tag="86"),
    "ring":   dict(x=X0 -  9.25, y_mcp=-139.0, z=0.0, w=15.0, l1=39.0, l2=22.5, l3=18.5, scale=1.026, part_tag="80"),
    "pinky":  dict(x=X0 - 27.75, y_mcp=-133.0, z=0.0, w=13.5, l1=31.0, l2=18.0, l3=15.0, scale=0.821, part_tag="64"),
}

# Base 4-bar parameters at scale=1.0 (from verified solve_4bar.py)
# Solver convention: +x = distal (-Y in CAD), +y = dorsal (-Z in CAD), -y = palmar (+Z in CAD)
BASE_A = (-2.50, -6.00)
BASE_B_R, BASE_B_ANG = 6.20, 150.0
BASE_C = (-0.50, -5.20)
BASE_D_R, BASE_D_ANG = 6.30, 145.0

# 2-DOF Opposable Thumb geometry (Left Hand, physical world-Y turret + canted moving carrier)
THUMB = dict(
    cmc_xyz=(X0 + 36.5, -86.0, 4.0),
    carrier_off=(6.5, -10.5, 0.0),   # Flexion hinge origin in turret-rotated frame
    pitch_deg=38.0,                  # Permanent palmar pitch cant in carrier
    abduct_deg=18.0,                 # Permanent radial abduction cant in carrier
    pronation_deg=65.0,              # Permanent pad pronation in carrier so thumb pad opposes fingers
    l_prox=34.0,
    l_dist=28.0,
    w=16.0,
    opp_max_deg=95.0,
    flex_max_deg=80.0,
    ip_ratio=0.65,                   # Coupled IP = 0.65 * MCP
)

R_DRUM_MM = 7.5          # MCP drive pulley radius
MAX_SPOOL_STROKE_MM = 23.5  # HLS3606M 180 deg usable stroke at R=7.5 mm


def finger_4bar_params(name: str) -> dict:
    """Return 4-bar parameters in solver frame AND exact local CAD (Y, Z) pin coordinates."""
    f = FINGERS[name]
    s = f["scale"]
    ax, ay = BASE_A[0] * s, BASE_A[1] * s
    br = BASE_B_R * s
    bx_rel = br * math.cos(math.radians(BASE_B_ANG))
    by_rel = br * math.sin(math.radians(BASE_B_ANG))
    bx0 = f["l1"] + bx_rel
    by0 = by_rel
    l_bar1 = math.hypot(bx0 - ax, by0 - ay)

    cx, cy = BASE_C[0] * s, BASE_C[1] * s
    dr = BASE_D_R * s
    dx_rel = dr * math.cos(math.radians(BASE_D_ANG))
    dy_rel = dr * math.sin(math.radians(BASE_D_ANG))
    dx0 = f["l2"] + dx_rel
    dy0 = dy_rel
    l_bar2 = math.hypot(dx0 - cx, dy0 - cy)

    # Exact CAD local coordinates: Y_cad = -x_solver, Z_cad = -y_solver
    return dict(
        ax=ax, ay=ay, br=br, l_bar1=l_bar1,
        cx=cx, cy=cy, dr=dr, l_bar2=l_bar2,
        # Pin A in palm torso frame relative to MCP (y_mcp, z_mcp):
        cad_a_dy=-ax, cad_a_dz=-ay,
        # Pin B in middle phalanx local frame (origin = PIP):
        cad_b_y=-bx_rel, cad_b_z=-by_rel,
        # Pin C in proximal phalanx local frame (origin = MCP; PIP is at Y = -l1):
        cad_c_y=-f["l1"] - cx, cad_c_z=-cy,
        # Pin D in distal phalanx local frame (origin = DIP):
        cad_d_y=-dx_rel, cad_d_z=-dy_rel,
    )


def solve_finger_curl(name: str, mcp_deg: float):
    """Step 0 -> mcp_deg using solve_4bar.solve_fourbar_step; return (pip_deg, dip_deg, mu_min, tip_xyz, pad_xyz, pad_n)."""
    f = FINGERS[name]
    p = finger_4bar_params(name)
    prev_b = None
    prev_d = None
    pip_rel = 0.0
    dip_rel = 0.0
    mu_min = 999.0

    steps = max(1, int(abs(mcp_deg)))
    for k in range(steps + 1):
        t1 = mcp_deg * k / steps
        r1 = S4.solve_fourbar_step(f["l1"], p["ax"], p["ay"], p["br"], BASE_B_ANG, p["l_bar1"], t1, prev_b=prev_b)
        if r1 is None:
            return None
        pip_rel, mu1, prev_b = r1["theta_out"], r1["mu"], r1["B"]
        r2 = S4.solve_fourbar_step(f["l2"], p["cx"], p["cy"], p["dr"], BASE_D_ANG, p["l_bar2"], pip_rel, prev_b=prev_d)
        if r2 is None:
            return None
        dip_rel, mu2, prev_d = r2["theta_out"], r2["mu"], r2["B"]
        mu_min = min(mu_min, mu1, mu2)

    a1 = math.radians(mcp_deg)
    a2 = math.radians(mcp_deg + pip_rel)
    a3 = math.radians(mcp_deg + pip_rel + dip_rel)
    u = f["l1"] * math.cos(a1) + f["l2"] * math.cos(a2) + f["l3"] * math.cos(a3)
    palmar = f["l1"] * math.sin(a1) + f["l2"] * math.sin(a2) + f["l3"] * math.sin(a3)
    tip_xyz = (f["x"], f["y_mcp"] - u, f["z"] + palmar)
    # Palmar fingertip pad center (4.0 mm proximal of tip apex, 4.2 mm palmar surface offset)
    pad_u = f["l1"] * math.cos(a1) + f["l2"] * math.cos(a2) + (f["l3"] - 4.0) * math.cos(a3)
    pad_p = f["l1"] * math.sin(a1) + f["l2"] * math.sin(a2) + (f["l3"] - 4.0) * math.sin(a3)
    pad_n = (0.0, math.sin(a3), math.cos(a3))
    r_pad = 4.2 * f["scale"]
    pad_xyz = (f["x"], f["y_mcp"] - pad_u + r_pad * pad_n[1], f["z"] + pad_p + r_pad * pad_n[2])
    return pip_rel, dip_rel, mu_min, tip_xyz, pad_xyz, pad_n


def mat3_mul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def mat3_v(M, v):
    return tuple(sum(M[i][k] * v[k] for k in range(3)) for i in range(3))


def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def rot_y(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def thumb_kinematics(opp_deg: float, flex_deg: float):
    """Exact 2-DOF thumb kinematics matching the physical world-Y turret + canted moving carrier.

    Returns (flex_origin_xyz, R_carrier, tip_xyz, pad_xyz, pad_n).
    """
    cx, cy, cz = THUMB["cmc_xyz"]
    R_opp = rot_y(-opp_deg)                              # Exact physical world-Y turret shaft
    off_w = mat3_v(R_opp, THUMB["carrier_off"])
    flex_origin = (cx + off_w[0], cy + off_w[1], cz + off_w[2])
    R_carrier = mat3_mul(
        R_opp,
        mat3_mul(
            rot_x(-THUMB["pitch_deg"]),
            mat3_mul(rot_z(THUMB["abduct_deg"]), rot_y(THUMB["pronation_deg"])),
        ),
    )

    # Flexion in carrier frame (distal = -Y_loc, palmar = +Z_loc, coupled IP = ip_ratio * MCP)
    a1 = math.radians(flex_deg)
    a2 = math.radians(flex_deg * (1.0 + THUMB["ip_ratio"]))
    v_tip = (
        0.0,
        -(THUMB["l_prox"] * math.cos(a1) + THUMB["l_dist"] * math.cos(a2)),
        +(THUMB["l_prox"] * math.sin(a1) + THUMB["l_dist"] * math.sin(a2)),
    )
    dv_tip = mat3_v(R_carrier, v_tip)
    tip_xyz = (flex_origin[0] + dv_tip[0], flex_origin[1] + dv_tip[1], flex_origin[2] + dv_tip[2])

    # Thumb palmar pad center (5.0 mm proximal of tip apex, 4.8 mm palmar surface offset)
    v_pad = (
        0.0,
        -(THUMB["l_prox"] * math.cos(a1) + (THUMB["l_dist"] - 5.0) * math.cos(a2)) + 4.8 * math.sin(a2),
        +(THUMB["l_prox"] * math.sin(a1) + (THUMB["l_dist"] - 5.0) * math.sin(a2)) + 4.8 * math.cos(a2),
    )
    dv_pad = mat3_v(R_carrier, v_pad)
    pad_xyz = (flex_origin[0] + dv_pad[0], flex_origin[1] + dv_pad[1], flex_origin[2] + dv_pad[2])
    pad_n = mat3_v(R_carrier, (0.0, math.sin(a2), math.cos(a2)))
    return flex_origin, R_carrier, tip_xyz, pad_xyz, pad_n


def verify_hand() -> bool:
    print("=== 5-Finger Layout 2A Anthropomorphic Hand Verification (v2) ===")
    all_ok = True
    for name in ("index", "middle", "ring", "pinky"):
        f = FINGERS[name]
        p = finger_4bar_params(name)
        res = solve_finger_curl(name, 90.0)
        if res is None:
            print(f"  {name:6s}: FAIL (4-bar lock)")
            all_ok = False
            continue
        pip, dip, mu_min, _, _, _ = res
        stroke = R_DRUM_MM * math.radians(90.0)
        ok_f = (mu_min >= 40.0) and (stroke <= MAX_SPOOL_STROKE_MM)
        all_ok &= ok_f
        print(
            f"  {name:6s} ({f['l1']:.1f}/{f['l2']:.1f}/{f['l3']:.1f} mm, W={f['w']:.1f}): "
            f"L1={p['l_bar1']:.2f}, L2={p['l_bar2']:.2f}, B=({p['cad_b_y']:+.2f},{p['cad_b_z']:+.2f}), "
            f"D=({p['cad_d_y']:+.2f},{p['cad_d_z']:+.2f}) | @90 -> PIP={pip:.1f}, DIP={dip:.1f}, "
            f"mu_min={mu_min:.1f} deg, stroke={stroke:.1f} mm -> {'PASS' if ok_f else 'FAIL'}"
        )

    # Verify non-degenerate thumb opposition sweep at 0 deg flexion
    _, _, t0, _, _ = thumb_kinematics(0.0, 0.0)
    _, _, t95, _, _ = thumb_kinematics(95.0, 0.0)
    opp_arc = math.sqrt(sum((a - b) ** 2 for a, b in zip(t0, t95)))
    ok_arc = opp_arc >= 40.0
    all_ok &= ok_arc
    print(f"  Thumb CMC 0->95 deg opposition sweep (@0 flex): {opp_arc:.1f} mm 3D arc -> {'PASS' if ok_arc else 'FAIL'}")

    # Verify 3D pad-to-pad precision pinch (gap <= 2.5 mm AND opposing pad normals dot < -0.35)
    for target in ("index", "middle"):
        best = (999.0, 0, 0, 0, 0.0)
        for mcp in range(30, 86, 2):
            r = solve_finger_curl(target, mcp)
            if r is None:
                continue
            _, _, _, _, fpad, fn = r
            for opp in range(20, 96, 2):
                for tflex in range(5, 76, 2):
                    _, _, _, tpad, tn = thumb_kinematics(opp, tflex)
                    ndot = sum(a * b for a, b in zip(fn, tn))
                    if ndot > -0.35:
                        continue
                    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(fpad, tpad)))
                    if dist < best[0]:
                        best = (dist, mcp, opp, tflex, ndot)
        ok_p = best[0] <= 2.5
        all_ok &= ok_p
        print(
            f"  Pinch thumb <-> {target:6s}: pad gap = {best[0]:.2f} mm (n·n = {best[4]:+.2f}) "
            f"@ ({target}={best[1]} deg, opp={best[2]} deg, tflex={best[3]} deg) -> {'PASS' if ok_p else 'FAIL'}"
        )

    print(f"  OVERALL 5-FINGER HAND KINEMATIC GATE: {'PASS' if all_ok else 'FAIL'}")
    return all_ok


if __name__ == "__main__":
    sys.exit(0 if verify_hand() else 1)

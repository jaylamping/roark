"""5-Finger Layout 2A Anthropomorphic Hand Kinematics & Pinch-Opposition Verifier (v7 North Star, Torso Frame, mm).

Compact concentric-drum double-4-bar linkage (r ~ 3.7-3.8 mm, twin 1.0 mm stainless links in side tunnels)
across all 4 fingers matching cad/hand/hand_requirements.md:
  - Index  (78 mm: 38.0 / 22.0 / 18.0 mm, X = X0 + 27.75, Y_MCP = -139.0, W = 14.4 mm)
  - Middle (86 mm: 42.0 / 25.0 / 19.0 mm, X = X0 +  9.25, Y_MCP = -142.0, W = 15.0 mm)
  - Ring   (80 mm: 39.0 / 23.0 / 18.0 mm, X = X0 -  9.25, Y_MCP = -139.0, W = 14.4 mm)
  - Pinky  (64 mm: 30.0 / 18.0 / 16.0 mm, X = X0 - 27.75, Y_MCP = -133.0, W = 13.2 mm)
Plus the 2-DOF opposable Thumb (62 mm: 34.0 mm proximal + 28.0 mm distal):
  - Integrated radial thenar pod: cmc_xyz = (X0 + 33.0, -86.0, +3.0), world-Y opposition axis (0..95 deg)
    fully enclosed within the 19.0 mm pebble palm silhouette.
  - Moving CMC carrier rigidly mounted to turret shaft: flexion hinge at carrier_off = (+9.0, -13.0, +2.0) in turret
    frame, with exact 3D flexion bore aligned to R_local = Rx(-40 deg) * Ry(+60 deg) (0.000 deg axis discrepancy).

Verifies:
  1. Every finger reaches 0..90 deg MCP curl with transmission angle mu_min >= 40 deg.
  2. 3D thumb-to-index & thumb-to-middle pad-to-pad precision pinch (gap <= 2.5 mm, opposing pad normals).
  3. Tendon stroke (R_drum = 5.0 mm) fits inside HLS3606M spool travel (<= 23.5 mm).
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

# Finger definitions matching cad/hand/hand_requirements.md segment splits (18.5 mm MCP pitch, sculpted longer tips)
FINGERS = {
    "index":  dict(x=X0 + 27.75, y_mcp=-139.0, z=0.0, w=14.4, l1=38.0, l2=22.0, l3=21.0,
                   r_mcp=6.3, r_pip=6.3, r_dip=6.0, r_tip=4.2, scale=1.000, part_tag="78"),
    "middle": dict(x=X0 +  9.25, y_mcp=-142.0, z=0.0, w=15.0, l1=42.0, l2=25.0, l3=22.0,
                   r_mcp=6.5, r_pip=6.3, r_dip=6.0, r_tip=4.3, scale=1.103, part_tag="86"),
    "ring":   dict(x=X0 -  9.25, y_mcp=-139.0, z=0.0, w=14.4, l1=39.0, l2=23.0, l3=21.0,
                   r_mcp=6.3, r_pip=6.3, r_dip=6.0, r_tip=4.2, scale=1.026, part_tag="80"),
    "pinky":  dict(x=X0 - 27.75, y_mcp=-133.0, z=0.0, w=13.2, l1=30.0, l2=18.0, l3=19.0,
                   r_mcp=6.0, r_pip=6.0, r_dip=5.8, r_tip=3.9, scale=0.821, part_tag="64"),
}

# Compact absolute-radius 4-bar parameters (links run in dedicated cheek-to-tongue X planes, MR52ZZ in proximal tongue)
# Solver convention: +x = distal (-Y in CAD), +y = dorsal (-Z in CAD), -y = palmar (+Z in CAD)
BASE_A = (-1.80, -3.40)
BASE_B_R, BASE_B_ANG = 3.80, 145.0
BASE_C = (0.00, -3.50)
BASE_D_R, BASE_D_ANG = 3.70, 140.0

# 2-DOF Opposable Thumb geometry (Left Hand, integrated thenar pod inside 19 mm envelope + stout canted-bore carrier)
THUMB = dict(
    cmc_xyz=(X0 + 34.5, -86.0, 4.5),
    carrier_off=(10.0, -13.5, 1.8),  # Flexion hinge origin in turret-rotated frame
    opp_bias_deg=-28.0,              # Natural +21.5 deg radial splay at open hand (opp=0 deg)
    pitch_deg=40.0,                  # Permanent palmar pitch cant in carrier
    abduct_deg=0.0,                  # Zero secondary abduction needed
    pronation_deg=60.0,              # Permanent pad pronation in carrier so thumb pad opposes fingers
    l_prox=34.0,
    l_dist=28.0,
    w=16.0,
    r_cmc=7.0,
    r_ip=6.5,
    r_tip=4.9,
    opp_max_deg=95.0,
    flex_max_deg=80.0,
    ip_ratio=0.65,
)

R_DRUM_MM = 5.0
MAX_SPOOL_STROKE_MM = 23.5


def finger_4bar_params(name: str) -> dict:
    """Return 4-bar parameters in solver frame AND exact local CAD (Y, Z) pin coordinates."""
    f = FINGERS[name]
    ax, ay = BASE_A
    br = BASE_B_R
    bx_rel = br * math.cos(math.radians(BASE_B_ANG))
    by_rel = br * math.sin(math.radians(BASE_B_ANG))
    bx0 = f["l1"] + bx_rel
    by0 = by_rel
    l_bar1 = math.hypot(bx0 - ax, by0 - ay)

    cx, cy = BASE_C
    dr = BASE_D_R
    dx_rel = dr * math.cos(math.radians(BASE_D_ANG))
    dy_rel = dr * math.sin(math.radians(BASE_D_ANG))
    dx0 = f["l2"] + dx_rel
    dy0 = dy_rel
    l_bar2 = math.hypot(dx0 - cx, dy0 - cy)

    # Exact CAD local coordinates: Y_cad = -x_solver, Z_cad = -y_solver
    return dict(
        ax=ax, ay=ay, br=br, l_bar1=l_bar1,
        cx=cx, cy=cy, dr=dr, l_bar2=l_bar2,
        cad_a_dy=-ax, cad_a_dz=-ay,
        cad_b_y=-bx_rel, cad_b_z=-by_rel,
        cad_c_y=-f["l1"] - cx, cad_c_z=-cy,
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
    # Palmar fingertip outer pad surface (interpolated from hull2 (r_dip -> r_tip) at 55% of l3)
    pad_u = f["l1"] * math.cos(a1) + f["l2"] * math.cos(a2) + (f["l3"] * 0.55) * math.cos(a3)
    pad_p = f["l1"] * math.sin(a1) + f["l2"] * math.sin(a2) + (f["l3"] * 0.55) * math.sin(a3)
    pad_n = (0.0, math.sin(a3), math.cos(a3))
    r_pad = f["r_dip"] + 0.55 * (f["r_tip"] - f["r_dip"])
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


def thumb_carrier_local_rot():
    """Fixed carrier-frame rotation from turret frame to thumb flexion hinge frame."""
    return mat3_mul(
        rot_x(-THUMB["pitch_deg"]),
        mat3_mul(rot_z(THUMB["abduct_deg"]), rot_y(THUMB["pronation_deg"])),
    )


def thumb_flex_axis_in_carrier() -> tuple[float, float, float]:
    """Exact unit vector of the thumb flexion pin bore inside the carrier's local turret frame."""
    return mat3_v(thumb_carrier_local_rot(), (1.0, 0.0, 0.0))


def thumb_kinematics(opp_deg: float, flex_deg: float):
    """Exact 2-DOF thumb kinematics matching the physical world-Y turret + canted-bore moving carrier."""
    cx, cy, cz = THUMB["cmc_xyz"]
    R_opp = rot_y(-(opp_deg + THUMB.get("opp_bias_deg", 0.0)))
    off_w = mat3_v(R_opp, THUMB["carrier_off"])
    flex_origin = (cx + off_w[0], cy + off_w[1], cz + off_w[2])
    R_carrier = mat3_mul(R_opp, thumb_carrier_local_rot())

    a1 = math.radians(flex_deg)
    a2 = math.radians(flex_deg * (1.0 + THUMB["ip_ratio"]))
    v_tip = (
        0.0,
        -(THUMB["l_prox"] * math.cos(a1) + THUMB["l_dist"] * math.cos(a2)),
        +(THUMB["l_prox"] * math.sin(a1) + THUMB["l_dist"] * math.sin(a2)),
    )
    dv_tip = mat3_v(R_carrier, v_tip)
    tip_xyz = (flex_origin[0] + dv_tip[0], flex_origin[1] + dv_tip[1], flex_origin[2] + dv_tip[2])

    # Thumb palmar outer pad surface (matched to hull2 (r_ip -> r_tip) at Y = -16 mm)
    r_tpad = THUMB["r_ip"] + (16.0 / (THUMB["l_dist"] - THUMB["r_tip"])) * (THUMB["r_tip"] - THUMB["r_ip"])
    v_pad = (
        0.0,
        -(THUMB["l_prox"] * math.cos(a1) + 16.0 * math.cos(a2)) + r_tpad * math.sin(a2),
        +(THUMB["l_prox"] * math.sin(a1) + 16.0 * math.sin(a2)) + r_tpad * math.cos(a2),
    )
    dv_pad = mat3_v(R_carrier, v_pad)
    pad_xyz = (flex_origin[0] + dv_pad[0], flex_origin[1] + dv_pad[1], flex_origin[2] + dv_pad[2])
    pad_n = mat3_v(R_carrier, (0.0, math.sin(a2), math.cos(a2)))
    return flex_origin, R_carrier, tip_xyz, pad_xyz, pad_n


def verify_hand() -> bool:
    print("=== 5-Finger Layout 2A Anthropomorphic Hand Verification (v7 North Star) ===")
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
            f"  {name:6s} ({f['l1']:.0f}/{f['l2']:.0f}/{f['l3']:.0f} mm): "
            f"L1={p['l_bar1']:.2f}, L2={p['l_bar2']:.2f}, B=({p['cad_b_y']:+.2f},{p['cad_b_z']:+.2f}), "
            f"D=({p['cad_d_y']:+.2f},{p['cad_d_z']:+.2f}) | @90 -> PIP={pip:.1f}, DIP={dip:.1f}, "
            f"mu_min={mu_min:.1f} deg, stroke={stroke:.1f} mm -> {'PASS' if ok_f else 'FAIL'}"
        )

    # Verify non-degenerate thumb opposition sweep at 0 deg flexion (report both chord and true circular arc!)
    cx, _, cz = THUMB["cmc_xyz"]
    _, _, t0, _, _ = thumb_kinematics(0.0, 0.0)
    _, _, t95, _, _ = thumb_kinematics(95.0, 0.0)
    chord = math.sqrt(sum((a - b) ** 2 for a, b in zip(t0, t95)))
    r_tip = math.hypot(t0[0] - cx, t0[2] - cz)
    arc = r_tip * math.radians(95.0)
    ok_arc = arc >= 45.0
    all_ok &= ok_arc
    u_flex = thumb_flex_axis_in_carrier()
    print(f"  Thumb CMC 0->95 deg opposition (@0 flex): arc = {arc:.1f} mm (chord = {chord:.1f} mm), "
          f"u_flex = ({u_flex[0]:+.4f},{u_flex[1]:+.4f},{u_flex[2]:+.4f}) -> {'PASS' if ok_arc else 'FAIL'}")

    # Verify 3D pad-to-pad precision pinch (surface gap <= 2.5 mm AND opposing pad normals dot < -0.45)
    for target in ("index", "middle"):
        best = (999.0, 0, 0, 0, 0.0)
        for mcp in range(30, 82, 2):
            r = solve_finger_curl(target, mcp)
            if r is None:
                continue
            _, _, _, _, fpad, fn = r
            for opp in range(25, 96, 2):
                for tflex in range(5, 76, 2):
                    _, _, _, tpad, tn = thumb_kinematics(opp, tflex)
                    ndot = sum(a * b for a, b in zip(fn, tn))
                    if ndot > -0.45:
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

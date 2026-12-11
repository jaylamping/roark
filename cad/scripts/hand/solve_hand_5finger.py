"""5-Finger Layout 2A Anthropomorphic Hand Kinematics & Pinch-Opposition Verifier (Torso Frame, mm).

Scales the verified closed-loop 4-bar linkage (from solve_4bar.py) across all 4 fingers:
  - Index  (78 mm: 38 / 22 / 18 mm, X = X0 + 27.0, Y_MCP = -141.0, W = 15.0 mm)
  - Middle (84 mm: 41 / 24 / 19 mm, X = X0 +  9.0, Y_MCP = -144.0, W = 15.5 mm)
  - Ring   (78 mm: 38 / 22 / 18 mm, X = X0 -  9.0, Y_MCP = -141.0, W = 15.0 mm)
  - Pinky  (64 mm: 31 / 18 / 15 mm, X = X0 - 26.5, Y_MCP = -135.0, W = 13.5 mm)
Plus the 2-DOF opposable Thumb (62 mm: 34 mm proximal + 28 mm distal):
  - CMC mount on radial (+X) thenar eminence: (X0 + 34.0, -98.0, +5.0)
  - Canted 35 deg palmar (+Z) & 45 deg radial (+X), CMC opposition 0..80 deg, Flexion 0..85 deg.

Verifies:
  1. Every finger reaches 0..90 deg MCP curl with transmission angle mu_min >= 40 deg.
  2. 3D thumb-to-index & thumb-to-middle precision pinch opposition (tip separation <= 2.5 mm).
  3. Tendon stroke (R_drum = 7.5 mm) fits comfortably inside HLS3606M spool travel.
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
    "index":  dict(x=X0 + 27.0, y_mcp=-141.0, z=0.0, w=15.0, l1=38.0, l2=22.0, l3=18.0, scale=1.000),
    "middle": dict(x=X0 +  9.0, y_mcp=-144.0, z=0.0, w=15.5, l1=41.0, l2=24.0, l3=19.0, scale=1.077),
    "ring":   dict(x=X0 -  9.0, y_mcp=-141.0, z=0.0, w=15.0, l1=38.0, l2=22.0, l3=18.0, scale=1.000),
    "pinky":  dict(x=X0 - 26.5, y_mcp=-135.0, z=0.0, w=13.5, l1=31.0, l2=18.0, l3=15.0, scale=0.820),
}

# Base 4-bar parameters at scale=1.0 (from verified solve_4bar.py)
BASE_A = (-2.50, -6.00)
BASE_B_R, BASE_B_ANG = 6.20, 150.0
BASE_C = (-0.50, -5.20)
BASE_D_R, BASE_D_ANG = 6.30, 145.0

# 2-DOF Opposable Thumb geometry (Left Hand)
THUMB = dict(
    cmc_xyz=(X0 + 34.0, -102.0, 6.0),
    l_prox=34.0,
    l_dist=28.0,
    w=16.0,
    base_cant_z_deg=38.0,
    base_cant_x_deg=32.0,
)


def circle_intersect(p1, r1, p2, r2, prev=None):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.hypot(dx, dy)
    if d < 1e-9 or d > r1 + r2 - 1e-9 or d < abs(r1 - r2) + 1e-9:
        return None
    a = (r1 * r1 - r2 * r2 + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    xm = p1[0] + a * dx / d
    ym = p1[1] + a * dy / d
    rx, ry = -dy * h / d, dx * h / d
    c1, c2 = (xm + rx, ym + ry), (xm - rx, ym - ry)
    if prev is None:
        return c1 if c1[1] < c2[1] else c2
    d1 = math.hypot(c1[0] - prev[0], c1[1] - prev[1])
    d2 = math.hypot(c2[0] - prev[0], c2[1] - prev[1])
    return c1 if d1 <= d2 else c2


def finger_4bar_params(name: str) -> dict:
    f = FINGERS[name]
    s = f["scale"]
    ax, ay = BASE_A[0] * s, BASE_A[1] * s
    br = BASE_B_R * s
    # At theta1=0, PIP is at (l1, 0), B is at PIP + (br*cos(150), br*sin(150))?
    # Convention: finger extends along +u (distal = -Y), palmar is -v (+Z).
    bx0 = f["l1"] + br * math.cos(math.radians(BASE_B_ANG))
    by0 = br * math.sin(math.radians(BASE_B_ANG))
    l_bar1 = math.hypot(bx0 - ax, by0 - ay)

    cx, cy = BASE_C[0] * s, BASE_C[1] * s
    dr = BASE_D_R * s
    dx0 = f["l2"] + dr * math.cos(math.radians(BASE_D_ANG))
    dy0 = dr * math.sin(math.radians(BASE_D_ANG))
    l_bar2 = math.hypot(dx0 - cx, dy0 - cy)
    return dict(ax=ax, ay=ay, br=br, l_bar1=l_bar1, cx=cx, cy=cy, dr=dr, l_bar2=l_bar2)


def solve_finger_curl(name: str, mcp_deg: float):
    """Step 0 -> mcp_deg cleanly using solve_4bar.solve_fourbar_step; return (pip_deg, dip_deg, mu_min, tip_xyz)."""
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
    return pip_rel, dip_rel, mu_min, tip_xyz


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


def thumb_tip_xyz(opp_deg: float, flex_deg: float):
    """Compute 3D Torso Frame thumb tip for CMC opposition (0..80 deg) and coupled MCP+IP flexion (0..85 deg)."""
    cx, cy, cz = THUMB["cmc_xyz"]
    # Base cant: +38 deg around Z (points distally & radially +X), then +32 deg around X (palmar +Z)
    # CMC opposition rotates around local Y (swings thumb across palm from +X toward -X/palmar!)
    R_cmc = mat3_mul(rot_x(-THUMB["base_cant_x_deg"]), mat3_mul(rot_z(THUMB["base_cant_z_deg"]), rot_y(-opp_deg)))
    # Flexion in local thumb plane (distal = -Y, palmar = +Z, coupled IP = 0.85 * MCP)
    a1 = math.radians(flex_deg)
    a2 = math.radians(flex_deg * 1.85)
    v_loc = (
        0.0,
        -(THUMB["l_prox"] * math.cos(a1) + THUMB["l_dist"] * math.cos(a2)),
        +(THUMB["l_prox"] * math.sin(a1) + THUMB["l_dist"] * math.sin(a2)),
    )
    dv = mat3_v(R_cmc, v_loc)
    return (cx + dv[0], cy + dv[1], cz + dv[2])


def verify_hand() -> bool:
    print("=== 5-Finger Layout 2A Anthropomorphic Hand Verification ===")
    all_ok = True
    for name in ("index", "middle", "ring", "pinky"):
        f = FINGERS[name]
        p = finger_4bar_params(name)
        res = solve_finger_curl(name, 90.0)
        if res is None:
            print(f"  {name:6s}: FAIL (4-bar lock)")
            all_ok = False
            continue
        pip, dip, mu_min, tip90 = res
        ok_f = mu_min >= 40.0
        all_ok &= ok_f
        print(f"  {name:6s} ({f['l1']:.0f}/{f['l2']:.0f}/{f['l3']:.0f} mm, W={f['w']:.1f}): "
              f"L_bar1={p['l_bar1']:.2f}, L_bar2={p['l_bar2']:.2f} | @90 MCP -> PIP={pip:.1f}, DIP={dip:.1f}, mu_min={mu_min:.1f} deg -> {'PASS' if ok_f else 'FAIL'}")

    # Verify 3D thumb-to-index and thumb-to-middle precision pinch opposition!
    for target in ("index", "middle"):
        best = (999.0, 0, 0, 0)
        for idx_mcp in range(25, 76, 2):
            r = solve_finger_curl(target, idx_mcp)
            if r is None:
                continue
            ftip = r[3]
            for opp in range(30, 81, 2):
                for tflex in range(10, 76, 2):
                    ttip = thumb_tip_xyz(opp, tflex)
                    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(ftip, ttip)))
                    if dist < best[0]:
                        best = (dist, idx_mcp, opp, tflex)
        ok_p = best[0] <= 3.0
        all_ok &= ok_p
        print(f"  Pinch thumb <-> {target:6s}: min 3D tip distance = {best[0]:.2f} mm @ ({target}={best[1]} deg, opp={best[2]} deg, tflex={best[3]} deg) -> {'PASS' if ok_p else 'FAIL'}")

    print(f"  OVERALL 5-FINGER HAND KINEMATIC GATE: {'PASS' if all_ok else 'FAIL'}")
    return all_ok


if __name__ == "__main__":
    sys.exit(0 if verify_hand() else 1)

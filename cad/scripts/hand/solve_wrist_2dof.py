"""2-DOF Parallel Differential Hollow-U-Joint Wrist Inverse Kinematics & Torque Verifier.

Coordinate frame (local wrist frame, origin at U-joint center Y_UJ = -28.0 mm in Torso Frame):
  +X = outboard (left), +Y = up (toward elbow), +Z = palmar/forward.
  U-joint center = (0, 0, 0).
  Pitch (alpha, rad): rotation around +X (flexion/extension, target +-55 deg).
  Deviation/Roll (beta, rad): rotation around rotated +Z (radial/ulnar, target +-28 deg).

Actuators (2x Feetech HLS3915M in lower P1 forearm bay):
  Left/Right servo crank pivots at S_L = (-SX, SY, SZ) and S_R = (+SX, SY, SZ).
  Cranks of length R_CRANK sweep in Y-Z planes (X = +-SX):
    C(theta) = (+-SX, SY + R_CRANK * sin(theta), SZ + R_CRANK * cos(theta))
  Palm yoke ball-joint ears at P_0L = (-PX, PY, PZ) and P_0R = (+PX, PY, PZ) in palm frame.
  Rigid M3 ball-link pushrods of length L_ROD connect C_L -> P_L and C_R -> P_R.
"""
import math


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def rot_z(b):
    c, s = math.cos(b), math.sin(b)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def matmul_v(R, v):
    return (
        R[0][0] * v[0] + R[0][1] * v[1] + R[0][2] * v[2],
        R[1][0] * v[0] + R[1][1] * v[1] + R[1][2] * v[2],
        R[2][0] * v[0] + R[2][1] * v[1] + R[2][2] * v[2],
    )


def solve_crank_angle(sx, sy, sz, r_crank, l_rod, px, py, pz):
    """Solve crank angle theta (in Y-Z plane, 0 = +Z) such that |C(theta) - P| == l_rod."""
    dx = px - sx
    dy = py - sy
    dz = pz - sz
    # (dy - r*sin(t))^2 + (dz - r*cos(t))^2 + dx^2 = l_rod^2
    # => 2*r*(dy*sin(t) + dz*cos(t)) = dx^2 + dy^2 + dz^2 + r^2 - l_rod^2
    rhs = (dx * dx + dy * dy + dz * dz + r_crank * r_crank - l_rod * l_rod) / (2.0 * r_crank)
    amp = math.hypot(dy, dz)
    if amp < 1e-9 or abs(rhs) > amp - 1e-9:
        return None
    phi = math.atan2(dy, dz)
    delta = math.acos(max(-1.0, min(1.0, rhs / amp)))
    # Two branches: phi + delta and phi - delta; pick the one closest to 0 deg (+Z horizontal crank!)
    cands = [phi + delta, phi - delta]
    best = None
    for t in cands:
        while t > math.pi:
            t -= 2 * math.pi
        while t < -math.pi:
            t += 2 * math.pi
        if best is None or abs(t) < abs(best):
            best = t

    # Compute transmission angle between crank tangent (-sin(t) j + cos(t) k)? Wait:
    # C = (sx, sy + r*sin(t), sz + r*cos(t)) -> dC/dt = (0, r*cos(t), -r*sin(t))
    cy = sy + r_crank * math.sin(best)
    cz = sz + r_crank * math.cos(best)
    rx, ry, rz = px - sx, py - cy, pz - cz
    rlen = math.sqrt(rx * rx + ry * ry + rz * rz)
    tx, ty, tz = 0.0, math.cos(best), -math.sin(best)
    # Alignment of rod with crank tangent = |cos(angle between tangent and rod)| = sin(transmission_angle_to_crank)
    proj = abs(rx * tx + ry * ty + rz * tz) / rlen
    mu_deg = math.degrees(math.asin(max(0.0, min(1.0, proj))))
    return math.degrees(best), mu_deg


def verify_wrist(sx=18.0, sy=34.0, sz=0.0, r_crank=16.0, px=12.0, py=2.0, pz=12.0):
    # Neutral rod length at pitch=0, roll=0 with crank horizontal at theta=0 -> C0 = (sx, sy, sz + r_crank)
    l_rod = math.sqrt((px - sx) ** 2 + (py - sy) ** 2 + (pz - (sz + r_crank)) ** 2)
    print(f"=== 2-DOF Parallel Hollow-U-Joint Wrist Verification ===")
    print(f"  Servo pivots S = (+-{sx}, {sy}, {sz}) mm, R_crank = {r_crank} mm")
    print(f"  Palm ears    P = (+-{px}, {py}, {pz}) mm (rel to U-joint center)")
    print(f"  Neutral M3 ball-link pushrod length L_ROD = {l_rod:.2f} mm")

    min_mu = 999.0
    max_servo = 0.0
    failures = 0
    total = 0

    for pitch_deg in range(-55, 56, 5):
        for roll_deg in range(-28, 29, 4):
            total += 1
            Ra = rot_x(math.radians(pitch_deg))
            Rb = rot_z(math.radians(roll_deg))
            pL = matmul_v(Ra, matmul_v(Rb, (-px, py, pz)))
            pR = matmul_v(Ra, matmul_v(Rb, (+px, py, pz)))
            sL = solve_crank_angle(-sx, sy, sz, r_crank, l_rod, *pL)
            sR = solve_crank_angle(+sx, sy, sz, r_crank, l_rod, *pR)
            if sL is None or sR is None:
                failures += 1
            else:
                min_mu = min(min_mu, sL[1], sR[1])
                max_servo = max(max_servo, abs(sL[0]), abs(sR[0]))

    print(f"  Grid tested: {total} poses (pitch +-55 deg x roll +-28 deg)")
    print(f"  Reachable:   {total - failures}/{total} ({100.0*(total-failures)/total:.1f}%)")
    print(f"  Max crank sweep: +-{max_servo:.1f} deg | Min transmission angle mu_min = {min_mu:.1f} deg")
    # Print key corner poses
    for p, r in [(0, 0), (55, 0), (-55, 0), (0, 28), (45, 20), (-45, -20)]:
        Ra, Rb = rot_x(math.radians(p)), rot_z(math.radians(r))
        pL = matmul_v(Ra, matmul_v(Rb, (-px, py, pz)))
        pR = matmul_v(Ra, matmul_v(Rb, (+px, py, pz)))
        sL = solve_crank_angle(-sx, sy, sz, r_crank, l_rod, *pL)
        sR = solve_crank_angle(+sx, sy, sz, r_crank, l_rod, *pR)
        print(f"    pitch={p:+3d}, roll={r:+3d} -> L={sL[0]:+5.1f} deg (mu={sL[1]:4.1f}), R={sR[0]:+5.1f} deg (mu={sR[1]:4.1f})")

    # Torque check (2x HLS3915M @ 1.39 N.m each)
    f_rod = 1.39 / (r_crank * 1e-3)  # N per rod at neutral
    t_pitch = 2.0 * f_rod * (pz * 1e-3)
    t_roll = 2.0 * f_rod * (px * 1e-3)
    print(f"  Pushrod peak force (HLS3915M 1.39 N.m): {f_rod:.1f} N/rod")
    print(f"  Combined Wrist Torque: Pitch = {t_pitch:.2f} N.m, Deviation/Roll = {t_roll:.2f} N.m")


if __name__ == "__main__":
    verify_wrist()

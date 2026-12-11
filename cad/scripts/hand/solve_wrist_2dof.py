"""2-DOF Parallel Differential Hollow-U-Joint Wrist Inverse Kinematics, Jacobian & Torque Verifier (v2).

Coordinate frame (local wrist frame, origin at U-joint center Y_UJ = -36.0 mm in Torso Frame):
  +X = outboard (left), +Y = up (toward elbow), +Z = palmar/forward.
  U-joint center = (0, 0, 0).
  Pitch (alpha, rad): rotation around +X (flexion/extension, +-55 deg working / +-60 deg max).
  Deviation (beta, rad): rotation around rotated +Z (radial/ulnar, +-28 deg working / +-30 deg max).

Hardware-derived actuator datums (2x Feetech HLS3915M-C001, 34 x 20 x 23 mm, 1.39 N.m stall):
  Both servos mount with their 23 mm output-shaft axis along +-X inside the Ø60.8 mm P1 throat:
    Left servo body:  X in [-11.5, +11.5], Y in [-9.0, +11.0], Z in [-17.0, +17.0] (torso frame)
                      shaft face at X = -11.5, Y = +1.0, Z = -8.5 -> metal 25T horn + M3 ball center:
                      S_L = (-17.0, +37.0, -8.5) mm rel to Y_UJ = -36.0
    Right servo body: X in [-11.5, +11.5], Y in [+11.5, +31.5], Z in [-17.0, +17.0] (torso frame)
                      shaft face at X = +11.5, Y = +21.5, Z = -8.5 -> metal 25T horn + M3 ball center:
                      S_R = (+17.0, +57.5, -8.5) mm rel to Y_UJ = -36.0
  Cranks of length R_CRANK = 22.0 mm sweep in Y-Z planes (X = +-17.0 mm):
    C_s(theta) = (s * S_X, S_Y_s + R_CRANK * sin(theta), S_Z + R_CRANK * cos(theta))
  Palm yoke M3 ball-link centers (studs oriented along palm +-X):
    P_0L = (-18.0, 0.0, +18.0), P_0R = (+18.0, 0.0, +18.0) mm in palm frame.
  Adjustable M3 turnbuckle ball-link pushrods (e.g., Traxxas 5347 / Igus KBRM-03, +-30 deg swivel):
    L_ROD_L = 37.31 mm, L_ROD_R = 57.69 mm.
"""
from __future__ import annotations

import math
import sys

# Locked v2 hardware constants (mm, rel to U-joint center at Y_UJ = -36.0 mm)
Y_UJ = -36.0
S_X = 17.0
S_Y_L = 37.0
S_Y_R = 57.5
S_Z = -4.0
R_CRANK = 21.0
P_X = 18.0
P_Y = 0.0
P_Z = 17.0
TAU_SERVO = 1.39  # N.m stall per HLS3915M-C001

L_ROD_L = math.sqrt(((-P_X) - (-S_X)) ** 2 + (P_Y - S_Y_L) ** 2 + (P_Z - (S_Z + R_CRANK)) ** 2)
L_ROD_R = math.sqrt(((+P_X) - (+S_X)) ** 2 + (P_Y - S_Y_R) ** 2 + (P_Z - (S_Z + R_CRANK)) ** 2)


def rot_x(a: float):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def rot_z(b: float):
    c, s = math.cos(b), math.sin(b)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def matmul_v(R, v):
    return (
        R[0][0] * v[0] + R[0][1] * v[1] + R[0][2] * v[2],
        R[1][0] * v[0] + R[1][1] * v[1] + R[1][2] * v[2],
        R[2][0] * v[0] + R[2][1] * v[1] + R[2][2] * v[2],
    )


def palm_rot(pitch_rad: float, dev_rad: float):
    Ra = rot_x(pitch_rad)
    Rb = rot_z(dev_rad)
    # R = Ra @ Rb
    return tuple(
        tuple(sum(Ra[i][k] * Rb[k][j] for k in range(3)) for j in range(3))
        for i in range(3)
    )


def solve_crank_angle(sx: float, sy: float, sz: float, r_crank: float, l_rod: float, px: float, py: float, pz: float, ref_rad: float = 0.0):
    """Solve crank angle theta (rad, 0 = +Z) such that |C(theta) - P| == l_rod, locked to branch nearest ref_rad."""
    dx, dy, dz = px - sx, py - sy, pz - sz
    rhs = (dx * dx + dy * dy + dz * dz + r_crank * r_crank - l_rod * l_rod) / (2.0 * r_crank)
    amp = math.hypot(dy, dz)
    if amp < 1e-9 or abs(rhs) >= amp - 1e-9:
        return None
    phi = math.atan2(dy, dz)
    delta = math.acos(max(-1.0, min(1.0, rhs / amp)))
    cands = [phi + delta, phi - delta]
    best = None
    best_diff = 1e9
    for t in cands:
        diff = (t - ref_rad + math.pi) % (2.0 * math.pi) - math.pi
        if abs(diff) < best_diff:
            best_diff = abs(diff)
            best = ref_rad + diff
    assert best is not None

    # Crank tangent unit vector dC/dt / r = (0, cos(t), -sin(t))
    cy = sy + r_crank * math.sin(best)
    cz = sz + r_crank * math.cos(best)
    rx, ry, rz = px - sx, py - cy, pz - cz
    rlen = math.sqrt(rx * rx + ry * ry + rz * rz)
    tx, ty, tz = 0.0, math.cos(best), -math.sin(best)
    sin_mu = abs(rx * tx + ry * ty + rz * tz) / rlen
    mu_deg = math.degrees(math.asin(max(0.0, min(1.0, sin_mu))))
    return best, mu_deg, sin_mu


def solve_pose(pitch_deg: float, dev_deg: float, ref_l: float = 0.0, ref_r: float = 0.0):
    """Return full IK, 2x2 Jacobian, virtual-work torque bounds, ball swivels, and peak rod force for one pose."""
    a, b = math.radians(pitch_deg), math.radians(dev_deg)
    Rp = palm_rot(a, b)
    pL = matmul_v(Rp, (-P_X, P_Y, P_Z))
    pR = matmul_v(Rp, (+P_X, P_Y, P_Z))
    sL = solve_crank_angle(-S_X, S_Y_L, S_Z, R_CRANK, L_ROD_L, *pL, ref_rad=ref_l)
    sR = solve_crank_angle(+S_X, S_Y_R, S_Z, R_CRANK, L_ROD_R, *pR, ref_rad=ref_r)
    if sL is None or sR is None:
        return None
    tL, muL, sin_muL = sL
    tR, muR, sin_muR = sR

    # Central finite-difference Jacobian J = d(tL, tR) / d(alpha, beta)
    eps = 1e-4
    Rp_ap, Rp_am = palm_rot(a + eps, b), palm_rot(a - eps, b)
    Rp_bp, Rp_bm = palm_rot(a, b + eps), palm_rot(a, b - eps)
    tL_ap = solve_crank_angle(-S_X, S_Y_L, S_Z, R_CRANK, L_ROD_L, *matmul_v(Rp_ap, (-P_X, P_Y, P_Z)), ref_rad=tL)
    tL_am = solve_crank_angle(-S_X, S_Y_L, S_Z, R_CRANK, L_ROD_L, *matmul_v(Rp_am, (-P_X, P_Y, P_Z)), ref_rad=tL)
    tR_ap = solve_crank_angle(+S_X, S_Y_R, S_Z, R_CRANK, L_ROD_R, *matmul_v(Rp_ap, (+P_X, P_Y, P_Z)), ref_rad=tR)
    tR_am = solve_crank_angle(+S_X, S_Y_R, S_Z, R_CRANK, L_ROD_R, *matmul_v(Rp_am, (+P_X, P_Y, P_Z)), ref_rad=tR)
    tL_bp = solve_crank_angle(-S_X, S_Y_L, S_Z, R_CRANK, L_ROD_L, *matmul_v(Rp_bp, (-P_X, P_Y, P_Z)), ref_rad=tL)
    tL_bm = solve_crank_angle(-S_X, S_Y_L, S_Z, R_CRANK, L_ROD_L, *matmul_v(Rp_bm, (-P_X, P_Y, P_Z)), ref_rad=tL)
    tR_bp = solve_crank_angle(+S_X, S_Y_R, S_Z, R_CRANK, L_ROD_R, *matmul_v(Rp_bp, (+P_X, P_Y, P_Z)), ref_rad=tR)
    tR_bm = solve_crank_angle(+S_X, S_Y_R, S_Z, R_CRANK, L_ROD_R, *matmul_v(Rp_bm, (+P_X, P_Y, P_Z)), ref_rad=tR)
    if None in (tL_ap, tL_am, tR_ap, tR_am, tL_bp, tL_bm, tR_bp, tR_bm):
        return None

    j00 = (tL_ap[0] - tL_am[0]) / (2.0 * eps)
    j01 = (tL_bp[0] - tL_bm[0]) / (2.0 * eps)
    j10 = (tR_ap[0] - tR_am[0]) / (2.0 * eps)
    j11 = (tR_bp[0] - tR_bm[0]) / (2.0 * eps)
    det = j00 * j11 - j01 * j10
    if abs(det) < 1e-9:
        return None

    # Virtual work: tau_q = J^T @ tau_s -> solve J^T @ u = [1, 0]^T and [0, 1]^T
    # J^T = [[j00, j10], [j01, j11]], inv(J^T) = (1/det) * [[j11, -j10], [-j01, j00]]
    u_p0, u_p1 = j11 / det, -j01 / det
    u_d0, u_d1 = -j10 / det, j00 / det
    tau_pitch = TAU_SERVO / max(abs(u_p0), abs(u_p1))
    tau_dev = TAU_SERVO / max(abs(u_d0), abs(u_d1))

    # Ball-stud swivel angles (crank stud along +-X, palm stud along palm +-X)
    palm_x = matmul_v(Rp, (1.0, 0.0, 0.0))
    sw_c_max = 0.0
    sw_p_max = 0.0
    for s, sy, l_rod, t, pw in ((-1.0, S_Y_L, L_ROD_L, tL, pL), (+1.0, S_Y_R, L_ROD_R, tR, pR)):
        c_pt = (s * S_X, sy + R_CRANK * math.sin(t), S_Z + R_CRANK * math.cos(t))
        u_rod = ((pw[0] - c_pt[0]) / l_rod, (pw[1] - c_pt[1]) / l_rod, (pw[2] - c_pt[2]) / l_rod)
        sw_c = math.degrees(math.asin(max(0.0, min(1.0, abs(u_rod[0])))))
        dot_px = abs(u_rod[0] * palm_x[0] + u_rod[1] * palm_x[1] + u_rod[2] * palm_x[2])
        sw_p = math.degrees(math.asin(max(0.0, min(1.0, dot_px))))
        sw_c_max = max(sw_c_max, sw_c)
        sw_p_max = max(sw_p_max, sw_p)

    f_rod = max(TAU_SERVO / (R_CRANK * 1e-3 * sin_muL), TAU_SERVO / (R_CRANK * 1e-3 * sin_muR))
    return dict(
        th_l_deg=math.degrees(tL),
        th_r_deg=math.degrees(tR),
        mu_min=min(muL, muR),
        det=det,
        tau_pitch=tau_pitch,
        tau_dev=tau_dev,
        sw_crank=sw_c_max,
        sw_palm=sw_p_max,
        f_rod_n=f_rod,
    )


def verify_wrist(pitch_lim: int = 55, dev_lim: int = 28, step: int = 1) -> bool:
    print("=== 2-DOF Parallel Hollow-U-Joint Wrist Verification (v2) ===")
    print(f"  Left  servo ball plane: S_L = ({-S_X:+.1f}, {S_Y_L:+.1f}, {S_Z:+.1f}) mm, R = {R_CRANK:.1f} mm, L_ROD_L = {L_ROD_L:.2f} mm")
    print(f"  Right servo ball plane: S_R = ({+S_X:+.1f}, {S_Y_R:+.1f}, {S_Z:+.1f}) mm, R = {R_CRANK:.1f} mm, L_ROD_R = {L_ROD_R:.2f} mm")
    print(f"  Palm ball-link centers: P_0 = (+-{P_X:.1f}, {P_Y:+.1f}, {P_Z:+.1f}) mm (studs along palm +-X)")

    r_crank_max = math.hypot(S_X + 3.5, max(abs(S_Z + R_CRANK + 4.5), abs(S_Z - 4.5)))
    print(f"  Max crank+stud radial envelope: {r_crank_max:.2f} mm (P1 throat R=30.4 mm, cartridge bore R=31.0..34.0 mm)")

    total = 0
    failures = 0
    min_det_abs = 999.0
    det_sign = None
    sign_flip = False
    min_tp = (999.0, 0, 0)
    min_td = (999.0, 0, 0)
    min_mu = 999.0
    max_sw_c = 0.0
    max_sw_p = 0.0
    max_f = 0.0
    th_l_min, th_l_max = 999.0, -999.0
    th_r_min, th_r_max = 999.0, -999.0

    for p_deg in range(-pitch_lim, pitch_lim + 1, step):
        for d_deg in range(-dev_lim, dev_lim + 1, step):
            total += 1
            res = solve_pose(p_deg, d_deg)
            if res is None:
                failures += 1
                continue
            s = 1 if res["det"] > 0 else -1
            if det_sign is None:
                det_sign = s
            elif s != det_sign:
                sign_flip = True
            min_det_abs = min(min_det_abs, abs(res["det"]))
            if res["tau_pitch"] < min_tp[0]:
                min_tp = (res["tau_pitch"], p_deg, d_deg)
            if res["tau_dev"] < min_td[0]:
                min_td = (res["tau_dev"], p_deg, d_deg)
            min_mu = min(min_mu, res["mu_min"])
            max_sw_c = max(max_sw_c, res["sw_crank"])
            max_sw_p = max(max_sw_p, res["sw_palm"])
            max_f = max(max_f, res["f_rod_n"])
            th_l_min, th_l_max = min(th_l_min, res["th_l_deg"]), max(th_l_max, res["th_l_deg"])
            th_r_min, th_r_max = min(th_r_min, res["th_r_deg"]), max(th_r_max, res["th_r_deg"])

    n0 = solve_pose(0, 0)
    assert n0 is not None
    print(f"  Grid tested ({step} deg step): {total} poses (+-{pitch_lim} deg pitch x +-{dev_lim} deg dev)")
    print(f"  Reachable:        {total - failures}/{total} ({100.0 * (total - failures) / total:.1f}%)")
    print(f"  Jacobian |det|:   min = {min_det_abs:.3f}, sign_flip = {sign_flip}")
    print(f"  Signed crank deg: L in [{th_l_min:+.1f}, {th_l_max:+.1f}], R in [{th_r_min:+.1f}, {th_r_max:+.1f}] | mu_min = {min_mu:.1f} deg")
    print(f"  Pure-axis torque: Neutral = ({n0['tau_pitch']:.2f} Pitch, {n0['tau_dev']:.2f} Dev) N.m")
    print(f"                    Worst Pitch = {min_tp[0]:.2f} N.m @ ({min_tp[1]:+d}, {min_tp[2]:+d})")
    print(f"                    Worst Dev   = {min_td[0]:.2f} N.m @ ({min_td[1]:+d}, {min_td[2]:+d})")
    print(f"  Ball-stud swivel: Crank max = {max_sw_c:.1f} deg, Palm max = {max_sw_p:.1f} deg (limit <= 30.0 deg)")
    print(f"  Peak axial rod force at servo stall: {max_f:.1f} N")

    for p, d in [(0, 0), (55, 0), (-55, 0), (0, 28), (45, 20), (-45, -20), (-55, 28)]:
        r = solve_pose(p, d)
        if r is None:
            print(f"    pitch={p:+3d}, dev={d:+3d} -> UNREACHABLE")
        else:
            print(f"    pitch={p:+3d}, dev={d:+3d} -> L={r['th_l_deg']:+5.1f} R={r['th_r_deg']:+5.1f} det={r['det']:+.2f} tp={r['tau_pitch']:.2f} td={r['tau_dev']:.2f} F={r['f_rod_n']:.0f}N")

    ok = (
        failures == 0
        and not sign_flip
        and min_det_abs >= 0.50
        and min_tp[0] >= 1.32
        and min_td[0] >= 1.32
        and max_sw_c <= 10.0
        and max_sw_p <= 30.0
        and r_crank_max <= 30.0
    )
    print(f"  OVERALL KINEMATIC GATE: {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    passed = verify_wrist()
    sys.exit(0 if passed else 1)

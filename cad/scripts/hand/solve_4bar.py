"""Closed-loop 4-bar kinematic synthesis for Linkage-Roark Index Finger (78 mm: 38 / 22 / 18 mm).

Solves and verifies BOTH coupled 4-bar loops (pure stdlib math, mm & degrees):
  Loop 1 (Palm -> Proximal -> Middle):
    Ground = Palm frame, MCP at (0, 0).
    Proximal link L1 = 38.0 mm rotates by theta1 (0..88 deg).
    Palm ground pin A = (ax, ay) (offset from MCP inside knuckle, palm side = -y).
    Middle phalanx (L2 = 22.0 mm) pivots at PIP = (L1*cos(t1), L1*sin(t1)),
    with a rigid horn pin B at polar offset (rB, phiB) in the Middle phalanx frame.
    Rigid coupler bar L_bar1 connects A to B!

  Loop 2 (Proximal -> Middle -> Distal):
    Ground = Proximal frame, PIP at (0, 0), Middle link L2 = 22.0 mm rotates by theta2 (0..96 deg).
    Proximal anchor pin C = (cx, cy) inside Proximal near PIP.
    Distal phalanx (L3 = 18.0 mm) pivots at DIP = (L2*cos(t2), L2*sin(t2)),
    with a rigid horn pin D at polar offset (rD, phiD) in the Distal phalanx frame.
    Rigid coupler bar L_bar2 connects C to D!

Sign convention:
  +x = distal (straight finger), +y = dorsal (back of hand), -y = palmar (curl direction).
  Positive flexion curls toward -y (so link angle in world = -theta1, -(theta1+theta2), -(theta1+theta2+theta3)).
"""
import math


def circle_intersect(x0, y0, r0, x1, y1, r1, pick="palmar"):
    """Exact intersection of two circles (x0,y0,r0) and (x1,y1,r1)."""
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    if d > r0 + r1 - 1e-9 or d < abs(r0 - r1) + 1e-9 or d < 1e-9:
        return None
    a = (r0 * r0 - r1 * r1 + d * d) / (2.0 * d)
    h2 = r0 * r0 - a * a
    if h2 < 0:
        return None
    h = math.sqrt(h2)
    xm = x0 + a * dx / d
    ym = y0 + a * dy / d
    rx = -dy * (h / d)
    ry = dx * (h / d)
    p1 = (xm + rx, ym + ry)
    p2 = (xm - rx, ym - ry)
    # Pick solution matching expected branch
    if pick == "palmar":
        return p1 if p1[1] < p2[1] else p2
    return p1 if p1[1] >= p2[1] else p2


def solve_fourbar_step(L_in, ax, ay, r_out, phi_out_deg, L_bar, theta_in_deg, prev_b=None):
    """Given input flexion angle theta_in_deg (>=0, curling toward -y), solve output flexion angle & transmission angle."""
    t1 = -math.radians(theta_in_deg)  # world angle of input link
    px, py = L_in * math.cos(t1), L_in * math.sin(t1)  # joint P (PIP or DIP)

    # Circle 1: centered at A=(ax,ay) radius L_bar
    # Circle 2: centered at P=(px,py) radius r_out
    dx, dy = px - ax, py - ay
    d = math.hypot(dx, dy)
    if d > L_bar + r_out - 1e-6 or d < abs(L_bar - r_out) + 1e-6:
        return None
    a = (L_bar * L_bar - r_out * r_out + d * d) / (2.0 * d)
    h = math.sqrt(max(0.0, L_bar * L_bar - a * a))
    xm, ym = ax + a * dx / d, ay + a * dy / d
    rx, ry = -dy * (h / d), dx * (h / d)
    cands = [(xm + rx, ym + ry), (xm - rx, ym - ry)]
    if prev_b is not None:
        bx, by = min(cands, key=lambda p: math.hypot(p[0] - prev_b[0], p[1] - prev_b[1]))
    else:
        # At theta_in = 0, pick horn point matching expected phi_out_deg
        t_exp = math.radians(phi_out_deg)
        ex, ey = px + r_out * math.cos(t_exp), py + r_out * math.sin(t_exp)
        bx, by = min(cands, key=lambda p: math.hypot(p[0] - ex, p[1] - ey))

    # Transmission angle mu between coupler (B - A) and output crank (B - P)
    ux, uy = bx - ax, by - ay
    vx, vy = bx - px, by - py
    cos_mu = (ux * vx + uy * vy) / (math.hypot(ux, uy) * math.hypot(vx, vy))
    mu_deg = math.degrees(math.acos(max(-1.0, min(1.0, cos_mu))))
    mu_eff = min(mu_deg, 180.0 - mu_deg)

    # World angle of vector P -> B is (t_out_world + phi_out)
    ang_pb = math.atan2(by - py, bx - px)
    t_out_world = ang_pb - math.radians(phi_out_deg)
    # Relative flexion angle of output link relative to input link (positive = curling toward -y)
    rel_deg = -math.degrees(t_out_world - t1)
    # Normalize near [-30, 150]
    while rel_deg > 180:
        rel_deg -= 360
    while rel_deg < -180:
        rel_deg += 360

    # Distance from coupler bar AB to input link midline (check internal envelope!)
    # Perpendicular distance of A and B to line (0,0)->(px,py)
    nx, ny = -math.sin(t1), math.cos(t1)  # dorsal normal (+y at t1=0)
    d_a = ax * nx + ay * ny
    d_b = bx * nx + by * ny
    return dict(
        theta_in=theta_in_deg,
        theta_out=rel_deg,
        mu=mu_eff,
        P=(px, py),
        B=(bx, by),
        bar_min_y=min(d_a, d_b),
        bar_max_y=max(d_a, d_b),
    )


def eval_loop(L_in, ax, ay, r_out, phi_out_deg, theta_max, target_ratio):
    """Evaluate a 4-bar loop whose bar length is set so theta_out(0) == 0."""
    # At theta_in = 0: P = (L_in, 0), B0 = (L_in + r_out*cos(phi), r_out*sin(phi))
    phi = math.radians(phi_out_deg)
    b0x = L_in + r_out * math.cos(phi)
    b0y = r_out * math.sin(phi)
    L_bar = math.hypot(b0x - ax, b0y - ay)

    steps = []
    prev_b = (b0x, b0y)
    for deg in range(0, int(theta_max) + 1, 2):
        res = solve_fourbar_step(L_in, ax, ay, r_out, phi_out_deg, L_bar, deg, prev_b)
        if res is None:
            return None
        prev_b = res["B"]
        steps.append(res)

    end_out = steps[-1]["theta_out"]
    min_mu = min(s["mu"] for s in steps)
    # Check monotonicity
    diffs = [steps[i + 1]["theta_out"] - steps[i]["theta_out"] for i in range(len(steps) - 1)]
    if min(diffs) <= 0.0:
        return None
    # Check envelope: coupler bar must stay inside [-7.2, +6.5] mm of phalanx midline (14.5 mm tall finger!)
    min_y = min(s["bar_min_y"] for s in steps)
    max_y = max(s["bar_max_y"] for s in steps)
    if min_y < -7.0 or max_y > 6.5:
        return None
    # Check linearity & target ratio
    target_end = theta_max * target_ratio
    err_end = abs(end_out - target_end)
    lin_err = max(abs(s["theta_out"] - s["theta_in"] * (end_out / theta_max)) for s in steps)
    score = min_mu - 1.5 * err_end - 0.8 * lin_err
    return dict(
        score=score, L_bar=L_bar, ax=ax, ay=ay, r_out=r_out, phi_out_deg=phi_out_deg,
        end_out=end_out, min_mu=min_mu, lin_err=lin_err, min_y=min_y, max_y=max_y, steps=steps
    )


def search_loop(name, L_in, theta_max, target_ratio, r_range, a_y_range, a_x_range, phi_range):
    best = None
    for ax in a_x_range:
        for ay in a_y_range:
            if math.hypot(ax, ay) < 4.5:  # clear Ø5 mm MR52ZZ bearing at MCP/PIP!
                continue
            for r_out in r_range:
                for phi in phi_range:
                    res = eval_loop(L_in, ax, ay, r_out, phi, theta_max, target_ratio)
                    if res is not None and (best is None or res["score"] > best["score"]):
                        best = res
    print(f"\n=== {name} (L_in={L_in} mm, 0..{theta_max} deg, target ratio={target_ratio}) ===")
    if best is None:
        print("  NO VALID SOLUTION FOUND")
        return None
    print(f"  Anchor A = ({best['ax']:.2f}, {best['ay']:.2f}) mm (dist from pivot = {math.hypot(best['ax'], best['ay']):.2f} mm)")
    print(f"  Output Horn B: r = {best['r_out']:.2f} mm @ phi = {best['phi_out_deg']:.1f} deg")
    print(f"  Coupler Bar Length L_bar = {best['L_bar']:.2f} mm")
    print(f"  Output Sweep: 0.0 -> {best['end_out']:.1f} deg (max linearity dev: {best['lin_err']:.1f} deg)")
    print(f"  Min Transmission Angle mu_min = {best['min_mu']:.1f} deg (target >= 32 deg)")
    print(f"  Coupler Envelope Y rel to midline: [{best['min_y']:.2f}, {best['max_y']:.2f}] mm")
    for s in best["steps"][::11]:
        print(f"    in={s['theta_in']:4.0f} deg -> out={s['theta_out']:5.1f} deg | mu={s['mu']:4.1f} deg")
    return best


if __name__ == "__main__":
    frange = lambda a, b, step: [round(a + i * step, 3) for i in range(int(round((b - a) / step)) + 1)]
    # Loop 1: MCP -> PIP (L1 = 38.0 mm, MCP 0..88 deg, target PIP ~94 deg => ratio ~1.07)
    # Crossed 4-bar: anchor A on palmar/proximal side (-y), horn B on dorsal/palmar side -> search full range!
    b1 = search_loop(
        "LOOP 1 (MCP -> PIP)",
        L_in=38.0, theta_max=88.0, target_ratio=1.07,
        r_range=frange(5.0, 6.8, 0.3),
        a_x_range=frange(-5.0, 4.0, 0.5),
        a_y_range=frange(-6.5, 5.5, 0.5),
        phi_range=frange(-160, 160, 5),
    )
    # Loop 2: PIP -> DIP (L2 = 22.0 mm, PIP 0..94 deg, target DIP ~64 deg => ratio ~0.68)
    b2 = search_loop(
        "LOOP 2 (PIP -> DIP)",
        L_in=22.0, theta_max=94.0, target_ratio=0.68,
        r_range=frange(4.5, 6.2, 0.3),
        a_x_range=frange(-4.5, 3.5, 0.5),
        a_y_range=frange(-5.8, 5.2, 0.5),
        phi_range=frange(-160, 160, 5),
    )

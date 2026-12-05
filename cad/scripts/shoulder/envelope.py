"""Smooth outer outlines that swallow the cable ducts (Joey, 2026-11-11: nothing may stand proud of the skin).

drum_section(z): the drum's outline at Z = z, about the roll axis: the convex hull of the crown circle and every cable duct
that is active at that Z (trunk along the neck top, the down-run, the branch to the RS03 top bay), each with a small margin.
Sampled at fixed roll angles, so every loft section has matching points (no twist), and the cap reuses the same section.

bell_section(x): the pitch adaptor's outline at X = x, about the pitch axis: an egg, full on top where the trunk runs, and
held inside the drum's Z span at the sides.
"""
import math
import os

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from dims import *

N_ANG = 72
MARGIN = 0.6


def crown(z):
    zs, rs = zip(*DRUM_CROWN)
    return float(np.interp(z, zs, rs))


def _rect(c, u, w, h):
    c, u = np.array(c, float), np.array(u, float)
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    return Polygon([tuple(c + su * u * w / 2 + sv * v * h / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def bezier3(p0, p1, p2, p3, ts):
    """Evaluate 3D cubic Bezier and unit tangents at parameter array ts in [0, 1]."""
    ts = np.asarray(ts, float)[:, None]
    pts = (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * p1 + 3 * (1 - ts) * ts ** 2 * p2 + ts ** 3 * p3
    dp = 3 * (1 - ts) ** 2 * (p1 - p0) + 6 * (1 - ts) * ts * (p2 - p1) + 3 * ts ** 2 * (p3 - p2)
    return pts, dp / np.linalg.norm(dp, axis=1, keepdims=True)


def trunk_curves():
    """Rev C smooth 3D cubic Bezier centerlines (R_min >= 18.3 mm) for Power (16x8.0) and Signal (10x6.5) swept tunnels.
    Arrives strictly perpendicular to X=NECK['x0'] and Z=DRUM_Z0, >= 2.00 mm solid PETG divider everywhere, >= 6.1 mm clear of roll bore."""
    tu = np.array([TU[0], TU[1], 0.0], float)
    tu /= np.linalg.norm(tu)
    p0 = np.array([NECK['x0'], TRUNK_AY, P_OFF], float)
    p3 = np.array([TRUNK_X, TRUNK_Y, DRUM_Z0], float) + tu * P_OFF
    p1 = p0 + np.array([12.0, -3.5, 0.0])
    p2 = p3 + np.array([0.0, 0.0, 13.0])

    s0 = np.array([NECK['x0'], TRUNK_AY, S_OFF], float)
    s3 = np.array([TRUNK_X, TRUNK_Y, DRUM_Z0], float) + tu * S_OFF
    s1 = s0 + np.array([29.0, 3.0, 0.0])
    s2 = s3 + np.array([0.0, 0.0, 24.5])
    return (p0, p1, p2, p3), (s0, s1, s2, s3)


def xz_stadium_pts(c, tan, s, W, H, n=32, e=3.5, roll_end_deg=45.0):
    """Smooth G2 rounded-stadium superellipse lying strictly in the vertical plane normal to tan projected into XZ."""
    nxz = np.array([tan[0], 0.0, tan[2]], float)
    nxz /= np.linalg.norm(nxz)
    ey = np.array([0.0, 1.0, 0.0])
    eh = np.array([-nxz[2], 0.0, nxz[0]])   # at nxz=(1,0,0) -> +Z; at nxz=(0,0,-1) -> +X
    sm = s * s * (3.0 - 2.0 * s)
    ang_r = math.radians(roll_end_deg * sm)
    uw = math.cos(ang_r) * eh + math.sin(ang_r) * ey
    uh = -math.sin(ang_r) * eh + math.cos(ang_r) * ey
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    u = (W / 2.0) * np.sign(np.cos(ang)) * (np.abs(np.cos(ang)) ** (2.0 / e))
    v = (H / 2.0) * np.sign(np.sin(ang)) * (np.abs(np.sin(ang)) ** (2.0 / e))
    pts = [tuple(c + u[k] * uw + v[k] * uh) for k in range(n)]
    return pts, nxz


def ducts():
    """(polygon in XY, z_lo, z_hi) of the duct shells that must lie inside the drum outline."""
    tu = np.array(TU[:2]) / np.linalg.norm(TU[:2])
    out = []
    if DRUM_REV == 'C':
        # Only swell the drum skin around the actual active swept tube cross-sections + circular-arc branches (shaves unused front tumor!)
        out.append((_rect((TRUNK_X, TRUNK_Y), tu, SHW, SHH), DRUM_Z0, -14.0))
        # Signal curve stays active in XY up to Z=+12 (smaller footprint than full trunk)
        c_s = np.array([TRUNK_X, TRUNK_Y]) + tu * S_OFF
        out.append((_rect(c_s, tu, SW + 2 * WALL, SH + 2 * WALL), -14.0, 12.0))
        # Circular-arc branch swell over 95..138 deg at r_out=57.6 (2.4 mm skin over r_max=55.2 curved branches)
        arc_pts = [(RX + 57.6 * math.cos(math.radians(a)), RY + 57.6 * math.sin(math.radians(a))) for a in np.linspace(94.0, 138.0, 15)]
        arc_pts += [(RX + 49.0 * math.cos(math.radians(a)), RY + 49.0 * math.sin(math.radians(a))) for a in np.linspace(138.0, 94.0, 15)]
        out.append((Polygon(arc_pts), DRUM_Z0, -6.5))
        return out
    out.append((_rect((TRUNK_X, TRUNK_Y), tu, SHW, SHH), DRUM_Z0, TRUNK_B_ZTOP))
    b0, b1 = np.array([TRUNK_X, TRUNK_Y]), np.array(BRANCH_END)
    dvec = (b1 - b0) / np.linalg.norm(b1 - b0)
    a, b = b0 - dvec * (2 + WALL), b1 + dvec * (2 + WALL)
    out.append((_rect((a + b) / 2, dvec, np.linalg.norm(b - a), SHH), DRUM_Z0, -17.0 + SHW / 2))
    return out


def drum_section(z, scale=1.0):
    shapes = [Point(RX, RY).buffer(crown(z), 256)]
    for poly, z0, z1 in ducts():
        if z0 - 0.01 <= z <= z1 + 1.5:
            shapes.append(poly.buffer(MARGIN, join_style=1))
    hull = unary_union(shapes).convex_hull
    pts = []
    for k in range(N_ANG):
        t = 2 * math.pi * k / N_ANG
        far = (RX + 200 * math.cos(t), RY + 200 * math.sin(t))
        hit = LineString([(RX, RY), far]).intersection(hull.exterior)
        geoms = getattr(hit, 'geoms', [hit])
        r = max(math.hypot(g.x - RX, g.y - RY) for g in geoms if g.geom_type == 'Point')
        pts.append((RX + scale * r * math.cos(t), RY + scale * r * math.sin(t)))
    return pts


def bell_section(x, inset=0.0):
    """Egg about the pitch axis: top a_top, bottom a_bot (held clear of the fork and RS02 swing), Z half-widths front/rear."""
    b = BELL
    pts = []
    for k in range(N_ANG):
        t = 2 * math.pi * k / N_ANG              # psi from +Y toward +Z
        c, s = math.cos(t), math.sin(t)
        tt = b.get('top_taper')
        top = float(np.interp(x, [q[0] for q in tt], [q[1] for q in tt])) if tt and x > tt[0][0] else b['top']
        a = (top if c >= 0 else b['bot']) - inset
        bz = (b['front'] if s >= 0 else b['rear']) - inset
        # superellipse-ish blend so the top stays full over the trunk
        e = 2.4
        yy = a * math.copysign(abs(c) ** (2 / e), c)
        zz = bz * math.copysign(abs(s) ** (2 / e), s)
        pts.append((x, RY + yy, PZ + zz))
    return pts


def cuff_section(y, inset=0.0, n=N_ANG):
    """Cuff round the RS02 about the yaw axis: the round cuff profile (CUFF), swelled toward the back to meet the fork rear
    arm (0.5 mm static gap), so cuff and arm read as one sleeve."""
    c = CUFF
    ys = [c['y0'], c['ro_mid'][1], SEAT_Y[0] - 2.0, SEAT_Y[0] + 2.0, SEAT_Y[1]]
    rs = [c['ro_bot'], c['ro_mid'][0], c['ro_top'], c['ro_top'] + 1.0, SEAT_RO + 0.3]
    ro = float(np.interp(y, ys, rs)) - inset
    rear = (YZ - (JZ0 + 0.5)) - inset           # to Z JZ0 + 0.5 straight behind the axis
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        w = max(0.0, -math.sin(a)) ** 1.5      # wide enough at the back-inboard to take the socket-tap sector (r 49)
        r = ro + (rear - ro) * w
        pts.append((RX + r * math.cos(a), y, YZ + r * math.sin(a)))
    return pts


# fork rear arm: (Y, centre X offset from RX, half width, back depth) stations; the front is the flat joint plane Z JZ0
ARM_STATIONS = [(402.0, 0.0, 17.0, 10.3), (380.0, 0.0, 18.0, 11.8), (364.0, 0.0, 23.0, 13.0), (352.0, 0.0, 23.0, 13.0),
                (344.0, -3.0, 15.0, 12.0), (334.0, -6.0, 11.4, 11.6), (318.0, -6.0, 11.4, 11.6)]


# LEG2 mock-up (checks/B_ROLL_STOPS.md, roll stop torque path): the rear leg 2 mm wider each side and 2 mm deeper where the
# stop tooth loads it (stations Y 380 and 402); not on the real parts until Joey has seen it
# ADOPTED 2026-11-14 with the yoke (checks/FORK_FRONT_FE.md): the thin section read 0.87-0.98 on layer tension in the combined
# model and 3.2 with this. LEG2=0 builds the earlier leg
if os.environ.get('LEG2', '1') != '0':
    ARM_STATIONS = [(y_, cx_, w_ + 2.0, d_ + 2.0) if y_ >= 380.0 else (y_, cx_, w_, d_) for y_, cx_, w_, d_ in ARM_STATIONS]
if DRUM_REV == 'C':
    # Enclose Rev C 8.0 mm power channel (BACK_Z = -58.7) with >= 2.40 mm rear wall across full leg (Y 380..402)
    ARM_STATIONS = [(y_, cx_, w_ + (1.0 if y_ >= 380.0 else 0.0), d_ + (3.2 if y_ >= 380.0 else 2.0)) for y_, cx_, w_, d_ in ARM_STATIONS]


def arm_section(y, cx, w, depth, n=25, e=2.6):
    """D section: flat front on the joint plane, soft superellipse back."""
    pts = []
    for k in range(n):
        t = math.pi * k / (n - 1)                 # 0 -> pi: from +X round the back to -X
        c, s_ = math.cos(t), math.sin(t)
        x = w * math.copysign(abs(c) ** (2 / e), c)
        z = depth * abs(s_) ** (2 / e)
        pts.append((RX + cx + x, y, JZ0 - z))
    return pts


# ---- SLEEVE (back-view round 2): the cuff and the fork rear arm's lower duct are one outline about the yaw axis, split
# only at the joint plane (fork front Z >= JZ0 + 0.5, fork rear Z <= JZ0). Round at the front, one rearward swell that takes
# the 16 x 6 passage with its wall, the socket-tap arc and the joint screws; a skirt to Y 313.6 hides the yaw exit.
SLEEVE = dict(y_bot=314.5, bore_skirt=41.5, a_c=-100.0, p=1.0, top_round=4.0, round_free=(30.0, 60.0),
              ys=[314.5, 320.36, 336.0, SEAT_Y[0] - 2.0, SEAT_Y[0] + 2.0, SEAT_Y[1]] if not SHAPE_A else
                 [314.5, 320.36, 330.0, 340.0, SEAT_Y[0] + 2.0, SEAT_Y[1]],     # option a: waist at Y 330, clear of the socket pockets (r 40.5 from Y 340.9)
              ro=[43.6, 43.4, 42.9, 43.0, 43.4, 43.8] if not SHAPE_A else [43.6, 43.0, 42.1, 42.6, 43.4, 43.8],   # option a: waisted like the upper arm's neck      # no flare at the top (round 1 flared to 45.3: read as a flange)
              # the back holds the real channel boxes with their 2.4 mm wall: power Z -54.3..-48.3 (centred on RZ), signal from
              # Y 354 at X +4..+14 (round 1 took the power channel as -51.3..-45.3 and left 1.0 mm over its inboard corner)
              rb_ys=[314.5, 350.0, 354.0], rb=[66.5, 66.5, 67.0],
              x_in=48.9, shape_y=[345.0, 351.0], a_c_y=[-95.0, -100.0], p_y=[2.5, 1.0])


# SIDE CENTRE mock-up (look-options/side_centre, Joey 2026-11-12 02:58Z: "curve that rear side and make that transition not
# so abrupt"): below Y 350 the rear swell curves in toward the arm as it goes down (vertical at the top, about 34 deg from
# vertical at the bottom edge, printable upright), from r 66.5 to SC_RB_BOT. Limit: the fork rear owns the sleeve behind the
# joint plane (r 51.9 behind the axis) and keeps 2.6 mm there at the bottom edge.
SC_RB_BOT, SC_Y_TOP = 54.5, 350.0
if SIDE_CENTRE == '47':
    # r 47 version: the lower sleeve is a closed ring on the fork front (the split steps up to Y 340), so the rear can come in
    # to the channel's limit: its R 24 bend into the yaw exit plus the 2 mm skin
    SC_RB_BOT, SC_Y_TOP = (53.0 if DRUM_REV == 'C' else 48.0), 352.0
if SIDE_CENTRE:
    _rb_top = (70.5 if DRUM_REV == 'C' else 69.0) if FORK_REV == 'optC' else (68.0 if FORK_REV == 'optA' else 67.0)
    _ys = list(np.linspace(SLEEVE['y_bot'], SC_Y_TOP, 9))
    _rq = lambda y_: SC_RB_BOT + (_rb_top - 0.5 - SC_RB_BOT) * (1 - ((SC_Y_TOP - y_) / (SC_Y_TOP - SLEEVE['y_bot'])) ** 2)
    _rb = [_rq(y_) for y_ in _ys]
    if SIDE_CENTRE == '47':
        # the bottom 3.5 mm leans at most 40 deg from vertical (upright print, no support): below Y 318 a straight 0.84 slope
        _ys = [SLEEVE['y_bot'], 316.0, 318.0] + [y_ for y_ in _ys if y_ > 318.5]
        _rb = [_rq(318.0) - 0.84 * (318.0 - y_) if y_ <= 318.0 else _rq(y_) for y_ in _ys]
    SLEEVE['rb_ys'], SLEEVE['rb'] = _ys + [354.0], _rb + [_rb_top]
if FORK_REV == 'optC':
    SLEEVE['shape_y'] = [342.0, 353.0]
    SLEEVE['a_c_y'] = [-91.0, -91.0]
    SLEEVE['p_y'] = [2.2, 1.25]
elif FORK_REV == 'optA':
    SLEEVE['a_c_y'] = [-91.0, -91.0]
    SLEEVE['p_y'] = [2.2, 0.85]


def sleeve_r(a_deg, y, inset=0.0, top=0.0):
    c = SLEEVE
    ro = float(np.interp(y, c['ys'], c['ro']))
    rb = float(np.interp(y, c['rb_ys'], c['rb']))
    # the swell reaches round to the inboard side only at the socket tap (Y 353-359); lower down it is held to the 16 x 6
    # duct behind the axis, clear of the shell skin when the fork rolls inward (round 1 touched it at roll -9 to -10)
    a_c = float(np.interp(y, c['shape_y'], c['a_c_y']))
    p_ = float(np.interp(y, c['shape_y'], c['p_y']))
    da = abs(((a_deg - a_c) + 180.0) % 360.0 - 180.0)
    w = max(0.0, math.cos(math.radians(da))) ** p_
    r = ro + (rb - ro) * w
    # inboard reach held to X >= RX - x_in (smooth min): the pitch flange ring passes 2 mm off it at the -11 stop, and the
    # socket-tap arc (r 47.5, -168..-94 deg) keeps about 2 mm of skin
    ca = math.cos(math.radians(a_deg))
    if ca < -1e-3:
        cap, k = c['x_in'] / -ca, 0.4
        r = -k * math.log(math.exp(-r / k) + math.exp(-cap / k))
    r -= inset
    if top:
        f0, f1 = c['round_free']
        t = min(1.0, max(0.0, (da - f0) / (f1 - f0)))
        k_ = t * t * (3 - 2 * t)                       # rounded top edge at the front and sides, none where the arm rises
        if os.environ.get('FRONT_BLEND', FRONT_BLEND) not in ('', '0'):
            # front blend: no top round across the front, where the chin carries the cheek into the cuff
            df = abs(((a_deg - 90.0) + 180.0) % 360.0 - 180.0)
            tf = min(1.0, max(0.0, (df - 35.0) / 25.0))
            k_ *= tf * tf * (3 - 2 * tf)
        r -= top * k_
    return r


def sleeve_section(y, inset=0.0, top=0.0, n=144):
    out = []
    for k in range(n):
        a = 360.0 * k / n
        r = sleeve_r(a, y, inset, top)
        out.append((RX + r * math.cos(math.radians(a)), y, YZ + r * math.sin(math.radians(a))))
    return out


def sleeve_clip(y, side, inset=0.0, top=0.0, n=720, zc=None):
    """Open curve of the outline on one side of the joint plane plus its two end points on the plane:
    side 'front' keeps Z >= JZ0 + 0.5, 'rear' keeps Z <= JZ0. Returns (curve pts, start, end) ordered so the closing
    line runs end -> start along the plane."""
    if zc is None:
        zc = JZ0 + 0.5 if side == 'front' else JZ0
    keep = (lambda z: z >= zc) if side == 'front' else (lambda z: z <= zc)
    pts = sleeve_section(y, inset, top, n)
    m = len(pts)
    flags = [keep(p[2]) for p in pts]
    # start at the first kept point after a dropped one
    i0 = next(i for i in range(m) if flags[i] and not flags[i - 1])
    seq = []
    i = i0
    while flags[i % m]:
        seq.append(pts[i % m])
        i += 1
    # exact crossings on the plane
    def cross(pa, pb):
        t = (zc - pa[2]) / (pb[2] - pa[2])
        return (pa[0] + t * (pb[0] - pa[0]), y, zc)
    a = cross(pts[(i0 - 1) % m], pts[i0 % m])
    b = cross(pts[(i - 1) % m], pts[i % m])
    # thin the curve to about 40 points
    step = max(1, len(seq) // 40)
    seq = [a] + seq[1:-1:step] + [b]
    return seq

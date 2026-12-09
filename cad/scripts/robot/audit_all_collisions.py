"""Comprehensive 3D mesh-to-mesh surface collision audit across ALL saved Stage 1 robot STLs.

Audits every STL pair across ALL 16 full-robot categories:
  1.   Outer Shell <-> Torso Structure
  2.   Outer Shell <-> Outer Shell (all 10 panels including 2-piece split shoulder collars & neck cap)
  3.   Outer Shell <-> Electronics
  4.   Outer Shell <-> 3D Wire Harnesses
  5.   Outer Shell <-> PR #109 North Star Left Arm (21 exported printed STLs; vendor motors/bearings are STEP-only)
  6.   Torso Structure <-> Electronics (separating flush 0.00 mm PCB seats from real penetrations)
  7.   Torso Structure <-> 3D Wire Harnesses
  8.   3D Wire Harnesses <-> 3D Wire Harnesses (cross-subsystem)
  9.   Torso Structure <-> PR #109 North Star Left Arm
  10.  Torso Structure <-> Torso Structure (all printed & CNC frame parts + L/R rotor spacers)
  11.  Electronics <-> Electronics (all 14 boards, heatsinks, sensors, switches, inline fuses & QDs)
  12.  Electronics <-> 3D Wire Harnesses (per-pair scoped <= 8.5 mm terminal-mating port spheres)
  13a. Outer Shell <-> Mirrored Right Arm fit-check proxy (`cad/exports/shoulder/shoulder_arm_right.STL`)
  13b. Torso Structure <-> Mirrored Right Arm fit-check proxy
  14a. 3D Wire Harnesses <-> PR #109 Left Arm
  14b. 3D Wire Harnesses <-> Mirrored Right Arm fit-check proxy
  14c. Electronics <-> PR #109 Left Arm
  14d. Electronics <-> Mirrored Right Arm fit-check proxy
  15.  PR #109 Left Arm <-> Mirrored Right Arm fit-check proxy

Uses dual-axis exact vectorized ray-parity containment PLUS point-to-surface penetration depth AND
exact segment-vs-triangle interior face-crossing detection (catching perpendicular crossing solids even
when no triangle centroid lies inside the overlap) so flush tangent mounting planes (<= 0.15 mm) are
classified as FLUSH_MATE while any real solid overlap (> 0.15 mm) fails loudly with exact penetration
depth and 3D witness coordinates.

Run directly:
  PYTHONDONTWRITEBYTECODE=1 /Users/joseph/code/cad-daddy/.venv/bin/python cad/scripts/robot/audit_all_collisions.py
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
CAD = REPO / 'cad'
WIP = CAD / '_wip' / 'robot_asm'

sys.path.insert(0, str(SCRIPT_DIR))
import arm_manifest as AM
import harness_spec as HS

PENETRATION_THRESH_MM = 0.15
PORT_EXCLUSION_R_MM = 8.5  # Terminal-mating sphere radius around declared harness_spec.PORTS

# Retired v9 files excluded if not yet removed during cleanup
RETIRED_STEMS = {
    'torso_cf_tubes',
    'shell_pitch_collar_left',
    'shell_pitch_collar_right',
}


def load_stl_tris(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from('<I', data, 80)[0]
    rec = np.frombuffer(
        data,
        dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]),
        count=n,
        offset=84,
    )
    return rec['v'].astype(np.float64)


def xform(tris, M):
    if M is None:
        return tris
    s = tris.shape
    return (tris.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).reshape(s)


def _ray_inside(pts, tris, axis=0):
    u = (axis + 1) % 3
    v = (axis + 2) % 3
    p_u, p_v, p_a = pts[:, u], pts[:, v], pts[:, axis]

    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    u_min = np.minimum(np.minimum(v0[:, u], v1[:, u]), v2[:, u])
    u_max = np.maximum(np.maximum(v0[:, u], v1[:, u]), v2[:, u])
    v_min = np.minimum(np.minimum(v0[:, v], v1[:, v]), v2[:, v])
    v_max = np.maximum(np.maximum(v0[:, v], v1[:, v]), v2[:, v])
    a_max = np.maximum(np.maximum(v0[:, axis], v1[:, axis]), v2[:, axis])

    keep = (
        (u_max >= p_u.min()) & (u_min <= p_u.max())
        & (v_max >= p_v.min()) & (v_min <= p_v.max())
        & (a_max >= p_a.min())
    )
    if not keep.any():
        return np.zeros(len(pts), dtype=bool)
    v0, v1, v2 = v0[keep], v1[keep], v2[keep]
    u_min, u_max, v_min, v_max = u_min[keep], u_max[keep], v_min[keep], v_max[keep]

    pu = p_u + 1.234567e-5
    pv = p_v + 2.345678e-5
    e1u, e1v = v1[:, u] - v0[:, u], v1[:, v] - v0[:, v]
    e2u, e2v = v2[:, u] - v0[:, u], v2[:, v] - v0[:, v]
    det = e1u * e2v - e1v * e2u
    nz = np.abs(det) > 1e-12
    v0, v1, v2 = v0[nz], v1[nz], v2[nz]
    u_min, u_max, v_min, v_max = u_min[nz], u_max[nz], v_min[nz], v_max[nz]
    e1u, e1v, e2u, e2v = e1u[nz], e1v[nz], e2u[nz], e2v[nz]
    inv_det = 1.0 / det[nz]

    inside = np.zeros(len(pts), dtype=np.int32)
    CH = 256
    for i0 in range(0, len(pts), CH):
        i1 = min(len(pts), i0 + CH)
        cu, cv, ca = pu[i0:i1, None], pv[i0:i1, None], p_a[i0:i1, None]
        cand = (cu >= u_min[None, :]) & (cu <= u_max[None, :]) & (cv >= v_min[None, :]) & (cv <= v_max[None, :])
        pi, ti = np.nonzero(cand)
        if not len(pi):
            continue
        du = cu[pi, 0] - v0[ti, u]
        dv = cv[pi, 0] - v0[ti, v]
        b1 = (du * e2v[ti] - dv * e2u[ti]) * inv_det[ti]
        b2 = (e1u[ti] * dv - e1v[ti] * du) * inv_det[ti]
        hit = (b1 >= 0.0) & (b2 >= 0.0) & (b1 + b2 <= 1.0)
        if not hit.any():
            continue
        pi_h, ti_h, b1_h, b2_h = pi[hit], ti[hit], b1[hit], b2[hit]
        a_hit = (
            v0[ti_h, axis]
            + b1_h * (v1[ti_h, axis] - v0[ti_h, axis])
            + b2_h * (v2[ti_h, axis] - v0[ti_h, axis])
        )
        gt = a_hit > ca[pi_h, 0]
        if gt.any():
            np.add.at(inside[i0:i1], pi_h[gt], 1)
    return (inside % 2) == 1


def _min_dist_to_tris(pts, tris):
    """Exact point-to-triangle Euclidean distance for interior witness points."""
    if len(pts) > 300:
        pts = pts[::max(1, len(pts) // 300)]
    lo, hi = pts.min(0) - 15.0, pts.max(0) + 15.0
    t_min = tris.min(axis=1)
    t_max = tris.max(axis=1)
    keep = np.all((t_max >= lo) & (t_min <= hi), axis=1)
    T = tris[keep] if keep.any() else tris
    if len(T) > 4000:
        tc = T.mean(axis=1)
        keep2 = np.all((tc >= pts.min(0) - 8.0) & (tc <= pts.max(0) + 8.0), axis=1)
        if keep2.any():
            T = T[keep2]

    v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]
    e0 = v1 - v0
    e1 = v2 - v0
    nrm = np.cross(e0, e1)
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    ok = nlen[:, 0] > 1e-12
    v0, v1, v2, e0, e1 = v0[ok], v1[ok], v2[ok], e0[ok], e1[ok]

    d00 = np.einsum('ij,ij->i', e0, e0)
    d01 = np.einsum('ij,ij->i', e0, e1)
    d11 = np.einsum('ij,ij->i', e1, e1)
    denom = d00 * d11 - d01 * d01
    inv_d = np.where(np.abs(denom) > 1e-12, 1.0 / denom, 0.0)

    best_d = 0.0
    best_pt = pts[0]
    for p in pts:
        w = p - v0
        d20 = np.einsum('ij,ij->i', w, e0)
        d21 = np.einsum('ij,ij->i', w, e1)
        u = np.clip((d11 * d20 - d01 * d21) * inv_d, 0.0, 1.0)
        v = np.clip((d00 * d21 - d01 * d20) * inv_d, 0.0, 1.0)
        s = u + v
        over = s > 1.0
        u = np.where(over, u / np.where(over, s, 1.0), u)
        v = np.where(over, v / np.where(over, s, 1.0), v)
        closest = v0 + u[:, None] * e0 + v[:, None] * e1
        md = float(np.sqrt(np.min(np.sum((p - closest) ** 2, axis=1))))
        if md > best_d:
            best_d = md
            best_pt = p
    return best_d, best_pt


def _filter_near_ports(pts, port_coords, radius):
    if port_coords is None or len(pts) == 0 or len(port_coords) == 0:
        return pts
    # Keep only points strictly OUTSIDE declared terminal-mating spheres
    d2 = np.sum((pts[:, None, :] - port_coords[None, :, :]) ** 2, axis=2)
    keep = np.all(d2 > radius ** 2, axis=1)
    return pts[keep]


def _edge_tri_crossings(tris_a, tris_b, lo, hi, exclude_ports=None, port_radius=PORT_EXCLUSION_R_MM):
    """Exact segment-vs-triangle interior piercing check across overlap AABB (catches crossing bars with 0 inside centroids)."""
    amin, amax = tris_a.min(axis=1), tris_a.max(axis=1)
    bmin, bmax = tris_b.min(axis=1), tris_b.max(axis=1)
    ta = tris_a[np.all((amax >= lo - 0.1) & (amin <= hi + 0.1), axis=1)]
    tb = tris_b[np.all((bmax >= lo - 0.1) & (bmin <= hi + 0.1), axis=1)]
    if len(ta) == 0 or len(tb) == 0:
        return 0.0, 0, None

    # Build unique undirected edges from ta
    e0 = np.stack([ta[:, 0], ta[:, 1]], axis=1)
    e1 = np.stack([ta[:, 1], ta[:, 2]], axis=1)
    e2 = np.stack([ta[:, 2], ta[:, 0]], axis=1)
    edges = np.concatenate([e0, e1, e2], axis=0)
    # Keep only edges whose AABB overlaps the overlap region
    emin = np.minimum(edges[:, 0], edges[:, 1])
    emax = np.maximum(edges[:, 0], edges[:, 1])
    keep_e = np.all((emax >= lo - 0.1) & (emin <= hi + 0.1), axis=1)
    edges = edges[keep_e]
    if len(edges) == 0:
        return 0.0, 0, None

    # Deduplicate edges at 0.01 mm quantization
    eq = np.round(edges * 100.0).astype(np.int64)
    p0q, p1q = eq[:, 0], eq[:, 1]
    swap = (p0q[:, 0] > p1q[:, 0]) | ((p0q[:, 0] == p1q[:, 0]) & (p0q[:, 1] > p1q[:, 1])) | (
        (p0q[:, 0] == p1q[:, 0]) & (p0q[:, 1] == p1q[:, 1]) & (p0q[:, 2] > p1q[:, 2])
    )
    loq = np.where(swap[:, None], p1q, p0q)
    hiq = np.where(swap[:, None], p0q, p1q)
    key = np.ascontiguousarray(np.concatenate([loq, hiq], axis=1)).view(np.dtype((np.void, 48))).ravel()
    _, uniq_idx = np.unique(key, return_index=True)
    edges = edges[uniq_idx]
    emin = np.minimum(edges[:, 0], edges[:, 1])
    emax = np.maximum(edges[:, 0], edges[:, 1])

    A = tb[:, 0]
    E1 = tb[:, 1] - A
    E2 = tb[:, 2] - A
    fn = np.cross(E1, E2)
    fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
    valid_t = fn_len[:, 0] > 1e-10
    if not np.any(valid_t):
        return 0.0, 0, None
    tb, A, E1, E2, fn = tb[valid_t], A[valid_t], E1[valid_t], E2[valid_t], fn[valid_t] / fn_len[valid_t]
    tb_min, tb_max = tb.min(axis=1), tb.max(axis=1)

    # Spatial 1D sweep-and-prune along the axis with the largest spread in tb (exact, O((E+T) log T)!)
    spans = tb_max.max(axis=0) - tb_min.min(axis=0)
    ax = int(np.argmax(spans))
    order_t = np.argsort(tb_min[:, ax])
    tb_min = tb_min[order_t]
    tb_max = tb_max[order_t]
    A, E1, E2, fn = A[order_t], E1[order_t], E2[order_t], fn[order_t]
    t_min_ax = tb_min[:, ax]
    t_max_prefix = np.maximum.accumulate(tb_max[:, ax])
    other = [k for k in range(3) if k != ax]
    ax1, ax2 = other[0], other[1]

    best_d = 0.0
    best_w = None
    hits = 0

    hi_idx = np.searchsorted(t_min_ax, emax[:, ax] + 1e-5, side='right')
    lo_idx = np.searchsorted(t_max_prefix, emin[:, ax] - 1e-5, side='left')

    for idx in range(len(edges)):
        i0, i1 = int(lo_idx[idx]), int(hi_idx[idx])
        if i0 >= i1:
            continue
        sub_min = tb_min[i0:i1]
        sub_max = tb_max[i0:i1]
        m = (
            (sub_max[:, ax] >= emin[idx, ax] - 1e-5)
            & (sub_max[:, ax1] >= emin[idx, ax1] - 1e-5)
            & (sub_min[:, ax1] <= emax[idx, ax1] + 1e-5)
            & (sub_max[:, ax2] >= emin[idx, ax2] - 1e-5)
            & (sub_min[:, ax2] <= emax[idx, ax2] + 1e-5)
        )
        if not np.any(m):
            continue
        p0, p1 = edges[idx, 0], edges[idx, 1]
        dvec = p1 - p0
        dlen = float(np.linalg.norm(dvec))
        if dlen < 1e-7:
            continue
        a, e1, e2, n = A[i0:i1][m], E1[i0:i1][m], E2[i0:i1][m], fn[i0:i1][m]
        # Skip nearly coplanar tangent edges
        cos_ang = np.abs(n @ (dvec / dlen))
        non_cop = cos_ang > 0.05
        if not np.any(non_cop):
            continue
        a, e1, e2, n = a[non_cop], e1[non_cop], e2[non_cop], n[non_cop]
        h = np.cross(dvec, e2)
        det = np.einsum('ij,ij->i', e1, h)
        ok = np.abs(det) > 1e-10
        if not np.any(ok):
            continue
        inv_det = np.zeros_like(det)
        inv_det[ok] = 1.0 / det[ok]
        s = p0 - a
        u = inv_det * np.einsum('ij,ij->i', s, h)
        q = np.cross(s, e1)
        v = inv_det * np.einsum('ij,ij->i', np.broadcast_to(dvec, q.shape), q)
        t = inv_det * np.einsum('ij,ij->i', e2, q)
        pierce = ok & (t > 0.02) & (t < 0.98) & (u > 0.01) & (v > 0.01) & (u + v < 0.99)
        if not np.any(pierce):
            continue
        ts = t[pierce]
        pts = p0[None, :] + ts[:, None] * dvec[None, :]
        if exclude_ports is not None and len(exclude_ports):
            d2 = np.sum((pts[:, None, :] - exclude_ports[None, :, :]) ** 2, axis=2)
            keep_p = np.all(d2 > port_radius ** 2, axis=1)
            if not np.any(keep_p):
                continue
            pts = pts[keep_p]
            n_p = n[pierce][keep_p]
            a_p = a[pierce][keep_p]
        else:
            n_p = n[pierce]
            a_p = a[pierce]
        # Signed distance of both edge endpoints to each pierced face plane
        d0 = np.abs(np.einsum('ij,ij->i', p0[None, :] - a_p, n_p))
        d1 = np.abs(np.einsum('ij,ij->i', p1[None, :] - a_p, n_p))
        pen = np.minimum(d0, d1)
        hi_i = int(np.argmax(pen))
        hits += int(len(pen))
        if float(pen[hi_i]) > best_d:
            best_d = float(pen[hi_i])
            best_w = pts[hi_i]

    return best_d, hits, best_w


# Map each harness_spec.PORTS prefix to the specific electronics STL stem that owns it
PORT_PREFIX_TO_ELEC = {
    'B5_':        'electronics_power_board',
    'XT90S_':     'electronics_xt90s_inlet',
    'FUSE_L_':    'electronics_understep_left',
    'XT30_L_':    'electronics_understep_left',
    'FUSE_R_':    'electronics_understep_right',
    'XT30_R_':    'electronics_understep_right',
    'W5_':        'electronics_waist_fuse',
    'BUCK12_':    'electronics_buck12',
    'BUCK5V_':    'electronics_pi_buck5v',
    'PI5_':       'electronics_pi5_nvme',
    'JETSON_':    'electronics_jetson_orin_nano',
    'CAN_':       'electronics_usb_can_stack',
    'FAN_':       'electronics_roof_fans',
    'BNO085_':    'electronics_bno085_imu',
    'HS50_':      'electronics_hs50_brakes',
    'THERM_':     'electronics_hs50_brakes',
    'ESTOP_':     'electronics_estop_reset',
    'RESET_':     'electronics_estop_reset',
}

HARNESS_STEM_TO_SUBSYSTEM = {
    'electronics_harness_power48v':    'power_48v',
    'electronics_harness_arm_power':   'arm_power',
    'electronics_harness_brake':       'brake',
    'electronics_harness_power12v':    'power_12v_5v',
    'electronics_harness_safety':      'safety',
    'electronics_harness_compute_can': 'compute_can',
}


def _port_owner(port_name):
    for pref, stem in PORT_PREFIX_TO_ELEC.items():
        if port_name.startswith(pref):
            return stem
    return None


def _scoped_ports_for_pair(g1, n1, g2, n2):
    """Return ONLY the terminal-mating port coordinates shared by this exact pair of parts."""
    if g1 == 'elec' and g2 == 'harness':
        sub = HARNESS_STEM_TO_SUBSYSTEM.get(n2)
        if sub is None:
            return None
        pts = []
        for r in HS.ROUTES:
            if r['subsystem'] != sub:
                continue
            for pname in (r['from_port'], r['to_port']):
                if _port_owner(pname) == n1:
                    pts.append(HS.PORTS[pname])
        return np.array(pts, dtype=np.float64) if pts else None
    if g1 == 'harness' and g2 == 'harness':
        s1 = HARNESS_STEM_TO_SUBSYSTEM.get(n1)
        s2 = HARNESS_STEM_TO_SUBSYSTEM.get(n2)
        p1 = {p for r in HS.ROUTES if r['subsystem'] == s1 for p in (r['from_port'], r['to_port'])}
        p2 = {p for r in HS.ROUTES if r['subsystem'] == s2 for p in (r['from_port'], r['to_port'])}
        shared = p1 & p2
        return np.array([HS.PORTS[p] for p in shared], dtype=np.float64) if shared else None
    return None


def check_pair(tris_a, tris_b, max_samples=4000, exclude_ports=None, port_radius=PORT_EXCLUSION_R_MM):
    va, vb = tris_a.reshape(-1, 3), tris_b.reshape(-1, 3)
    lo = np.maximum(va.min(0), vb.min(0))
    hi = np.minimum(va.max(0), vb.max(0))
    if np.any(hi - lo <= PENETRATION_THRESH_MM):
        return 0.0, 0, None

    c_a = tris_a.mean(axis=1)
    pts_a = c_a[np.all((c_a >= lo - 0.5) & (c_a <= hi + 0.5), axis=1)]
    if exclude_ports is not None:
        pts_a = _filter_near_ports(pts_a, exclude_ports, port_radius)
    if len(pts_a) > max_samples:
        pts_a = pts_a[::max(1, len(pts_a) // max_samples)]

    c_b = tris_b.mean(axis=1)
    pts_b = c_b[np.all((c_b >= lo - 0.5) & (c_b <= hi + 0.5), axis=1)]
    if exclude_ports is not None:
        pts_b = _filter_near_ports(pts_b, exclude_ports, port_radius)
    if len(pts_b) > max_samples:
        pts_b = pts_b[::max(1, len(pts_b) // max_samples)]

    depth = 0.0
    witness = None
    total_pts = 0

    if len(pts_a):
        in_b = _ray_inside(pts_a, tris_b, axis=0) & _ray_inside(pts_a, tris_b, axis=1)
        if in_b.any():
            hits = pts_a[in_b]
            total_pts += len(hits)
            d, w = _min_dist_to_tris(hits, tris_b)
            if d > depth:
                depth, witness = d, w

    if len(pts_b):
        in_a = _ray_inside(pts_b, tris_a, axis=0) & _ray_inside(pts_b, tris_a, axis=1)
        if in_a.any():
            hits = pts_b[in_a]
            total_pts += len(hits)
            d, w = _min_dist_to_tris(hits, tris_a)
            if d > depth:
                depth, witness = d, w

    # Always run edge-vs-triangle face-crossing check if containment found no clash > threshold
    if depth <= PENETRATION_THRESH_MM:
        for t1, t2 in ((tris_a, tris_b), (tris_b, tris_a)):
            d, hits, w = _edge_tri_crossings(t1, t2, lo, hi, exclude_ports=exclude_ports, port_radius=port_radius)
            total_pts += hits
            if d > depth:
                depth, witness = d, w

    return depth, total_pts, (witness.round(1).tolist() if witness is not None else None)


def main():
    groups = {'shell': {}, 'torso': {}, 'elec': {}, 'harness': {}, 'arm': {}, 'right_arm': {}}

    for p in sorted((CAD / 'exports' / 'shell').glob('*.STL')):
        if p.stem in RETIRED_STEMS:
            continue
        groups['shell'][p.stem] = load_stl_tris(p)

    for p in sorted((CAD / 'exports' / 'torso').glob('*.STL')):
        if 'robot_' in p.name or p.stem in RETIRED_STEMS:
            continue
        groups['torso'][p.stem] = load_stl_tris(p)
    # Include right-side 2.5 mm rotor spacer instance placed in torso_asm
    spacer_p = CAD / 'exports' / 'torso' / 'torso_rotor_spacer.STL'
    if spacer_p.exists():
        groups['torso']['torso_rotor_spacer_right'] = xform(load_stl_tris(spacer_p), AM.RIGHT_ROTOR_SPACER)

    for p in sorted((CAD / 'exports' / 'electronics').glob('*.STL')):
        if 'harness_' in p.stem:
            groups['harness'][p.stem] = load_stl_tris(p)
        else:
            groups['elec'][p.stem] = load_stl_tris(p)

    for item in AM.LEFT_ARM_PARTS:
        if item['stl_rel_path'] is None:
            continue
        groups['arm'][item['key']] = xform(load_stl_tris(CAD / item['stl_rel_path']), item['matrix_4x4'])

    right_arm_stl = CAD / 'exports' / 'shoulder' / 'shoulder_arm_right.STL'
    if not right_arm_stl.exists():
        raise FileNotFoundError(f'Missing required mirrored right-arm STL: {right_arm_stl}')
    groups['right_arm']['shoulder_arm_right'] = load_stl_tris(right_arm_stl)

    checks = [
        ('shell',     'torso',     '1.   SHELL <-> TORSO STRUCTURE',          False),
        ('shell',     'shell',     '2.   SHELL <-> SHELL',                    False),
        ('shell',     'elec',      '3.   SHELL <-> ELECTRONICS',              False),
        ('shell',     'harness',   '4.   SHELL <-> HARNESS',                  False),
        ('shell',     'arm',       '5.   SHELL <-> PR #109 LEFT ARM',         False),
        ('torso',     'elec',      '6.   TORSO <-> ELECTRONICS',              False),
        ('torso',     'harness',   '7.   TORSO <-> HARNESS',                  False),
        ('harness',   'harness',   '8.   HARNESS <-> HARNESS',                True),
        ('torso',     'arm',       '9.   TORSO <-> PR #109 LEFT ARM',         False),
        ('torso',     'torso',     '10.  TORSO <-> TORSO STRUCTURE',          False),
        ('elec',      'elec',      '11.  ELECTRONICS <-> ELECTRONICS',        False),
        ('elec',      'harness',   '12.  ELECTRONICS <-> HARNESS (non-port)', True),
        ('shell',     'right_arm', '13a. SHELL <-> MIRRORED RIGHT ARM',       False),
        ('torso',     'right_arm', '13b. TORSO <-> MIRRORED RIGHT ARM',       False),
        ('harness',   'arm',       '14a. HARNESS <-> PR #109 LEFT ARM',       False),
        ('harness',   'right_arm', '14b. HARNESS <-> MIRRORED RIGHT ARM',     False),
        ('elec',      'arm',       '14c. ELECTRONICS <-> PR #109 LEFT ARM',   False),
        ('elec',      'right_arm', '14d. ELECTRONICS <-> MIRRORED RIGHT ARM', False),
        ('arm',       'right_arm', '15.  PR #109 LEFT ARM <-> RIGHT ARM',     False),
    ]

    report = {
        'threshold_mm': PENETRATION_THRESH_MM,
        'port_exclusion_r_mm': PORT_EXCLUSION_R_MM,
        'counts': {k: len(v) for k, v in groups.items()},
        'groups': {},
        'real_clashes': [],
    }
    total_real = 0
    for g1, g2, label, use_port_excl in checks:
        print(f'=== {label} ===')
        names1, names2 = list(groups[g1].keys()), list(groups[g2].keys())
        grp_fails = []
        for i, n1 in enumerate(names1):
            start_j = i + 1 if g1 == g2 else 0
            for j in range(start_j, len(names2)):
                n2 = names2[j]
                excl = _scoped_ports_for_pair(g1, n1, g2, n2) if use_port_excl else None
                depth, cnt, witness = check_pair(groups[g1][n1], groups[g2][n2], exclude_ports=excl)
                if depth > PENETRATION_THRESH_MM:
                    total_real += 1
                    rec = dict(group=label, a=n1, b=n2, depth_mm=round(depth, 2), pts=cnt, witness=witness)
                    grp_fails.append(rec)
                    report['real_clashes'].append(rec)
                    print(f'  FAIL [{depth:5.2f} mm, {cnt:4d} pts] {n1} <-> {n2} @ {witness}')
                elif cnt > 0:
                    print(f'  FLUSH [{depth:4.2f} mm] {n1} <-> {n2} (<= {PENETRATION_THRESH_MM} mm mate)')
        if not grp_fails:
            print('  0 real clashes (ALL PASS!)')
        report['groups'][label] = len(grp_fails)

    WIP.mkdir(parents=True, exist_ok=True)
    out = WIP / 'full_collision_audit.json'
    out.write_text(json.dumps(report, indent=2))
    print(f'\nTOTAL REAL CLASHES (> {PENETRATION_THRESH_MM} mm): {total_real}  |  Report: {out}')
    sys.exit(1 if total_real > 0 else 0)


if __name__ == '__main__':
    main()

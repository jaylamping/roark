"""Left shoulder, roll drum and fork: the printed parts as SolidWorks parts (first pass).

    python build_parts.py [drum ring cap fork_front fork_rear fork_cap hub cover bearing]   (default: all)

Every part is modelled in the torso frame (dims.py), so the assembly places each at the origin. Saves to cad/shoulder/left/
and a fine STL of each to cad/_wip/shoulder-pass1/stl/ for the checks and pictures.
"""
import inspect
import os
import math
import sys

import numpy as np

from dims import *
from swk import *
from swk import vol_com

STL = WIP / ('stl' if not LOOK else f'stl_look_{LOOK}')
STL.mkdir(parents=True, exist_ok=True)
STEPD = WIP / ('step' if not LOOK else f'step_look_{LOOK}')
STEPD.mkdir(parents=True, exist_ok=True)
NAMES = {
    'drum': 'shoulder_roll_drum_left', 'ring': 'shoulder_pitch_flange_ring_left', 'cap': 'shoulder_roll_cap_left',
    'fork_front': 'shoulder_fork_front_left', 'fork_rear': 'shoulder_fork_rear_left', 'fork_cap': 'shoulder_fork_cap_left',
    'hub': 'shoulder_hub_left', 'cover': 'shoulder_pitch_loop_cover_left', 'port_cap': 'shoulder_roll_drum_port_cap_left',
    'top_port_cap': 'shoulder_roll_drum_top_port_cap_left', 'roll_grommet': 'shoulder_roll_bore_grommet_left',
    'cover_ring': 'shoulder_roll_cover_ring_left',
}
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


# --------------------------------------------------------------------------------------------- revolve sketches by axis
def roll_rev(d, name, prof, radii=None, cut=False):
    """(r, z) profile about the roll axis."""
    pl = plane(d, 'Y', RY, 'P_Y_RY')
    with Sk(d, pl, name) as s:
        s.rpoly([(RX + r, RY, z) for r, z in prof], radii or [0] * len(prof))
        s.cline((RX, RY, -150), (RX, RY, 150))
    return revolve(d, s.feat, name, cut)


def pitch_rev(d, name, prof, radii=None, cut=False):
    """(r, x) profile about the pitch axis."""
    pl = plane(d, 'Z', PZ, 'P_Z_PZ')
    with Sk(d, pl, name) as s:
        s.rpoly([(x, RY + r, PZ) for r, x in prof], radii or [0] * len(prof))
        s.cline((0, RY, PZ), (250, RY, PZ))
    return revolve(d, s.feat, name, cut)


def yaw_rev(d, name, prof, radii=None, cut=False):
    """(r, y) profile about the yaw axis."""
    pl = plane(d, 'Z', YZ, 'P_Z_YZ')
    with Sk(d, pl, name) as s:
        s.rpoly([(RX + r, y, YZ) for r, y in prof], radii or [0] * len(prof))
        s.cline((RX, 250, YZ), (RX, 550, YZ))
    return revolve(d, s.feat, name, cut)


def zsk(d, z, name, draw):
    """Sketch on the plane Z = z; draw(s) adds the geometry."""
    with Sk(d, plane(d, 'Z', z, f'P_Z_{z:g}'.replace('.', 'p').replace('-', 'm')), name) as s:
        draw(s)
    return s.feat


def xsk(d, x, name, draw):
    with Sk(d, plane(d, 'X', x, f'P_X_{x:g}'.replace('.', 'p').replace('-', 'm')), name) as s:
        draw(s)
    return s.feat


def ysk(d, y, name, draw):
    with Sk(d, plane(d, 'Y', y, f'P_Y_{y:g}'.replace('.', 'p').replace('-', 'm')), name) as s:
        draw(s)
    return s.feat


def rpt(r, a, z):
    return roll_pt(r, a, z)


def radial_rect(c, r0, r1, a, w, z):
    """Rectangle along the radial direction a (deg) about centre c in the plane Z = z."""
    t = math.radians(a)
    u = (math.cos(t), math.sin(t), 0.0)
    v = (-math.sin(t), math.cos(t), 0.0)
    rm = (r0 + r1) / 2
    cc = (c[0] + rm * u[0], c[1] + rm * u[1], z)
    return rect_pts(cc, u, v, r1 - r0, w)


def finish_part(d, key, props=None):
    d.ForceRebuild3(False)
    try:
        hide_planes(d)
    except Exception as e_:
        log(f'  planes not hidden: {e_}')
    stamp_props(d, dict(Material='PETG', Density='1.27 g/cc', **(props or {})))
    save(d)
    export(d, STL / f'{key}.stl')
    export(d, STEPD / f'{key}.step', stl_fine=False)
    try:      # every exported STL: watertight, no non-manifold edge, no zero-area face (tools/cad/mesh_check.integrity)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'cad'))
        import mesh_check as MC
        _ok, _lines, _det = MC.integrity_file(STL / f'{key}.stl')
        if not _ok and _det['watertight'] and _det['nonmanifold'] == 0 and _det['zero_area']:
            # needle triangles (collinear T-junction slivers from tiny B-rep faces): split the neighbour, drop the needle; the
            # surface is unchanged (tools/cad/mesh_fix_needles.py)
            import mesh_fix_needles as MF
            _n, _t, _ok, _lines = MF.fix(str(STL / f'{key}.stl'))
            log(f'  needle triangles repaired: {_n} of {_t}')
        for _l in _lines:
            log('  ' + _l.strip())
    except Exception as e_:
        log(f'  integrity check not run: {e_}')
    v = vol(d)
    bb = [b for b in bodies(d)]
    log(f'== {NAMES.get(key, key)}: {len(bb)} bodies, {v:.0f} mm3, {v * PETG:.1f} g PETG', bb)
    app().CloseDoc(d.GetTitle)
    return v


# ================================================================================================================= drum
def build_drum():
    d = new_part(OUT / f"{NAMES['drum']}.SLDPRT")
    # pitch adaptor first: pad and neck, clipped to the drum's Z span before anything else exists
    pitch_rev(d, 'PAD', [(0, PAD_X[0]), (PAD_R, PAD_X[0]), (PAD_R, PAD_X[1]), (0, PAD_X[1])], [0, 1.0, 0, 0])
    n = NECK
    # SMOOTH: neck disc only (the bell below is the structure from the pad to the drum)
    pitch_rev(d, 'NECK', [(n['ri_core'], n['x0']), (BELL['bot'], n['x0']), (BELL['bot'], BELL['x'][0] + 0.5), (n['ri_core'], BELL['x'][0] + 0.5)], [0, 2.0, 0, 0])
    import envelope as EV
    bsecs = [xsk(d, x_, f'BELL_S{i}', lambda s, x_=x_: s.spline(EV.bell_section(x_))) for i, x_ in enumerate(BELL['x'])]
    loft(d, bsecs, 'BELL')
    ix = [PAD_X[1] + 0.5] + list(BELL['x'][2:])
    if DRUM_B['bell_solid']:
        log('  BELL_HOLLOW: left out (drum rev B: the bell is solid)')
    else:
        isecs = [xsk(d, x_, f'BELL_IN_S{i}', lambda s, x_=x_: s.spline(EV.bell_section(x_, BELL['wall']))) for i, x_ in enumerate(ix)]
        d.ClearSelection2(True)
        for k in isecs:
            k.Select2(True, 1)
        fcut = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
        log('  BELL_HOLLOW', fcut is not None)
        if DRUM_B['collar_r']:
            cr_ = DRUM_B['collar_r']
            pitch_rev(d, 'BELL_COLLAR', [(20.0, PAD_X[1]), (cr_, PAD_X[1]), (cr_, RX - DRUM_RI + 2.0), (20.0, RX - DRUM_RI + 2.0)])
    # (the bell's bottom is r 41: clear of the fork front's tap sector and the RS02 where they swing in at the inward stop)
    sk = zsk(d, LIP_Z1, 'CLIP_FRONT', lambda s: s.poly(rect_pts((115, RY, LIP_Z1), X, Y, 60, 100)))
    extrude(d, sk, 'CLIP_FRONT', 40, Z, cut=True)
    sk = zsk(d, DRUM_Z0 + 1, 'CLIP_REAR', lambda s: s.poly(rect_pts((115, RY, DRUM_Z0 + 1), X, Y, 60, 100)))
    extrude(d, sk, 'CLIP_REAR', 40, NZ, cut=True)
    # SMOOTH: the drum skin is a loft through sections that are the crown circle swelled (convex hull) over the cable ducts
    zst = [DRUM_Z0, -24.0, -14.0, -4.0, 4.0, 10.0, 16.0, 20.0, 27.0, 33.0, LIP_Z1] if not SHAPE_A else [z_ for z_, _ in DRUM_CROWN]
    secs = [zsk(d, z, f'DRUM_S{i}', lambda s, z=z: s.spline([(x, y, z) for x, y in EV.drum_section(z)])) for i, z in enumerate(zst)]
    loft(d, secs, 'DRUM')
    roll_rev(d, 'LIP_BORE', [(0, LIP_Z0), (LIP_RI, LIP_Z0), (LIP_RI, LIP_Z1 + 1), (0, LIP_Z1 + 1)], cut=True)
    # blend where the bell's surface comes out of the drum swell (the intersection edges outboard of X 118, above the axis)
    blend = edges_where(d, lambda p: 117.0 < p[0] < 150.0 and p[1] > RY + 20 and -27.0 < p[2] < 35.0
                        and np.hypot(p[0] - RX, p[1] - RY) > DRUM_RO - 1.5)
    def ends(e_):
        cp = e_.GetCurveParams3
        cp = cp() if inspect.ismethod(cp) else cp
        return np.array(cp.StartPoint[:3]) * 1e3, np.array(cp.EndPoint[:3]) * 1e3
    keys = [ends(e_) for e_ in blend]
    log('  BELL_BLEND edges', len(blend), [tuple(np.round((a_ + b_) / 2, 1)) for a_, b_ in keys])
    fillet(d, blend, [6.0, 4.0, 3.0, 2.0], 'BELL_BLEND')      # with the tapered top, a light blend on the shallow intersection
    # spokes for the flange ring
    sp = SPOKES

    def spokes(s):
        for k in range(sp['n']):
            a = sp['a0'] + 360 / sp['n'] * k
            t = math.radians(a)
            u = (0, math.cos(t), math.sin(t))
            v = (0, -math.sin(t), math.cos(t))
            rm = (sp['r0'] + sp['r1']) / 2
            c = pitch_pt(rm, a, sp['x0'])
            s.rpoly(rect_pts(c, u, v, sp['r1'] - sp['r0'], sp['w']), [0, 2.0, 2.0, 0])
    extrude(d, xsk(d, sp['x0'], 'SPOKES', spokes), 'SPOKES', sp['x1'] - sp['x0'], X)
    # cable trunk inside the bell and swell: Rev C replaces orthogonal 90 deg boxes with true R23+ 3D Bezier swept tunnels
    tu = np.array(TU) / np.linalg.norm(TU)
    tv = np.array([tu[1], -tu[0], 0.0])
    ax_roll = ref_axis(d, plane(d, 'X', RX, 'P_X_RX'), plane(d, 'Y', RY, 'P_Y_RY'), 'ROLL_AXIS')
    if DRUM_REV == 'C':
        ax_y = ref_axis(d, d.FeatureByName('Right Plane'), d.FeatureByName('Front Plane'), 'SWEEP_Y_AX')
        p_ctrl, s_ctrl = EV.trunk_curves()

        def sweep_trunk(ctrl, W, H, tag, cut=False):
            ts = [0.0, 0.25, 0.50, 0.75, 1.0]
            pts_c, tans_c = EV.bezier3(*ctrl, ts)
            secs_t = []
            for i_, s_val in enumerate(ts):
                c_ = pts_c[i_].copy()
                t_ = tans_c[i_]
                if cut:
                    if i_ == 0:
                        c_[0] -= 1.5
                    elif i_ == len(ts) - 1:
                        c_[2] -= 1.5
                else:
                    if i_ == 0:
                        c_[0] += 0.2
                    elif i_ == len(ts) - 1:
                        c_[2] += 0.2
                W_s = W + (0.0 if cut else 3.6 * math.sin(math.pi * s_val))
                ring_pts, nxz = EV.xz_stadium_pts(c_, t_, s_val, W_s, H, n=32, e=3.0, roll_end_deg=45.0)
                # All 5 planes use plane_axis_angle in [0.5, 89.5] deg for uniform (u, v) loft orientation (zero twist!).
                ang_ = min(89.5, max(0.5, math.degrees(math.atan2(-nxz[2], nxz[0]))))
                ar_ = math.radians(ang_)
                nxz_pl = np.array([math.cos(ar_), 0.0, -math.sin(ar_)])
                wdir_ = (math.sin(ar_), 0.0, math.cos(ar_))
                pl_a, _ = plane_axis_angle(d, ax_y, d.FeatureByName('Right Plane'), ang_, wdir_, f'PA_{tag}_{i_}')
                off_ = float(np.dot(c_, nxz_pl))
                pl_ = plane_offset_from(d, pl_a, abs(off_), tuple(nxz_pl if off_ >= 0 else -nxz_pl), f'PL_{tag}_{i_}')
                with Sk(d, pl_, f'SK_{tag}_{i_}') as sk_:
                    sk_.spline(ring_pts)
                secs_t.append(sk_.feat)
            if not cut:
                loft(d, secs_t, tag)
            else:
                v0_ = vol(d)
                d.ClearSelection2(True)
                for skf in secs_t:
                    skf.Select2(True, 1)
                f_ = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
                d.ForceRebuild3(False)
                if f_ is None or v0_ - vol(d) < 50.0:
                    # Fallback: build unmerged tool loft (proven 100% reliable on rotating planes) + Boolean subtract (15902)
                    b_before = {b.Name for b in (d.GetBodies2(0, True) or [])}
                    d.ClearSelection2(True)
                    for skf in secs_t:
                        skf.Select2(True, 1)
                    ft_ = d.FeatureManager.InsertProtrusionBlend2(False, True, False, 1.0, 0, 0, 1.0, 1.0, True, True, False, 0, 0, 0, False, False, False, 0)
                    d.ForceRebuild3(False)
                    if ft_ is None:
                        raise SystemExit(f'{tag} tool loft failed')
                    ft_.Name = tag + '_TOOL'
                    b_all = list(d.GetBodies2(0, True) or [])
                    tools_ = [b for b in b_all if b.Name not in b_before]
                    mains_ = [b for b in b_all if b.Name in b_before]
                    if not tools_ or not mains_:
                        raise SystemExit(f'{tag} combine bodies missing: mains={len(mains_)} tools={len(tools_)}')
                    main_b = max(mains_, key=lambda b: b.GetMassProperties(0)[3])
                    d.ClearSelection2(True)
                    sd1 = d.SelectionManager.CreateSelectData
                    sd1.Mark = 1
                    main_b.Select2(True, sd1)
                    for tb in tools_:
                        sd2 = d.SelectionManager.CreateSelectData
                        sd2.Mark = 2
                        tb.Select2(True, sd2)
                    f_ = d.FeatureManager.InsertCombineFeature(15902, NUL, NUL)
                    d.ForceRebuild3(False)
                    if f_ is None or v0_ - vol(d) < 50.0:
                        raise SystemExit(f'{tag} swept boolean subtract failed (dv={v0_ - vol(d):.1f})')
                f_.Name = tag
                log(f'  {tag}: cut {v0_ - vol(d):.0f} mm3')

        sweep_trunk(p_ctrl, PW + 2 * WALL, PH + 2 * WALL, 'TRUNK_P_SHELL', cut=False)
        sweep_trunk(s_ctrl, SW + 2 * WALL, SH + 2 * WALL, 'TRUNK_S_SHELL', cut=False)
    else:
        extrude(d, xsk(d, NECK['x0'], 'TRUNK_A', lambda s: s.rpoly(rect_pts((NECK['x0'], TRUNK_AY, 0.0), Z, Y, SHW, SHH), [2, 2, 2, 2])),
                'TRUNK_A', TRUNK_X + 2.0 - NECK['x0'], X, lo=-1.0)
        zb = TRUNK_B_ZTOP
        try:
            extrude(d, zsk(d, zb, 'TRUNK_B', lambda s: s.rpoly(rect_pts((TRUNK_X, TRUNK_Y, zb), tu, tv, SHW, SHH), [2, 2, 2, 2])), 'TRUNK_B', zb - DRUM_Z0, NZ, lo=-1.0)
        except SystemExit:
            log('  TRUNK_B: inside the drum outline, nothing added')
        b0, b1 = (TRUNK_X, TRUNK_Y, -17.0 + SHW / 2), (BRANCH_END[0], BRANCH_END[1], -17.0 + SHW / 2)
        bn_ = np.cross((0, 0, 1), np.subtract(b1, b0))
        try:
            extrude(d, zsk(d, b0[2], 'BRANCH', lambda s: s.rpoly(seg_rect(b0, b1, bn_, SHH, 2 + WALL, 2 + WALL), [2, 2, 2, 2])), 'BRANCH', b0[2] - DRUM_Z0, NZ, lo=-1.0)
        except SystemExit:
            log('  BRANCH: inside the drum outline, nothing added')
    # SMOOTH: hollow the swell from the rear (opens into the cap's interior), leaving 2.4 mm skin and the duct walls
    from shapely.geometry import Polygon, Point
    from shapely.ops import unary_union
    hull0 = Polygon(EV.drum_section(DRUM_Z0))
    keep = unary_union([p_.buffer(0.3) for p_, z0_, z1_ in EV.ducts()] + [Point(RX, RY).buffer(DRUM_RO + 0.5, 96)])
    q = hull0.buffer(-WALL).difference(keep)
    polys = [g for g in getattr(q, 'geoms', [q]) if g.area > 30.0]
    if polys:
        def sw_pock(s):
            for g in polys:
                s.poly([(x, y, DRUM_Z0 - 1) for x, y in list(g.simplify(0.3).exterior.coords)[:-1]])
        extrude(d, zsk(d, DRUM_Z0 - 1, 'SWELL_POCKET', sw_pock), 'SWELL_POCKET', (-SHW / 2 - 1.0) - (DRUM_Z0 - 1), Z, cut=True)
    # ---- cuts
    roll_rev(d, 'BORE', [(0, DRUM_Z0 - 1), (DRUM_RI, DRUM_Z0 - 1), (DRUM_RI, LIP_Z0), (0, LIP_Z0)], cut=True)
    extrude(d, zsk(d, DRUM_Z0, 'LUG_SLOTS', lambda s: [s.poly(radial_rect((RX, RY), 44.0, SLOT_R, th, 2 * SLOT_HALF, DRUM_Z0)) for th in LUG_ANGLES]),
            'LUG_SLOTS', LIP_Z0 - DRUM_Z0, Z, cut=True)
    extrude(d, zsk(d, LIP_Z0, 'LIP_HOLES', lambda s: [s.circle(rpt(LIP_PCD_R, a, LIP_Z0), 2.25) for a in LUG_ANGLES]), 'LIP_HOLES', 20, Z, cut=True)
    extrude(d, zsk(d, LIP_Z1 - LIP_CB_D, 'LIP_CB', lambda s: [s.circle(rpt(LIP_PCD_R, a, LIP_Z1 - LIP_CB_D), LIP_CB_R) for a in LUG_ANGLES]), 'LIP_CB', 10, Z, cut=True)
    if DRUM_B['driver_holes']:
        # six driver holes over the pad screws instead of the dia 42 bore through the drum's inboard wall (the wall between
        # bell and drum stays whole between them); the centre bore through the pad as before
        pitch_rev(d, 'PAD_BORE', [(0, 95.0), (10.75, 95.0), (10.75, PAD_X[1]), (0, PAD_X[1])], cut=True)
        extrude(d, xsk(d, PAD_X[1], 'DRIVER_HOLES', lambda s: [s.circle(pitch_pt(15.2, a, PAD_X[1]), DRUM_B['driver_holes'] / 2) for a in PAD_HOLES]),
                'DRIVER_HOLES', 131.0 - PAD_X[1], X, cut=True)
    else:
        pitch_rev(d, 'PAD_BORE', [(0, 95.0), (10.75, 95.0), (10.75, PAD_X[1]), (21.0, PAD_X[1]), (21.0, 131.0), (0, 131.0)], cut=True)
    extrude(d, xsk(d, 96.0, 'PAD_HOLES', lambda s: [s.circle(pitch_pt(15.2, a, 96.0), 2.25) for a in PAD_HOLES]), 'PAD_HOLES', 14, X, cut=True)
    if DRUM_REV == 'C':
        # 3 x Ø4 blind locating pin holes midway between PAD_HOLES (official RS03 7.0 mm blind): 7.5 mm deep (X 97..104.5 -> 4.2 mm solid backing)
        extrude(d, xsk(d, 96.0, 'PAD_PINS', lambda s: [s.circle(pitch_pt(15.2, a, 96.0), 1.9) for a in PAD_PIN_ANGLES]), 'PAD_PINS', 8.5, X, cut=True)
    if CAPFIX:
        # locating collars round the cap screw pilots, standing 2.5 mm proud of the rear face into sockets in the cap
        cf = CAP_FIX
        extrude(d, zsk(d, DRUM_Z0, 'CAP_COLLARS', lambda s: [sector(s, lambda r, a: rpt(r, a, DRUM_Z0), cf['collar_r'][0], cf['collar_r'][1],
                                                                    a_ - cf['collar_half'], a_ + cf['collar_half'], 0.8) for a_ in CAP_SCREW_ANGLES]),
                'CAP_COLLARS', cf['collar_h'], NZ, lo=-1.0)
        extrude(d, zsk(d, DRUM_Z0 - cf['collar_h'] - 0.5, 'CAP_PILOTS', lambda s: [s.circle(rpt(CAP_SCREW_R, a, DRUM_Z0 - cf['collar_h'] - 0.5), CAP_PILOT_R) for a in CAP_SCREW_ANGLES]),
                'CAP_PILOTS', 8.5 + cf['collar_h'] + 0.5, Z, cut=True)
    else:
        extrude(d, zsk(d, DRUM_Z0, 'CAP_PILOTS', lambda s: [s.circle(rpt(CAP_SCREW_R, a, DRUM_Z0), CAP_PILOT_R) for a in CAP_SCREW_ANGLES]), 'CAP_PILOTS', 8.5, Z, cut=True)
    extrude(d, xsk(d, sp['x1'], 'RING_INSERTS', lambda s: [s.circle(pitch_pt(sp['screw_r'], sp['a0'] + 72 * k, sp['x1']), 2.0) for k in range(5)]),
            'RING_INSERTS', sp['insert_depth'], NX, cut=True)
    # trunk channels
    if DRUM_REV == 'C':
        # True 3D Bezier swept smooth oval conduits (R_min >= 23.6 mm, 16x8.0 power + 10x6.5 signal, >= 2.1 mm solid PETG divider everywhere)
        sweep_trunk(p_ctrl, PW, PH, 'TRUNK_P_CH', cut=True)
        sweep_trunk(s_ctrl, SW, SH, 'TRUNK_S_CH', cut=True)

        # True circular-arc revolved branches around ROLL_AXIS (R52.5 mm curve, uniform 2.0 mm bore wall, zero chord spikes!)
        def arc_branch(nm_, r0_, r1_, z0_, z1_, a0_deg, sweep_deg):
            t0_ = math.radians(a0_deg)
            u0_ = np.array([math.cos(t0_), math.sin(t0_), 0.0])
            pl_b, _ = plane_axis_angle(d, ax_roll, d.FeatureByName('Top Plane'), a0_deg % 180, u0_, f'P_{nm_}')
            with Sk(d, pl_b, nm_) as s_:
                q_ = lambda r_, z_: (RX + u0_[0] * r_, RY + u0_[1] * r_, z_)
                s_.rpoly([q_(r0_, z0_), q_(r1_, z0_), q_(r1_, z1_), q_(r0_, z1_)], [1.5, 1.5, 1.5, 1.5])
                s_.cline((RX, RY, -80.0), (RX, RY, 40.0))
            want_ = math.radians(a0_deg + sweep_deg / 2)
            for rev in (False, True):
                v0_, m0_ = vol_com(d)
                d.ClearSelection2(True)
                s_.feat.Select2(False, 0)
                f_ = d.FeatureManager.FeatureRevolve2(True, True, False, True, rev, False, 0, 0, math.radians(sweep_deg), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
                d.ForceRebuild3(False)
                v1_, m1_ = vol_com(d)
                if f_ is not None and v0_ - v1_ > 10.0:
                    cen_ = (m0_ - m1_) / (v0_ - v1_)
                    ang_ = math.atan2(cen_[1] - RY, cen_[0] - RX)
                    if abs(((ang_ - want_ + math.pi) % (2 * math.pi)) - math.pi) < 0.35:
                        f_.Name = nm_
                        log(f'  {nm_}: cut {v0_ - v1_:.0f} mm3 centred at {math.degrees(ang_):.1f} deg (rev={rev})')
                        return f_
                if f_ is not None:
                    d.EditUndo2(1)
                    d.ForceRebuild3(False)
            raise SystemExit(f'{nm_} arc branch failed')

        arc_branch('BRANCH_P', 50.0, 55.4, DRUM_Z0 - 0.5, -16.5, 102.0, 42.0)
        arc_branch('BRANCH_S', 50.0, 55.0, -14.5, -8.5, 102.0, 36.0)
    else:
        def tch_a(s):
            s.rpoly(rect_pts((NECK['x0'] - 1, TRUNK_AY, P_OFF), Z, Y, PW, PH), [1, 1, 1, 1])
            s.rpoly(rect_pts((NECK['x0'] - 1, TRUNK_AY, S_OFF), Z, Y, SW, SH), [1, 1, 1, 1])
        extrude(d, xsk(d, NECK['x0'] - 1, 'TRUNK_A_CH', tch_a), 'TRUNK_A_CH', TRUNK_X + 1.0 - NECK['x0'] + 1, X, cut=True)

        def tch_b(s):
            c = np.array([TRUNK_X, TRUNK_Y, TRUNK_B_ZTOP - WALL])
            s.rpoly(rect_pts(c + tu * P_OFF, tu, tv, PW, PH), [1, 1, 1, 1])
            s.rpoly(rect_pts(c + tu * S_OFF, tu, tv, SW, SH), [1, 1, 1, 1])
        extrude(d, zsk(d, TRUNK_B_ZTOP - WALL, 'TRUNK_B_CH', tch_b), 'TRUNK_B_CH', TRUNK_B_ZTOP - WALL - DRUM_Z0 + 1, NZ, cut=True)
        from shapely.geometry import Polygon as _P, MultiPoint as _MP
        ax_ = TRUNK_X + 1.0
        for nm_, off_, w_, h_ in (('JUNCTION_P', P_OFF, PW, PH), ('JUNCTION_S', S_OFF, SW, SH)):
            a_pts = [(ax_ - 3.0, TRUNK_AY - h_ / 2), (ax_, TRUNK_AY - h_ / 2), (ax_, TRUNK_AY + h_ / 2), (ax_ - 3.0, TRUNK_AY + h_ / 2)]
            bc = np.array([TRUNK_X, TRUNK_Y]) + tu[:2] * off_
            b_pts = [tuple(p_[:2]) for p_ in rect_pts((bc[0], bc[1], 0), tu, tv, w_, h_)]
            hv_ = list(_MP(a_pts + b_pts).convex_hull.exterior.coords)[:-1]
            z0_, z1_ = off_ - w_ / 2, off_ + w_ / 2
            extrude(d, zsk(d, z1_, nm_, lambda s, hv_=hv_, z1_=z1_: s.poly([(x, y, z1_) for x, y in hv_])), nm_, w_, NZ, cut=True)
        bn = np.cross((0, 0, 1), np.subtract(b1, b0))
        zp, dp_b = -17.0 + P_OFF + PW / 2, PW
        zs, ds_b = -17.0 + S_OFF + SW / 2, SW
        extrude(d, zsk(d, zp, 'BRANCH_P', lambda s: s.rpoly(seg_rect((b0[0], b0[1], zp), (b1[0], b1[1], zp), bn, PH, 2, 6), [1, 1, 1, 1])),
                'BRANCH_P', dp_b, NZ, cut=True)
        extrude(d, zsk(d, zs, 'BRANCH_S', lambda s: s.rpoly(seg_rect((b0[0], b0[1], zs), (b1[0], b1[1], zs), bn, SH, 2, 6), [1, 1, 1, 1])),
                'BRANCH_S', ds_b, NZ, cut=True)
    # pockets between the lug ribs, under the skin (rib half-width 8 at r 53)
    # pockets under the crowned skin: r 54 at the ends, r 55 over the middle band where the crown is r 57
    for nm, z0_, z1_, ro_ in ((('POCKETS', POCKET_Z[0], POCKET_Z[1], SKIN_RI), ('POCKETS_MID', -13.0, 13.0, SKIN_RI + 1.0)) if not SHAPE_A else
                              (('POCKETS', POCKET_Z[0], POCKET_Z[1], SKIN_RI),)):     # option a: no deeper middle band (the waist is r 56.1)
        def pockets(s, z0_=z0_, ro_=ro_):
            for th in LUG_ANGLES:
                if abs(((th + 22.5) - TRUNK_ANG + 180) % 360 - 180) < 30:      # the bay under trunk B stays solid
                    continue
                sector(s, lambda r, a: rpt(r, a, z0_), WALL_RO, ro_, th + 9.0, th + 36.0, 0.8)
        extrude(d, zsk(d, z0_, nm, pockets), nm, z1_ - z0_, Z, cut=True, lo=-1.0)
    # window over the roll RS03 top connector bay, inside the skin (the branch channels open the skin where they pass)
    tw = TOPWIN
    # option a: the window's top corners are clipped to r 54.5 so the skin over them stays 1.6 under the r 56.1 waist
    from shapely.geometry import box as _box, Point as _Pt
    _w = _box(RX - tw['x'], RY + 40.0, RX + tw['x'], RY + 54.5).intersection(_Pt(RX, RY).buffer(54.5, 128))
    _w = _w.buffer(-2.0, join_style=1).buffer(2.0, join_style=1)
    _wp = [(x_, y_, DRUM_Z0 - 1) for x_, y_ in list(_w.simplify(0.05).exterior.coords)[:-1]]
    extrude(d, zsk(d, DRUM_Z0 - 1, 'TOP_WINDOW', lambda s: s.poly(_wp)), 'TOP_WINDOW', tw['z1'] - DRUM_Z0 + 1, Z, cut=True)
    if DRUM_B['win_round']:
        # the two edges where the window's side walls (X = RX +- 14) meet its front end wall, through the wall's thickness
        # (the ceiling itself has no end wall to round: the pocket under the skin already opens it to r 54 there)
        for sg_, nm_ in ((1.0, 'WIN_ROUND_A'), (-1.0, 'WIN_ROUND_B')):      # found afresh each time: a rebuild drops the edge objects
            wr_ = edges_where(d, lambda p: abs(p[2] - tw['z1']) < 0.05 and abs(p[0] - (RX + sg_ * tw['x'])) < 0.2 and 472.5 < p[1] < 478.0)
            fillet(d, wr_, [DRUM_B['win_round'], DRUM_B['win_round'] * 0.5], nm_)
    if TOP_PORT:
        # Rev C service hatch (F-11/I-6): rounded opening through top skin right over the roll RS03 connector bay, leaving a 3 mm rear hoop at DRUM_Z0
        tp = TOP_PORT
        zc_p = (tp['z0'] + tp['z1']) / 2
        extrude(d, ysk(d, RY + 45.0, 'TOP_PORT', lambda s: s.rpoly(rect_pts((RX, RY + 45.0, zc_p), X, Z, 2 * tp['x'], tp['z1'] - tp['z0']), [tp['r']] * 4)),
                'TOP_PORT', 30.0, Y, cut=True)
    if DRUM_B['ledge_round']:
        # the inside corner where the bore (r 48) meets the lip's rear face, on the arcs between the lug slots (the RS03's
        # body is r 46.5 there, and its lugs seat on the lip inside the slots, which are not touched)
        _r = lambda p: np.hypot(p[0] - RX, p[1] - RY)
        lg_ = edges_where(d, lambda p: abs(p[2] - LIP_Z0) < 0.02 and DRUM_RI - 4.0 < _r(p) < DRUM_RI + 0.05,      # the chord's middle lies inside r 48
                          pair=lambda a, b: abs(_r(a) - DRUM_RI) < 0.05 and abs(_r(b) - DRUM_RI) < 0.05 and np.linalg.norm(a - b) > 1.0)
        log('  LEDGE_ROUND edges', len(lg_))
        fillet(d, lg_, [DRUM_B['ledge_round'], DRUM_B['ledge_round'] * 0.8], 'LEDGE_ROUND')
    rb = RS03_BUMP
    extrude(d, zsk(d, rb['z0'], 'RS03_RELIEF', lambda s: s.rpoly(rect_pts(((rb['x0'] + rb['x1']) / 2, RY, rb['z0']), X, Y, rb['x1'] - rb['x0'], 2 * rb['y']), [0.3 if DRUM_B['relief_y'] else 2] * 4)),      # merged into the slots: its corners are the slots' corners
            'RS03_RELIEF', LIP_Z0 + DRUM_B['relief_round'] - rb['z0'], Z, cut=True)
    if DRUM_B['lip_round']:
        # the relief merged into the two inboard lug slots: round where its back wall and the slots' outer ends meet the lip's
        # rear face (the lugs reach r 53 and the boss r 50.25, so a 1 mm round at r 52.5 to 54.5 touches neither)
        _r = lambda p: np.hypot(p[0] - RX, p[1] - RY)
        lr_ = edges_where(d, lambda p: abs(p[2] - LIP_Z0) < 0.02 and p[0] < RX - 40.0 and 52.0 < _r(p) < 55.0,
                          pair=lambda a, b: np.linalg.norm(a - b) > 0.01)      # the short arcs in the corners too; no closed edges
        log('  LIP_ROUND edges', len(lr_), [tuple(np.round(ends(e_)[0], 1)) for e_ in lr_])
        fillet(d, lr_, [DRUM_B['lip_round'], DRUM_B['lip_round'] * 0.7, DRUM_B['lip_round'] * 0.5], 'LIP_ROUND')
    if DRUM_B['relief_round']:
        zt_ = LIP_Z0 + DRUM_B['relief_round']
        top = edges_where(d, lambda p: abs(p[2] - zt_) < 0.02 and p[0] < rb['x1'] + 0.1 and abs(p[1] - RY) < rb['y'] + 0.1)
        log('  RELIEF_ROUND edges', len(top))
        fillet(d, top, [DRUM_B['relief_round'] - 0.05, DRUM_B['relief_round'] * 0.7], 'RELIEF_ROUND')
    # four windows in the drum wall between the ribs
    ax = ax_roll
    for k, th in enumerate(WIN_ANGLES):
        tdir = (math.cos(math.radians(th + 90)), math.sin(math.radians(th + 90)), 0)
        pl, _ = plane_axis_angle(d, ax, d.FeatureByName('Top Plane'), (th + 90) % 180, tdir, f'P_WIN{k}')
        with Sk(d, pl, f'WIN{k}') as s:
            s.slot((RX, RY, -11.0), (RX, RY, 15.0), 14.0)
        port = abs(th - PORT_ANGLE) < 1e-6 or th in DRUM_B['open_windows']
        extrude(d, s.feat, f'PORT' if port else f'WIN{k}', 80 if port else SKIN_RI - 1.8, (math.cos(math.radians(th)), math.sin(math.radians(th)), 0), cut=True,
                mode=THRU_ALL if port else BLIND)
    return finish_part(d, 'drum')


# ======================================================================================================= drum port cap
def build_port_cap():
    """Press-in cap that closes the drum's driver port (pitch pad screws) flush with the skin. Outer face = the drum skin
    (sampled from DRUM_CROWN directly or ray-traced from drum.stl), 13.9 wide in the 14 slot, inner face r 54, and a 0.8 mm hook
    at each end that snaps under the skin into the pocket (r 51.5-54 there)."""
    prof = [(float(np.interp(z, [q[0] for q in DRUM_CROWN], [q[1] for q in DRUM_CROWN])), float(z)) for z in np.arange(-20.0, 24.01, 1.0)]
    d = new_part(OUT / f"{NAMES['port_cap']}.SLDPRT")
    extrude(d, xsk(d, RX + 45.0, 'CAP_SLOT', lambda s: s.slot((RX + 45.0, RY, -11.0), (RX + 45.0, RY, 15.0), 13.9)), 'CAP_SLOT', 20.0, X)
    roll_rev(d, 'SKIN_TRIM', prof + [(80.0, prof[-1][1]), (80.0, prof[0][1])], cut=True)
    ri_ = 54.0                           # the skin's inner radius at the port
    roll_rev(d, 'INNER', [(0.0, -30.0), (ri_, -30.0), (ri_, 30.0), (0.0, 30.0)], cut=True)
    # end hooks: under the skin past the slot ends (slot ends Z -18 / +22, pocket Z -19 to 25.3)
    extrude(d, xsk(d, RX + ri_ - 0.8, 'HOOKS', lambda s: [s.rpoly(rect_pts((RX + ri_ - 0.8, RY, zc), Y, Z, 8.0, 2.4), [0.6] * 4) for zc in (-17.4, 21.4)]), 'HOOKS', 0.8, X)
    return finish_part(d, 'port_cap', dict(Note='press-in cap for the drum driver port, flush with the skin'))


def build_roll_grommet():
    """Snap-in 95A TPU double-bellmouth liner sleeve for Rear Cap Ø25 roll bore (ID Ø21.4, OD Ø25.2, R1.8 rubber flares both ends).
    Seats strictly inside the cylindrical stub bore below the SPOKE_P radial wire floor (Z=-36.5 to BRG_Z[1]=-47.3) so it never
    blocks the 8.0 mm radial channels and prints flat with 45 deg lead-in and zero supports."""
    d = new_part(OUT / f"{NAMES['roll_grommet']}.SLDPRT")
    r_in, r_od, r_fl = 10.7, STUB_BORE + 0.1, STUB_BORE + 2.2
    z_floor = DRUM_Z0 - PH            # -36.5: SPOKE_P channel floor
    z0, z1 = BRG_Z[1] - 1.2, z_floor + 1.0
    roll_rev(d, 'GROMMET', [(r_in, z0), (r_fl, z0), (r_fl, BRG_Z[1]), (r_od, BRG_Z[1] + 1.8),
                            (r_od, z_floor - 1.8), (r_fl, z_floor), (r_fl, z1), (r_in, z1)],
             [1.2, 0.3, 0.3, 0.4, 0.4, 0.3, 0.3, 1.2])
    return finish_part(d, 'roll_grommet', dict(Material='TPU 95A', Note='Snap-in 95A TPU double-bellmouth liner for Rear Cap roll cable bore'))


def build_top_port_cap():
    """Flush press-in service hatch closing the Drum Rev C top RS03 connector port (F-11/I-6)."""
    if not TOP_PORT:
        return 0.0
    tp = TOP_PORT
    zc_p = (tp['z0'] + tp['z1']) / 2
    d = new_part(OUT / f"{NAMES['top_port_cap']}.SLDPRT")
    # Build curved plug matching the drum crown over Z in [z0, z1] with 0.12 mm perimeter clearance
    extrude(d, ysk(d, RY + 52.0, 'CAP_PLUG', lambda s: s.rpoly(rect_pts((RX, RY + 52.0, zc_p), X, Z, 2 * tp['x'] - 0.24, (tp['z1'] - tp['z0']) - 0.24), [tp['r'] - 0.12] * 4)),
            'CAP_PLUG', 8.0, Y)
    # Trim outer face to DRUM_CROWN profile, inner face to r 54.0 (2.1..3.0 mm cap wall), and add snap hooks under Z0/Z1 rims
    prof = [(r_, z_) for z_, r_ in DRUM_CROWN if z_ <= 0.0]
    roll_rev(d, 'SKIN_TRIM', prof + [(80.0, prof[-1][1]), (80.0, prof[0][1])], cut=True)
    roll_rev(d, 'INNER', [(0.0, -32.0), (54.0, -32.0), (54.0, 0.0), (0.0, 0.0)], cut=True)
    extrude(d, ysk(d, RY + 53.2, 'HOOKS', lambda s: [s.rpoly(rect_pts((RX, RY + 53.2, zc), X, Z, 10.0, 2.0), [0.5] * 4) for zc in (tp['z0'] - 0.4, tp['z1'] + 0.4)]),
            'HOOKS', 0.8, Y)
    return finish_part(d, 'top_port_cap', dict(Note='flush press-in top connector service hatch for Drum Rev C'))


def hub_d2(d, gplane):
    """REV D2 bolster (see dims.HUB_D2). Partial revolves about the yaw axis; the direction of each is checked by the centroid
    of the added volume (as for the groove run-outs)."""
    def part_rev(name, prof, a_start, sweep):
        plg, ua = gplane(a_start, name)
        with Sk(d, plg, name) as s_:
            s_.poly([(RX + r_ * ua[0], y_, YZ + r_ * ua[2]) for r_, y_ in prof])
            s_.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
        want_ = math.radians(a_start + sweep / 2)
        for rev in (False, True):
            v0, m0 = vol_com(d)
            d.ClearSelection2(True)
            s_.feat.Select2(False, 0)
            f = d.FeatureManager.FeatureRevolve2(True, True, False, False, rev, False, 0, 0, math.radians(sweep), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
            d.ForceRebuild3(False)
            v1, m1 = vol_com(d)
            if f is not None and v1 - v0 > 1.0:
                cen_ = (m1 - m0) / (v1 - v0)
                ang = math.atan2(cen_[2] - YZ, cen_[0] - RX)
                if abs(((ang - want_ + math.pi) % (2 * math.pi)) - math.pi) < 0.12:
                    f.Name = name
                    log(f'  {name}: added {v1 - v0:.0f} mm3, centroid {math.degrees(ang):.1f} deg')
                    return v1 - v0
            if f is not None:
                d.EditUndo2(1)
                d.ForceRebuild3(False)
        log(f'  {name} FAILED')
        return 0.0
    CS = (-22.0, 38.0)       # cable sector: the slot (HUB_WIN, 7.9 deg, +-8 normal) and the bundle's way up the bore
    # 1. fill: bore r 20.0 straight up from Y 296 to the old fill's top (Y 302.3), so the whole wall behind the groove deepens
    #    (r 20-34.3, was 23-34.3); then a 45 deg cone outward into the floor (Y 313, r 30.7), replacing the flat ceiling at
    #    Y 302.3 that printed as a 13 mm overhang. The outer side merges into the spigot wall below Y 302.3 (r 30, clear of
    #    the groove at r 34.3) and the outer wall above (r 36.3). Not r 19.4: there the bore lands exactly on the lugs' inner
    #    corners (flat inner faces 18.76 off the axis meet the Z faces at r 19.4) and the R1.2 Z-root fillets do not build
    prof = [(20.0, 296.0), (30.0, 296.0), (30.0, 302.3), (36.3, 302.3), (36.3, 313.0), (30.7, 313.0), (20.0, 302.3)]
    if HUB_D2 in ('1', '2'):
        part_rev('D2_FILL', prof, CS[1], 360.0 - (CS[1] - CS[0]))
    elif HUB_D2 == 'e':
        # 'e': D2's full profile (r 20 bore to Y 302.3, then the 45 deg cone into the floor) over the -X lug's sector only;
        # the cone is what lifts the root's outer end (it ties the spigot ring to the floor), the r 20 bore its inner end
        part_rev('D2_SECTOR', prof, 140.0, 80.0)
    else:
        # 'c' / 'd' (trimmed, 2026-11-12 22:00Z): the gain is at the -X lug root's inner end, which on rev D runs out at the
        # r 23 bore; so only there: the bore brought to r 20 over 140-220 deg, Y 296 up to a 45 deg top (r 20 at Y 299.3 to
        # r 23 at Y 302.3, so it prints without support); the rest of rev D (and its print) unchanged
        part_rev('D2_LOCAL', [(20.0, 296.0), (23.5, 296.0), (23.5, 302.3), (23.0, 302.3), (20.0, 299.3)], 140.0, 80.0)
        if HUB_D2 == 'f':
            # 'f' (D3c4, coordinator 13:25Z): the cable window moved off the +X lug (dims.HUB_WIN_A), so the +X lug gets the
            # same local r 20 bore as the -X lug, and there is no cable-sector fill (the window keeps its full section)
            part_rev('D2_LOCAL_PX', [(20.0, 296.0), (23.5, 296.0), (23.5, 302.3), (23.0, 302.3), (20.0, 299.3)], -40.0, 80.0)
    # 2. the cable sector: the wall fill only deepened to r 21, Y 296-302.3 (not with 'f': the window is elsewhere)
    if HUB_D2 != 'f':
        part_rev('D2_FILL_CS', [(21.0, 296.0), (23.5, 296.0), (23.5, 302.3), (21.0, 302.3)], CS[0], CS[1] - CS[0])
    if HUB_D2 in ('2', 'd'):
        # 3. backing behind the -X lug: r 14.5-19.4 over 166-194 deg below Y 296, down to the lug's bottom (Y 288). At 19.4 it
        #    stays inside the lug's own band (|z| <= 4.7, x >= 18.8), so nothing grows past the lug outline; elsewhere it is
        #    inside r 18.7 (the arm's free zone). Carried up as a 45 deg band into the fill so it prints without support; then
        #    the hub-screw driver columns (r 12 at 158 and 218 deg, R 5.0) are cut back out of it below the boss tubes (Y 298.0)
        prof = [(14.5, 288.0), (19.4, 288.0), (19.4, 296.0), (20.2, 296.0), (36.3, 312.1), (36.3, 313.2), (31.7, 313.2), (14.5, 296.0)]
        part_rev('D2_BACK', prof, 166.0, 28.0)
        extrude(d, ysk(d, 286.0, 'D2_DRIVER', lambda s: [s.circle(ypt(12.0, a_, 286.0), 5.0) for a_ in (158.0, 218.0)]),
                'D2_DRIVER', 297.9 - 286.0, Y, cut=True, lo=-1.0)   # the boss tubes (screw-head seats) start at Y 298.0: stop 0.1 short


def hub_d3(d, gplane=None):
    """REV D3 (see dims.HUB_D3): the lug extensions, one sketch on the plane Z = YZ extruded +-5 (the lugs' own thickness)."""
    # the arm thread's limits (left-arm-organic 45b2e71 and its seam clash check, R1D_NOTES "Extended-lug torque path"), with
    # a 45 deg chamfer on the top outer corner (no ledge over the groove mouth); the lugs' own Z faces are
    # the planes Z 1.000 and 11.000 (centred on Z 6.00, not on the yaw axis at 5.99), so the extension uses exactly those
    # and its faces merge with the lugs' into one flat shim face
    def prof(sg):
        X_ = lambda o: RX + sg * o
        # rev D3b (coordinator 05:43Z, agreed with the arm thread): one straight outer face at X offset 34.4 from Y 288 up to the
        # spigot underside (Y 296); no step, no strip, no chamfer (the arm's shim plates cover only the main face)
        return [(X_(29.3), 288.0), (X_(34.4), 288.0), (X_(34.4), 296.3), (X_(29.3), 296.3)]
    pl0 = plane(d, 'Z', 6.0, 'P_Z_6')
    with Sk(d, pl0, 'D3_LUG_EXT') as s_:
        for sg in (-1, 1):
            s_.poly([(x_, y_, 6.0) for x_, y_ in prof(sg)])
    extrude(d, s_.feat, 'D3_LUG_EXT', 10.0, Z, mode=MID)
    if os.environ.get('HUB_D3_WEB') == '1':
        # D3c web (coordinator 12:02Z, bore side only): the lug's own Z band (planes Z 1.0 / 11.0) carried up over the ledge
        # between its flat inner face (X offset 18.76) and the bore wall (r 20 / 21 with HUB_D2=c), 45 deg top from the inner
        # face at Y 296 to X offset 22.5 at Y 299.74 (inside the D2 fill there): the R1.2 Z roots then run on to the inner
        # face instead of out on the bore wall. Above Y 296 and inside the lug's planes; below the cable window (Y 298+ at
        # r 15.5 and higher further out)
        with Sk(d, pl0, 'D3_WEB') as s_w:
            for sg in (-1, 1):
                s_w.poly([(RX + sg * 18.76, 296.0, 6.0), (RX + sg * 22.5, 296.0, 6.0), (RX + sg * 22.5, 299.74, 6.0)])
        extrude(d, s_w.feat, 'D3_WEB', 10.0, Z, mode=MID)
    if HUB_NOSUP:
        # the lug's inner block ends flat at Y 300 between its inner face (X offset 18.76) and the D2 bore's 45 deg top
        # (r 20.7 there); that top and the NOSUP_CONE run parallel to any 45 deg face started at the block's corner, so the
        # rib lies on them all the way to the pocket's floor: 1.4 mm thick, in the lug's own Z band
        with Sk(d, pl0, 'NOSUP_RIB') as s_r:
            for sg in (-1, 1):
                s_r.poly([(RX + sg * 18.76, 299.8, 6.0), (RX + sg * 32.26, 313.3, 6.0), (RX + sg * 34.5, 313.3, 6.0), (RX + sg * 21.0, 299.8, 6.0)])
        extrude(d, s_r.feat, 'NOSUP_RIB', 10.0, Z, mode=MID)
    if gplane is not None and os.environ.get('HUB_D3_EDGE', '1') != '0':   # D3b: keeps the R0.8 outward roots clear of the R0.4
        # the spigot's bottom outer edge (r 35.8, Y 296) left square over each lug's band (+-10.9 deg, Z - YZ within +-6.77 at
        # r 35.8: inside the arm's pocket (|Z| <= 5.5) and root relief (Z 5.5-6.8, r <= 36.3)): the R1.2 Z roots then run out on plain faces instead of into
        # the R0.4 round, where they left a non-manifold sliver (2026-11-13, arm thread's STL check). The R0.4 stays elsewhere
        for nm_, a0_ in (('D3_EDGE_A', 169.1), ('D3_EDGE_B', -10.9)):
            plg, ua = gplane(a0_, nm_)
            with Sk(d, plg, nm_) as s2_:
                s2_.poly([(RX + r_ * ua[0], y_, YZ + r_ * ua[2]) for r_, y_ in ((35.3, 296.0), (35.8, 296.0), (35.8, 296.5), (35.3, 296.5))])
                s2_.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
            want_ = math.radians(a0_ + 10.9)
            done_ = False
            for rev in (False, True):
                v0, m0 = vol_com(d)
                d.ClearSelection2(True)
                s2_.feat.Select2(False, 0)
                f = d.FeatureManager.FeatureRevolve2(True, True, False, False, rev, False, 0, 0, math.radians(21.8), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
                d.ForceRebuild3(False)
                v1, m1 = vol_com(d)
                if f is not None and v1 - v0 > 1e-4:
                    cen_ = (m1 - m0) / (v1 - v0)
                    ang = math.atan2(cen_[2] - YZ, cen_[0] - RX)
                    if abs(((ang - want_ + math.pi) % (2 * math.pi)) - math.pi) < 0.15:
                        f.Name = nm_
                        log(f'  {nm_}: added {v1 - v0:.2f} mm3, centroid {math.degrees(ang):.1f} deg')
                        done_ = True
                        break
                if f is not None:
                    d.EditUndo2(1)
                    d.ForceRebuild3(False)
            if not done_:
                log(f'  {nm_} FAILED')


def hub_lug_roots():
    """REV C+: R1.0 at the lugs' X-facing roots (flat outer faces at r 29.5 meeting the spigot underside at Y 296), on the
    saved hub (the edges are not found inside the build). Nothing on the Z-facing sides; no lug thickening."""
    e_, w_ = L(), L()
    d = app().OpenDoc6(str(OUT / f"{NAMES['hub']}.SLDPRT"), 1, 1, '', e_, w_)
    _r = lambda q: math.hypot(q[0] - RX, q[2] - YZ)
    # rev D3b: the lugs' outer face is at X offset 34.4 (r 34.4-34.8 along the edge), and the arm allows R0.8 there (0.2 to its
    # wall); the square spigot edge over the lug bands (D3_EDGE) keeps it clear of the R0.4 round
    r_lo, r_hi, r_f = (34.3, 34.9, 0.8) if HUB_D3 else (29.2, 31.0, 1.0)
    roots = edges_where(d, lambda p: abs(p[1] - 296.0) < 0.05 and abs(p[2] - YZ) < 9.0,
                        pair=lambda p0, p1: all(r_lo < _r(q) < r_hi for q in (p0, p1)))
    log('  LUG_ROOTS (post) edges', len(roots))
    fillet(d, roots, [r_f], 'LUG_ROOTS')
    if HUB_GROOVE_RING:
        # REV D (agreed with the arm thread, 2026-11-12): R1.2 on the Z-facing lug roots, the lug faces at Z +-5 meeting the
        # spigot underside at Y 296, both lugs. The stop case loads the lugs mainly in Z, so these roots govern; the arm
        # breaks its slot's top edges by 1.4 to clear them
        r_out = 36.5 if HUB_D3 else 31.5      # rev D3: the root runs on to the land band (r 35.8) along the lug extension
        zroots = edges_where(d, lambda p: abs(p[1] - 296.0) < 0.05 and abs(abs(p[2] - YZ) - 5.0) < 0.1 and 18.0 < _r(p) < r_out,   # the R1.0 outer root stretches them to r 30.5
                             pair=lambda p0, p1: all(abs(abs(q[2] - YZ) - 5.0) < 0.1 for q in (p0, p1)))
        log('  LUG_ZROOTS (post) edges', len(zroots))
        fillet(d, zroots, [1.2], 'LUG_ZROOTS')
    return finish_part(d, 'hub')


def build_access_plugs():
    """FRONT BLEND mock-up: press-in plugs (Ø6.9 in the Ø7 RS02 access holes) at the dome's top, 7 deep, top trimmed to
    the dome's r 55 surface about the roll axis; a 2 x 1 mm pry notch on the back edge (toward the drum, out of sight)
    lifts them out with a small screwdriver."""
    if KEY_SLOT and FORK_YOKE and LOOK not in ('ffT', 'ffTS'):
        raise SystemExit('no access plug: the key slot ends on the hidden underside and the long driver bore is gone')
    d = new_part(OUT / 'shoulder_fork_access_plugs_left.SLDPRT')
    if FORK_YOKE and LOOK not in ('ffT', 'ffTS'):
        # YOKE: one plug. The 104 deg driver bore comes out at the top of the hub's head (r 30 about the roll axis); the plug
        # is trimmed 0.4 inside that outline so it sits just under the crowned edge. The 144 deg bore ends under the drum
        # (out of sight, reached on the bench only) and needs no plug; on the dome its plug had sat inside the drum's volume.
        import yoke as YKM
        rt = YOKE['r'] - 0.4
        a_ = RS02_ACCESS_ANG[0] if abs(ypt(36.5, RS02_ACCESS_ANG[0], 0.0)[0] - RX) < abs(ypt(36.5, RS02_ACCESS_ANG[1], 0.0)[0] - RX) else RS02_ACCESS_ANG[1]
        x_, _, z_ = ypt(36.5, a_, 0.0)
        y_top = RY + math.sqrt(rt ** 2 - (x_ - RX) ** 2)
        extrude(d, ysk(d, y_top - 7.0, 'PLUG0', lambda s_: s_.circle((x_, y_top - 7.0, z_), 3.45)), 'PLUG0', 9.0, Y)
        roll_rev(d, 'PLUG_TRIM', [(rt, 20.0), (rt + 40.0, 20.0), (rt + 40.0, 80.0), (rt, 80.0)], cut=True)
        extrude(d, ysk(d, y_top - 1.0, 'PRY0', lambda s_: s_.poly(rect_pts((x_, y_top - 1.0, z_ - 3.2), X, Z, 2.0, 1.2))), 'PRY0', 3.0, Y, cut=True, lo=-1.0)
        return finish_part(d, 'access_plugs', dict(Note='press-in plug for the RS02 driver bore at the top of the hub head (yoke)'))
    for i_, a_ in enumerate(RS02_ACCESS_ANG):
        x_, _, z_ = ypt(36.5, a_, 0.0)
        y_top = RY + math.sqrt(55.0 ** 2 - (x_ - RX) ** 2)
        extrude(d, ysk(d, y_top - 7.0, f'PLUG{i_}', lambda s_, x_=x_, z_=z_, y_top=y_top: s_.circle((x_, y_top - 7.0, z_), 3.45)),
                f'PLUG{i_}', 9.0, Y, merge=(i_ == 0))
    roll_rev(d, 'PLUG_TRIM', [(55.0, -30.0), (90.0, -30.0), (90.0, 80.0), (55.0, 80.0)], cut=True)
    for i_, a_ in enumerate(RS02_ACCESS_ANG):
        x_, _, z_ = ypt(36.5, a_, 0.0)
        y_top = RY + math.sqrt(55.0 ** 2 - (x_ - RX) ** 2)
        extrude(d, ysk(d, y_top - 1.0, f'PRY{i_}', lambda s_, x_=x_, z_=z_, y_top=y_top: s_.poly(rect_pts((x_, y_top - 1.0, z_ - 3.2), X, Z, 2.0, 1.2))),
                f'PRY{i_}', 3.0, Y, cut=True, lo=-1.0)
    return finish_part(d, 'access_plugs', dict(Note='mock-up: press-in plugs for the RS02 access holes (front blend)'))


# =========================================================================================================== cover ring
def build_cover_ring():
    """Dark cover ring in the drum's lip bore (dims.COVER_RING): optional. Prints flat, plate down, no support."""
    d = new_part(OUT / f"{NAMES['cover_ring']}.SLDPRT")
    c = COVER_RING
    roll_rev(d, 'RING', [(c['ri'], c['z1']), (c['ro'], c['z1']), (c['ro'], c['skirt_z0']), (c['skirt_ri'], c['skirt_z0']), (c['skirt_ri'], c['z0']), (c['ri'], c['z0'])],
             [0.6, 0.5, 0.4, 0.4, 0.8, 0.6])
    return finish_part(d, 'cover_ring', dict(Note='optional: dark PETG, press into the drum lip bore after the eight lip screws'))


# ========================================================================================================== flange ring
def build_ring():
    d = new_part(OUT / f"{NAMES['ring']}.SLDPRT")
    rg = RING
    if LOOK == 'rimB' or RIM_B_ON:
        # ROLLED RIM B (look build; Joey picked it from the render pictures, 2026-11-14): the outboard face rolls R3.2 from the
        # rim into a rim 4.2 deep and eases back to the 1.8 web by r 68.3 (9.2 mm of radius). The inboard face stays flat
        # (it still prints on it), the outer radius and the 2 mm gap to the cover are unchanged.
        xr = rg['x0'] + RIM_B['deep']
        pitch_rev(d, 'RING', [(rg['ri'], rg['x0']), (rg['ro'], rg['x0']), (rg['ro'], xr), (rg['ro'] - RIM_B['land'], xr), (rg['ro'] - RIM_B['ease'], rg['x1']), (rg['ri'], rg['x1'])],
                  [0.5, 0.9, RIM_B['roll'], RIM_B['blend'], RIM_B['blend'], 0.5])
    else:
        pitch_rev(d, 'RING', [(rg['ri'], rg['x0']), (rg['ro'], rg['x0']), (rg['ro'], rg['x1']), (rg['ri'], rg['x1'])], [0.5, 0.9, 0.9, 0.5])
    if DRUM_REV == 'C':
        # Clears Happy Curves swept P_SHELL/S_SHELL at X=104.5..106.7 by >= 0.9 mm (still >= 6.3 mm clear of +-36 deg M3 ring screws)
        extrude(d, xsk(d, rg['x0'] - 1, 'TRUNK_HOLE', lambda s: s.rpoly(rect_pts((rg['x0'] - 1, 468.5, -1.2), Z, Y, 39.0, 17.6), [3.0] * 4)),
                'TRUNK_HOLE', 5, X, cut=True)
    else:
        extrude(d, xsk(d, rg['x0'] - 1, 'TRUNK_HOLE', lambda s: s.rpoly(rect_pts((rg['x0'] - 1, TRUNK_AY, 0.0), Z, Y, SHW + 1.0, SHH + 1.0), [2.5] * 4)),
                'TRUNK_HOLE', 5, X, cut=True)
    extrude(d, xsk(d, rg['x0'] - 1, 'SCREWS', lambda s: [s.circle(pitch_pt(SPOKES['screw_r'], SPOKES['a0'] + 72 * k, rg['x0'] - 1), 1.7) for k in range(5)]),
            'SCREWS', 5, X, cut=True)
    if DRUM_REV == 'C':
        # 90 deg flush countersinks for 5 x M3x6 ISO 10642 CSK screws (head Ø6.0 -> Ø6.2 at X=x1, 1.4 mm deep -> 0.2 mm recessed, >= 1.85 mm clear to fork at -11 deg roll)
        for k in range(5):
            a_ = SPOKES['a0'] + 72.0 * k
            _, cy_, cz_ = pitch_pt(SPOKES['screw_r'], a_, rg['x1'])
            with Sk(d, plane(d, 'Z', cz_, f'P_CSK{k}'), f'SCREW_CSK{k}') as s_:
                s_.poly([(rg['x1'] + 0.2, cy_ + 1.6, cz_), (rg['x1'] + 0.2, cy_ + 3.3, cz_), (rg['x1'], cy_ + 3.1, cz_),
                         (rg['x1'] - 1.4, cy_ + 1.7, cz_), (rg['x1'] - 1.4, cy_ + 1.6, cz_)])
                s_.cline((rg['x0'] - 2.0, cy_, cz_), (rg['x1'] + 2.0, cy_, cz_))
            revolve(d, s_.feat, f'SCREW_CSK{k}', cut=True, lo=0.05)
    return finish_part(d, 'ring')


# ================================================================================================================== cap
def stop_lug(d, ax, key, phi_deg, lug_side):
    """Printed stop lug. The plane STOP_<key>_AXIS holds the fork rear arm's centreline at the stop angle (driven by the
    global variable); the lug's contact face is the arm flank, ARM_HW off that plane, on the side the arm comes from."""
    alpha = phi_deg - 90.0                         # arm centreline direction at the stop (deg from +X)
    t = math.radians(alpha)
    dirv = np.array([math.cos(t), math.sin(t), 0.0])
    side = np.array([-math.sin(t), math.cos(t), 0.0]) * lug_side   # toward the lug
    pl, flip = plane_axis_angle(d, ax, d.FeatureByName('Top Plane'), alpha % 180, dirv, f'STOP_{key}_AXIS')
    fl = plane_offset_from(d, pl, ARM_HW, side, f'STOP_{key}_FLANK')
    z0, z1 = BACK_Z + 1.2, CAP_Z1 + 0.5
    base = np.array([RX, RY, 0.0]) + side * ARM_HW
    with Sk(d, fl, f'STOP_{key}') as s:
        q = lambda sv, z: tuple(base + dirv * sv + np.array([0, 0, z]))
        s.rpoly([q(40.5, z0), q(48.0, z0), q(48.0, z1), q(40.5, z1)], [3.7, 3.7, 0, 0])
    extrude(d, s.feat, f'STOP_{key}', 14.0, tuple(side))
    return pl


def build_cap():
    import envelope as EV
    d = new_part(OUT / f"{NAMES['cap']}.SLDPRT")
    # SMOOTH: the outline continues the drum's rear section exactly, with a crisp 2.0 mm Concept B stepped bevel onto the flat rear face
    _cap_k = 0.974 if DRUM_REV == 'C' else 0.985
    _cap_b = 2.0 if DRUM_REV == 'C' else 1.3
    secs = [zsk(d, z_, f'CAP_S{i}', lambda s, z_=z_, k_=k_: s.spline([(x, y, z_) for x, y in EV.drum_section(DRUM_Z0, k_)]))
            for i, (z_, k_) in enumerate([(DRUM_Z0, 1.0), (CAP_Z1 + _cap_b, 1.0), (CAP_Z1, _cap_k)])]
    loft(d, secs, 'CAP_BODY')
    roll_rev(d, 'CAVITY', [(BOSS_R, DRUM_Z0 - 1), (CAP_RIM_R - RIM_T, DRUM_Z0 - 1), (CAP_RIM_R - RIM_T, CAP_Z1 + CAP_T), (BOSS_R, CAP_Z1 + CAP_T)],
             [0, 0, 1.5, 1.5], cut=True)
    roll_rev(d, 'STUB', [(0, CAP_Z1 + 0.5), (LAND_R, CAP_Z1 + 0.5), (LAND_R, LAND_Z), (STUB_R, LAND_Z), (STUB_R, BRG_Z[1] + STUB_LEAD), (STUB_R - STUB_LEAD, BRG_Z[1]), (0, BRG_Z[1])],
             [0, 0, 0.3, 0.3, 0, 0, 0])
    # spoke from the trunk end to the axis, carrying the radial channel (inside the outline)
    dvec = np.array([RX - TRUNK_X, RY - TRUNK_Y, 0.0])
    dvec /= np.linalg.norm(dvec)
    cu = np.array([-dvec[1], dvec[0], 0.0])
    p0, p1 = (TRUNK_X, TRUNK_Y, DRUM_Z0), (RX, RY, DRUM_Z0)
    extrude(d, zsk(d, DRUM_Z0, 'SPOKE', lambda s: s.rpoly(seg_rect(p0, p1, cu, SHW, 2.0, 5.5), [3, 0, 0, 3])), 'SPOKE', DRUM_Z0 - CAP_Z1, NZ, lo=-1.0)
    # screw bosses inside the cavity (Rev C: r=4.6 at CAP_BOSS_R=49.6 -> 54.2 mm max, 100% flush inside r 55.6 skin)
    _boss_r = 4.6 if DRUM_REV == 'C' else 5.0
    extrude(d, zsk(d, DRUM_Z0, 'SCREW_BOSSES', lambda s: [s.circle(rpt(CAP_BOSS_R, a, DRUM_Z0), _boss_r) for a in CAP_SCREW_ANGLES]), 'SCREW_BOSSES',
            DRUM_Z0 - CAP_Z1, NZ, lo=-1.0)
    if CAPFIX:
        # sockets for the drum's locating collars, in the front face of each screw boss
        cf = CAP_FIX
        extrude(d, zsk(d, DRUM_Z0, 'SOCKET_PADS', lambda s: [sector(s, lambda r, a: rpt(r, a, DRUM_Z0), cf['pad_r'][0], cf['pad_r'][1],
                                                                    a_ - cf['pad_half'], a_ + cf['pad_half'], 0.8) for a_ in CAP_SCREW_ANGLES]),
                'SOCKET_PADS', cf['pad_d'], NZ, lo=-1.0)
        extrude(d, zsk(d, DRUM_Z0, 'COLLAR_SOCKETS', lambda s: [sector(s, lambda r, a: rpt(r, a, DRUM_Z0), cf['socket_r'][0], cf['socket_r'][1],
                                                                       a_ - cf['socket_half'], a_ + cf['socket_half'], 0.6) for a_ in CAP_SCREW_ANGLES]),
                'COLLAR_SOCKETS', cf['socket_d'], NZ, cut=True)
    # SMOOTH: stop ring on the inside of the rear face; the fork rear's tooth runs in an arc slot in it
    ss = STOP_SLOT
    a_lo = ss['tooth_angle'] - ss['tooth_half'] + ROLL_STOP_IN - ss['ring_past']
    a_hi = ss['tooth_angle'] + ss['tooth_half'] + ROLL_STOP_OUT + ss['ring_past']       # only round the slot, ring_past deg past each end
    extrude(d, zsk(d, DRUM_Z0 - 1.0, 'STOP_RING', lambda s: sector(s, lambda r, a: rpt(r, a, DRUM_Z0 - 1.0), ss['ring_r'][0], ss['ring_r'][1], a_lo, a_hi, 2.0)),
            'STOP_RING', (DRUM_Z0 - 1.0) - (CAP_Z1 + 0.5), NZ, lo=-1.0)
    # ---- cuts
    if DRUM_REV == 'C':
        # OTS Amazon 25 mm silicone grommet seat (Ø25.0 mm x 2.5 mm collar at rear exit, 45 deg zero-support flare to Ø32.0 mm
        # inner chamber -> 4.0 mm solid wall under 6808 inner race, accepts 25 mm / 20 mm ID / 3 mm groove / Ø30 OD grommet,
        # and smooth flared transition even without grommet).
        roll_rev(d, 'BORE', [(0, DRUM_Z0 + 1), (16.0, DRUM_Z0 + 1), (16.0, BRG_Z[1] + 6.0),
                             (STUB_BORE, BRG_Z[1] + 2.5), (STUB_BORE, BRG_Z[1] + 0.5),
                             (STUB_BORE + 0.5, BRG_Z[1]), (STUB_BORE + 0.5, BRG_Z[1] - 1), (0, BRG_Z[1] - 1)],
                 [0, 0, 1.5, 1.0, 0.4, 0, 0, 0], cut=True)
    else:
        roll_rev(d, 'BORE', [(0, DRUM_Z0 + 1), (STUB_BORE, DRUM_Z0 + 1), (STUB_BORE, BRG_Z[1] - 1), (0, BRG_Z[1] - 1)], cut=True)
    extrude(d, zsk(d, CAP_Z1 - 1, 'SCREW_HOLES', lambda s: [s.circle(rpt(CAP_SCREW_R, a, CAP_Z1 - 1), CAP_HOLE_R) for a in CAP_SCREW_ANGLES]),
            'SCREW_HOLES', 14, Z, cut=True)
    extrude(d, zsk(d, CAP_Z1 - 1, 'SCREW_POCKETS', lambda s: [s.circle(rpt(CAP_SCREW_R, a, CAP_Z1 - 1), CAP_POCKET_R) for a in CAP_SCREW_ANGLES]),
            'SCREW_POCKETS', 3.5, Z, cut=True)
    if DRUM_REV == 'C':
        # Open-front 16x8.0 power & 10x6.5 signal channels (2.8 mm solid rear plate); BORE funnel above already clears divider 3.5 mm back from bore
        extrude(d, zsk(d, DRUM_Z0 + 0.5, 'SPOKE_P', lambda s: s.rpoly(seg_rect((TRUNK_X, TRUNK_Y, DRUM_Z0 + 0.5), (RX, RY, DRUM_Z0 + 0.5), cu, PW, 2, 4, P_OFF), [2] * 4)),
                'SPOKE_P', PH + 0.5, NZ, cut=True)
        extrude(d, zsk(d, DRUM_Z0 + 0.5, 'SPOKE_S', lambda s: s.rpoly(seg_rect((TRUNK_X, TRUNK_Y, DRUM_Z0 + 0.5), (RX, RY, DRUM_Z0 + 0.5), cu, SW, 2, 4, S_OFF), [2] * 4)),
                'SPOKE_S', SH + 0.5, NZ, cut=True)
    else:
        zt = CAPZ + PH / 2
        extrude(d, zsk(d, zt, 'SPOKE_P', lambda s: s.rpoly(seg_rect((TRUNK_X, TRUNK_Y, zt), (RX, RY, zt), cu, PW, 2, 4, P_OFF), [1] * 4)), 'SPOKE_P', PH, NZ, cut=True)
        zt = CAPZ + SH / 2
        extrude(d, zsk(d, zt, 'SPOKE_S', lambda s: s.rpoly(seg_rect((TRUNK_X, TRUNK_Y, zt), (RX, RY, zt), cu, SW, 2, 4, S_OFF), [1] * 4)), 'SPOKE_S', SH, NZ, cut=True)
        tu = np.array(TU) / np.linalg.norm(TU)
        tv = np.array([tu[1], -tu[0], 0.0])
        c = np.array([TRUNK_X, TRUNK_Y, DRUM_Z0])
        extrude(d, zsk(d, DRUM_Z0, 'INLET_P', lambda s: s.rpoly(rect_pts(c + tu * P_OFF, tu, tv, PW, PH), [1] * 4)), 'INLET_P', DRUM_Z0 - (CAPZ - PH / 2), NZ, cut=True)
        extrude(d, zsk(d, DRUM_Z0, 'INLET_S', lambda s: s.rpoly(rect_pts(c + tu * S_OFF, tu, tv, SW, SH), [1] * 4)), 'INLET_S', DRUM_Z0 - (CAPZ - SH / 2), NZ, cut=True)
    # the arc slot: a revolve-cut from the plane SLOT_START (angle driven by ROLL_STOP_IN) through the stop travel plus the
    # tooth's width (sweep driven by ROLL_STOP_OUT - ROLL_STOP_IN)
    ax = ref_axis(d, plane(d, 'X', RX, 'P_X_RX'), plane(d, 'Y', RY, 'P_Y_RY'), 'ROLL_AXIS')
    a0 = ss['tooth_angle'] - ss['tooth_half'] + ROLL_STOP_IN
    sweep = ROLL_STOP_OUT - ROLL_STOP_IN + 2 * ss['tooth_half']
    t0 = math.radians(a0)
    u0 = np.array([math.cos(t0), math.sin(t0), 0.0])
    pl, _ = plane_axis_angle(d, ax, d.FeatureByName('Top Plane'), a0 % 180, u0, 'SLOT_START')
    with Sk(d, pl, 'STOP_SLOT') as s_:
        q = lambda r, z: (RX + u0[0] * r, RY + u0[1] * r, z)
        s_.poly([q(ss['r'][0], CAP_Z1 - 1), q(ss['r'][1], CAP_Z1 - 1), q(ss['r'][1], ss['z_floor']), q(ss['r'][0], ss['z_floor'])])
        s_.cline((RX, RY, -80), (RX, RY, 40))
    want = math.radians(a0 + sweep / 2)
    done = False
    for rev in (False, True):
        v0, m0 = vol_com(d)
        d.ClearSelection2(True)
        s_.feat.Select2(False, 0)
        f = d.FeatureManager.FeatureRevolve2(True, True, False, True, rev, False, 0, 0, math.radians(sweep), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
        d.ForceRebuild3(False)
        v1, m1 = vol_com(d)
        if f is not None and v0 - v1 > 1:
            cen = (m0 - m1) / (v0 - v1)
            ang = math.atan2(cen[1] - RY, cen[0] - RX)
            if abs(((ang - want + math.pi) % (2 * math.pi)) - math.pi) < 0.3:
                f.Name = 'STOP_SLOT'
                log(f'  STOP_SLOT: cut {v0 - v1:.0f} mm3 centred at {math.degrees(ang):.1f} deg (rev={rev})')
                done = True
                break
        if f is not None:
            d.EditUndo2(1)
            d.ForceRebuild3(False)
    if not done:
        raise SystemExit('STOP_SLOT failed')
    add_global(d, 'ROLL_STOP_IN', ROLL_STOP_IN)
    add_global(d, 'ROLL_STOP_OUT', ROLL_STOP_OUT)
    for f_ in ('SLOT_START', 'STOP_SLOT'):
        ft = d.FeatureByName(f_)
        dd = ft.GetFirstDisplayDimension
        while dd:
            dm = dd.GetDimension2(0)
            log('   dim', dm.FullName, round(math.degrees(dm.SystemValue), 2))
            dd = ft.GetNextDisplayDimension(dd)
    plane_val = round(math.degrees(d.FeatureByName('SLOT_START').GetFirstDisplayDimension.GetDimension2(0).SystemValue), 3)
    link_dim(d, 'D1@SLOT_START', f'"ROLL_STOP_IN" + {plane_val - ROLL_STOP_IN:g}')
    link_dim(d, 'D1@STOP_SLOT', f'"ROLL_STOP_OUT" - "ROLL_STOP_IN" + {2 * ss["tooth_half"]:g}')
    return d


# ===================================================================================================== fork front cheek
def loft(d, sketches, name):
    v0 = vol(d)
    for merge in (True, False):
        d.ClearSelection2(True)
        for k in sketches:
            k.Select2(True, 1)
        f = d.FeatureManager.InsertProtrusionBlend2(False, True, False, 1.0, 0, 0, 1.0, 1.0, True, True, False, 0, 0, 0, True, merge, merge, 0)
        if f is not None:
            f.Name = name
            d.ForceRebuild3(False)
            log(f'  {name}: added {vol(d) - v0:.0f} mm3')
            return f
    raise SystemExit(name + ' loft failed')


def hull_pts(circles, n=36, out=48):
    from scipy.spatial import ConvexHull
    pts = np.array([(x + r * math.cos(t), y + r * math.sin(t)) for (x, y, r) in circles for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    P = pts[ConvexHull(pts).vertices]
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
    s = np.linspace(0, seg[-1], out, endpoint=False)
    return np.c_[np.interp(s, seg, np.r_[P[:, 0], P[0, 0]]), np.interp(s, seg, np.r_[P[:, 1], P[0, 1]])]


SC = bool(SIDE_CENTRE)
SC47 = SIDE_CENTRE == '47'
Y_SPLIT = 340.0       # SC47: below this the sleeve is a closed ring on the fork front; the fork rear sits on its top
SC_BEND_R = 24.0      # side-centre: the power channel bends into the yaw exit on this radius (centreline), no sharp corner


def exit_bend(d, name):
    """SIDE CENTRE: the 16 x 6 power channel turns from straight down (centre Z RZ) into the yaw exit (centre Y Y_EX)
    on a SC_BEND_R arc about an axis along X, instead of the old square corner (vertical run to Y 316.6, radial exit)."""
    ys_, za = Y_EX + SC_BEND_R, RZ + SC_BEND_R
    pl_ = plane(d, 'Y', ys_, 'P_SC_BEND')
    with Sk(d, pl_, name) as s_:
        s_.poly(rect_pts((RX + P_OFF + CH_DX, ys_, RZ + CH_DZ), X, Z, PW, PH))
        s_.cline((RX - 80, ys_, za + CH_DZ), (RX + 80, ys_, za + CH_DZ))
    for rev in (False, True):
        v0, m0 = vol_com(d)
        d.ClearSelection2(True)
        s_.feat.Select2(False, 0)
        f = d.FeatureManager.FeatureRevolve2(True, True, False, True, rev, False, 0, 0, math.radians(90.0), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
        d.ForceRebuild3(False)
        v1, m1 = vol_com(d)
        if f is not None and v0 - v1 > 1:
            cen = (m0 - m1) / (v0 - v1)
            if cen[1] < ys_ - 1.0:
                f.Name = name
                log(f'  {name}: cut {v0 - v1:.0f} mm3, centroid Y {cen[1]:.1f} Z {cen[2]:.1f} (rev={rev})')
                return f
        if f is not None:
            d.EditUndo2(1)
            d.ForceRebuild3(False)
    log(f'  {name}: nothing to cut on the bend side')


def ypt(r, a, y):
    return yaw_pt(r, a, y)


def build_fork_front():
    d = new_part(OUT / f"{NAMES['fork_front']}.SLDPRT")
    dm = DOME
    FB = os.environ.get('FRONT_BLEND', FRONT_BLEND)   # look-options/front_blend: '3' true wrap (adopted 2026-11-12); '1'/'2' earlier variants; '0' the old cheek
    FB = '' if FB == '0' else FB
    # FB: the two lower circles move up and out, so the cheek flares to the cuff's width; the chin / cowl below takes it in
    xl_, yl_, rl_ = (33.8, 372.0, 10.0) if FB == '3' else (22.0, 362.0, 10.0)   # FB 3: the cheek reaches the cuff's full width (+-43.8): no waist
    Y_CUT = 372.0 if FB in ('1', '2') else 392.0   # FB: the cheek is cut flat here; the chin / wrap loft continues its exact section
    hull = lambda k: hull_pts([(RX, RY, dm['r'] - k), (RX - xl_, yl_ + 0.5 * k, max(rl_ - k, 3.0)), (RX + xl_, yl_ + 0.5 * k, max(rl_ - k, 3.0))])
    # yoke / yokeS / ffYS: the yoke outline. Names ending in S: a solid neck (the two lower pockets on the back face left
    # out) and a 4.5 x 4.5 blend cone at the boss root (the root is a sharp corner on today's part). Names starting with ff are
    # analysis builds: the same part without the two dia 7 driver-access bores (plugged in service; today's part will not
    # mesh with them): ffT today's part, ffTS today's part with the solid neck, ffYS the yoke with the solid neck.
    YK = LOOK in ('yoke', 'yokeS', 'ffYS') or (FORK_YOKE and LOOK not in ('ffT', 'ffTS'))      # the adopted default
    SOLID = LOOK in ('yokeS', 'ffTS', 'ffYS') or (YK and LOOK != 'yoke')
    NOACC = LOOK.startswith('ff')
    if YK:
        # YOKE (look build): nothing above the hub. One outline (yoke.py): today's lower cheek below two shoulder lines, the
        # hub disc, blended; the same crowned edge runs all round it. The wrap below takes its top section from this outline
        import yoke as YKM
        hull = lambda k: YKM.outline(k)
    fc = FRONT_CROWN
    z0, z1 = FRONT_Z[0], fc['z1']
    extrude(d, zsk(d, z0, 'CHEEK', lambda s: s.spline([(x, y, z0) for x, y in hull(0.0)])), 'CHEEK', fc['z0'] - z0, Z)
    # ORGANIC: the face crowns forward, an elliptical quarter (12 mm in, 7 mm forward) lofted through insets
    secs = []
    for i, a in enumerate((0.0, 25.0, 50.0, 70.0, 86.0)):
        t = math.radians(a)
        zz, k = fc['z0'] + (fc['z1'] - fc['z0']) * math.sin(t), fc['inset'] * (1 - math.cos(t))
        secs.append(zsk(d, zz, f'CHEEK_EDGE{i}', lambda s, zz=zz, k=k: s.spline([(x, y, zz) for x, y in hull(k)])))
    loft(d, secs, 'CHEEK_EDGE')
    if FB:
        extrude(d, ysk(d, Y_CUT, 'CHEEK_CUT', lambda s_: s_.poly(rect_pts((RX, Y_CUT, 0.0), X, Z, 140.0, 120.0))), 'CHEEK_CUT', 40.0, NY, cut=True)
    extrude(d, zsk(d, ROLL_OUT, 'BOSS', lambda s: s.circle((RX, RY, ROLL_OUT), 22.0)), 'BOSS', FRONT_Z[0] + 0.5 - ROLL_OUT, Z)
    def seat(s):
        s.circle((RX, SEAT_Y[0], YZ), 41.0)          # SLEEVE: the outer material is the sleeve loft
        s.circle((RX, SEAT_Y[0], YZ), SEAT_RI)
    extrude(d, ysk(d, SEAT_Y[0], 'SEAT', seat), 'SEAT', SEAT_Y[1] - SEAT_Y[0], Y)
    extrude(d, ysk(d, SEAT_Y[0], 'TAP_SECTOR', lambda s: sector(s, lambda r, a: ypt(r, a, SEAT_Y[0]), SEAT_RI + 1, 49.0, -170, -100, 3.0)),
            'TAP_SECTOR', SEAT_Y[1] - SEAT_Y[0], Y)
    cf = CUFF
    # SLEEVE: the cuff is the front half of the sleeve outline (envelope.SLEEVE); skirt down to Y 313.6 over the yaw exit,
    # rounded top edge at the front and sides
    import envelope as EV
    SL = EV.SLEEVE

    def clip_sk(y_, inset=0.0, top=0.0, nm=''):
        def drw(s_):
            pts = EV.sleeve_clip(y_, 'front', inset, top)
            s_.spline(pts, closed=False)
            s_.line(pts[-1], pts[0])
        return ysk(d, y_, nm, drw)
    cst = ((SL['y_bot'], 0.8, 0.0), (SL['y_bot'] + 1.2, 0.25, 0.0), (cf['y0'], 0.0, 0.0), (325.0, 0.0, 0.0), (330.0, 0.0, 0.0), (335.0, 0.0, 0.0), (340.0, 0.0, 0.0), (344.0, 0.0, 0.0), (348.0, 0.0, 0.0),
           (SEAT_Y[0], 0.0, 0.0), (356.0, 0.0, 0.0), (358.5, 0.0, 0.8), (360.5, 0.0, 2.0), (SEAT_Y[1], 0.0, SL['top_round']))
    if SC47:
        # the lower sleeve is a closed ring (the RS02 slides up through it: vendor body r 39.30 max against the r 39.75 bore);
        # above Y_SPLIT the cuff is the front half as before and the fork rear sits on the ring's flat top
        rst_ = [(y_, min(k_, 0.3 if y_ < SL['y_bot'] + 0.5 else 0.1), t_) for y_, k_, t_ in cst if y_ < Y_SPLIT - 1.0]   # small bottom insets: lean <= 40 deg
        rsecs = [ysk(d, y_, f'RING_S{i}', lambda s_, y_=y_, k_=k_, t_=t_: s_.spline(EV.sleeve_section(y_, k_, t_)))
                 for i, (y_, k_, t_) in enumerate(rst_ + [(Y_SPLIT, 0.0, 0.0)])]
        loft(d, rsecs, 'RING')
        cst = [(Y_SPLIT - 0.5, 0.0, 0.0)] + [q for q in cst if q[0] > Y_SPLIT + 1.0]
    csecs = [clip_sk(y_, k_, t_, f'CUFF_S{i}') for i, (y_, k_, t_) in enumerate(cst)]
    loft(d, csecs, 'CUFF')
    yaw_rev(d, 'CUFF_BORE', [(0, SL['y_bot'] - 1), (SL['bore_skirt'], SL['y_bot'] - 1), (SL['bore_skirt'], cf['y0']), (cf['ri'], cf['y0']),
                             (cf['ri'], SEAT_Y[0]), (0, SEAT_Y[0])], cut=True)
    # hollow the sleeve to a 2 mm skin (open at the bottom and toward the joint plane, where the fork rear closes it)
    hsecs = [ysk(d, y_, f'CUFF_IN_S{i}', lambda s, y_=y_: s.spline(EV.sleeve_section(y_, 2.0))) for i, y_ in enumerate([SL['y_bot'] - 0.5] + list(np.arange(318.0, 347.0, 4.0)) + [SEAT_Y[0] - 2.5])]   # every 4 mm: follows the waist, no loft bulge
    d.ClearSelection2(True)
    for k in hsecs:
        k.Select2(True, 1)
    fh = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
    log('  CUFF_HOLLOW', fh is not None)
    if SKIRT_DROP:
        # the skirt's lower edge carried straight down by SKIRT_DROP (dims): the bottom outline's 2 mm skin, bored like the
        # skirt above it. It follows a hub with a taller centre, so the skirt covers the hub's rim as before
        _y0 = SL['y_bot'] + 0.3
        extrude(d, ysk(d, _y0, 'SKIRT_EXT', lambda s_: [s_.spline(EV.sleeve_section(_y0, 0.3)), s_.spline(EV.sleeve_section(_y0, 2.0))]),
                'SKIRT_EXT', SKIRT_DROP + 0.3, NY, lo=-1.0)
        try:      # only where the extension's skin reaches inside the skirt's bore; at 3 mm it does not, and the cut is empty
            yaw_rev(d, 'SKIRT_EXT_BORE', [(0, SL['y_bot'] - SKIRT_DROP - 1), (SL['bore_skirt'], SL['y_bot'] - SKIRT_DROP - 1), (SL['bore_skirt'], SL['y_bot'] + 0.2), (0, SL['y_bot'] + 0.2)], cut=True, )
        except SystemExit as e_:
            log('  SKIRT_EXT_BORE: nothing to cut (%s)' % e_)
    ym = (SEAT_Y[0] + SEAT_Y[1]) / 2
    # the joint face: the 0.5 mm from the sleeve's back (JZ0 + 0.5) down to the joint plane, over the bolted pad
    _py0 = min([SEAT_Y[0]] + [y_ - 4.0 for _, y_ in JOINT_PTS])   # r 47: the pad reaches down past the lower screw pair
    _pw = max([2 * JX] + [2 * (abs(x_) + 5.0) for x_, y_ in JOINT_PTS if (FORK_REV in ('optA', 'optC') or y_ < SEAT_Y[0])])
    _pt = 1.0 + 2.0 * JOINT_EXTRA
    if JOINT_EXTRA:
        _py0, _pw = _py0 - 2.5, _pw + 6.0
    if FORK_REV == 'optC':
        _pw = min(_pw, 68.5)   # stays 100% flush inside sleek p_top=1.25 sleeve while backing all 6 bolts
    extrude(d, zsk(d, JZ0 + _pt, 'JOINT_PAD', lambda s: s.rpoly(rect_pts((RX, (_py0 + SEAT_Y[1]) / 2, JZ0 + _pt), X, Y, _pw, SEAT_Y[1] - _py0), [4, 4, 4, 4])),
            'JOINT_PAD', _pt, NZ, lo=-1.0)
    if JOINT_GUSSET:
        def _wall_x(y_, side):
            q = [(a_[0], a_[2]) for a_ in EV.sleeve_section(y_, 2.0)]
            zc_ = JZ0 + _pt / 2
            xs_ = []
            for (x0, z0_), (x1, z1_) in zip(q, q[1:] + q[:1]):
                if (z0_ - zc_) * (z1_ - zc_) <= 0 and z0_ != z1_:
                    xs_.append(x0 + (x1 - x0) * (zc_ - z0_) / (z1_ - z0_))
            return (min(xs_) if side < 0 else max(xs_))
        yT, yB = _py0 + 0.3, _py0 + 0.3 - JOINT_GUSSET
        for sd_ in (-1, 1):
            xT, xB = _wall_x(yT, sd_), _wall_x(yB, sd_)
            g_ = [(xT + sd_ * 1.0, yT), (xT - sd_ * 6.0, yT), (xB - sd_ * 0.3, yB), (xB + sd_ * 1.0, yB)]
            log(f'  gusset {sd_:+d}: wall X offset {xT - RX:.1f} at Y {yT:.1f}, {xB - RX:.1f} at Y {yB:.1f}')
            extrude(d, zsk(d, JZ0 + _pt, f'JOINT_GUSSET_{"L" if sd_ < 0 else "R"}', lambda s, g_=g_: s.poly([(x_, y_, JZ0 + _pt) for x_, y_ in g_])),
                    f'JOINT_GUSSET_{"L" if sd_ < 0 else "R"}', _pt, NZ, lo=-1.0)
    if FB == '3':
        # FRONT BLEND 3, true wrap: ONE loft from the cuff's whole front half (+-90 deg about the yaw axis) at the seat top up
        # into the cheek's exact crowned section at Y 392 (and on inside the cheek), so cuff, skirt and cheek are one
        # surface. Then the drum's 2 mm envelope (everything within 59 of the roll axis, behind Z 38.5, below Y 392) and the
        # RS02 rear cap (r 34.5 below Y 367.3) are cut out: the wrap hugs the drum's underside with an even shut line.
        from shapely.geometry import Polygon as _Poly, Point as _Pt, LineString as _LS, box as _box
        H_ = _Poly(hull(0.0))

        def cheek_sec(y_, n=41):
            cut = H_.intersection(_LS([(RX - 100, y_), (RX + 100, y_)]))
            xa, xb = cut.bounds[0], cut.bounds[2]
            pts = []
            for i in range(n):
                x_ = xa + (xb - xa) * i / (n - 1)
                dd = H_.exterior.distance(_Pt(x_, y_))
                t_ = math.acos(max(-1.0, 1.0 - min(dd, fc['inset']) / fc['inset']))
                pts.append((x_, fc['z0'] + (fc['z1'] - fc['z0']) * math.sin(t_)))
            return pts + [(xb, z0), (xa, z0)]

        def cuff_front(y_, inset=0.0):
            P_ = _Poly([(q[0], q[2]) for q in EV.sleeve_section(y_, inset)]).buffer(0).intersection(_box(RX - 90, YZ, RX + 90, 90))
            return list(P_.exterior.coords)[:-1]

        def ring(pts, n=72):
            # matched by four anchors (top centre, outboard side, bottom centre, inboard side) so every station's points
            # correspond: the cuff's side runs to the cheek's side, not to a point on its crown (that made the waist)
            P_ = _Poly(pts).buffer(0)
            ex = P_.exterior
            if ex.is_ccw:
                ex = type(ex)(list(ex.coords)[::-1])
            L_ = ex.length
            zc = P_.centroid.y
            an = [ex.project(_Pt(q)) for q in ((RX, 300.0), (RX + 400.0, zc), (RX, -300.0), (RX - 400.0, zc))]
            out = []
            for k in range(4):
                a0, a1 = an[k], an[(k + 1) % 4]
                span = (a1 - a0) % L_
                out += [ex.interpolate((a0 + span * i / (n // 4)) % L_).coords[0] for i in range(n // 4)]
            return out
        rA, rB = ring(cuff_front(361.9, 0.06)), ring(cheek_sec(Y_CUT + 0.5))
        def lerp(t):
            # soft-start ease-out: leaves the cuff tangentially, then reaches the cheek's shape early, so the front skin
            # stays >= 4.4 mm above the drum cut (Z 38.5) where the drum's 59 circle widens (smoothstep left 0.7: slits)
            s_ = (1 - (1 - t) ** 2) * (lambda u: u * u * (3 - 2 * u))(min(1.0, t / 0.25))
            return [(a[0] + (b[0] - a[0]) * s_, a[1] + (b[1] - a[1]) * s_) for a, b in zip(rA, rB)]
        ys = [354.0, 357.5, 361.9, 364.0, 366.5, 369.0, 372.0, 375.0, 378.5, 382.0, 386.0, Y_CUT + 0.5, Y_CUT + 6.0]
        secs_ = []
        for i_, y_ in enumerate(ys):
            if y_ <= 361.9:
                pts = ring(cuff_front(y_, 0.12 if y_ < 361.0 else 0.06))
            elif y_ >= Y_CUT + 0.4:
                pts = ring(cheek_sec(y_))
            else:
                pts = lerp((y_ - 361.9) / (Y_CUT + 0.5 - 361.9))
            secs_.append(ysk(d, y_, f'WRAP_S{i_}', lambda s_, pts=pts, y_=y_: s_.spline([(x, y_, z) for x, z in pts])))
        loft(d, secs_, 'WRAP')
        # the drum's 2 mm envelope: within 59 of the roll axis, Z -31..38.5, below Y 392 (nothing else of the part is there)
        from shapely.geometry import box as _bx
        env = _Pt(RX, RY).buffer(59.0, 180).intersection(_bx(RX - 70, 300.0, RX + 70, Y_CUT))
        env_pts = [(x, y, -31.0) for x, y in list(env.exterior.coords)[:-1]]
        extrude(d, zsk(d, -31.0, 'DRUM_ENV', lambda s_: s_.poly(env_pts)), 'DRUM_ENV', 38.5 + 31.0, Z, cut=True, lo=-1.0)
        yaw_rev(d, 'WRAP_RS02_CLEAR', [(0, 361.0), (34.5, 361.0), (34.5, 367.3), (0, 367.3)], cut=True)
        if not NOACC and KEY_SLOT and YK:
            # the bore that ends under the drum stays; the one under the cheek (Z over 38) becomes a slot tilted back
            # KEY_SLOT_DEG from the screw's axis, 7 wide, out into the drum's envelope (cut on the plane X = the screw's)
            low = [a_ for a_ in RS02_ACCESS_ANG if ypt(36.5, a_, 0.0)[2] < 38.0]
            _ar = 3.9 if RS02_SEAT_FIX else 3.5      # with the washer seats: the bore and the slot pass a dia 7 washer on its screw
            _ya = SEAT_Y[1] - (RS02_SEAT_DEPTH if RS02_SEAT_FIX else 3.5)      # the access bore starts at the screw seat
            if low:
                extrude(d, ysk(d, _ya, 'RS02_ACCESS', lambda s_: [s_.circle(ypt(36.5, a_, _ya), _ar) for a_ in low]),
                        'RS02_ACCESS', 140.0, Y, cut=True, lo=-1.0)
            for a_ in [q for q in RS02_ACCESS_ANG if q not in low]:
                xk, _, zk = ypt(36.5, a_, 0.0)
                t_ = math.radians(KEY_SLOT_DEG)
                u_, n_ = (math.cos(t_), -math.sin(t_)), (math.sin(t_), math.cos(t_))      # (Y, Z): along the key, across it
                y0_ = SEAT_Y[1] - (RS02_SEAT_DEPTH - 1.5 if RS02_SEAT_FIX else 2.0)      # 1.5 above the screw seat either way: the slot's low corner stays off the seat
                pts = [(xk, y0_ + sy * _ar * n_[0] + L_ * u_[0], zk + sy * _ar * n_[1] + L_ * u_[1]) for sy, L_ in ((1, 0.0), (1, 46.0), (-1, 46.0), (-1, 0.0))]
                if KEY_ROUND:      # a round tunnel of the same clear width along the key's line, in place of the square-ended slot:
                    # the slot's flat end and long square corners stand 3.9 mm from the screw's axis, where the bolted case reads lowest
                    half = [(xk, y0_ + L_ * u_[0] + w_ * n_[0], zk + L_ * u_[1] + w_ * n_[1]) for L_, w_ in ((0.0, 0.0), (46.0, 0.0), (46.0, _ar), (0.0, _ar))]
                    revolve(d, xsk(d, xk, 'KEY_SLOT', lambda s_, half=half: (s_.poly(half), s_.cline(half[0], half[1]))), 'KEY_SLOT', cut=True)
                else:
                    extrude(d, xsk(d, xk, 'KEY_SLOT', lambda s_, pts=pts: s_.poly(pts)), 'KEY_SLOT', 2 * _ar, X, cut=True, mode=MID)
        elif not NOACC:
            extrude(d, ysk(d, SEAT_Y[1] - 3.5, 'RS02_ACCESS', lambda s_: [s_.circle(ypt(36.5, a_, SEAT_Y[1] - 3.5), 3.5) for a_ in RS02_ACCESS_ANG]),
                    'RS02_ACCESS', 140.0, Y, cut=True)
    elif FB:
        # FRONT BLEND: one loft from the cuff's own front (Y 356) into the cheek's exact crowned section at the flat cut
        # (Y 372), so the cheek runs down into the cuff as one surface. '1' plain: the cuff front from Z 40.5;
        # '2' wrap: from Z 24, so the bottom wraps round the cuff. Above Y 361 the chin keeps r >= 34.5 (RS02 rear cap,
        # r 32.5) and, where it is within 59 of the roll axis, Z >= 38.5 (2.5 off the drum's front).
        from shapely.geometry import Polygon as _Poly, Point as _Pt, LineString as _LS, box as _box
        z0_ = 40.5 if FB == '1' else 24.0
        H_ = _Poly(hull(0.0))

        def cheek_sec(y_, n=41):
            cut = H_.intersection(_LS([(RX - 100, y_), (RX + 100, y_)]))
            xa, xb = cut.bounds[0], cut.bounds[2]
            pts = []
            for i in range(n):
                x_ = xa + (xb - xa) * i / (n - 1)
                dd = H_.exterior.distance(_Pt(x_, y_))
                t_ = math.acos(max(-1.0, 1.0 - min(dd, fc['inset']) / fc['inset']))
                pts.append((x_, fc['z0'] + (fc['z1'] - fc['z0']) * math.sin(t_)))
            return pts + [(xb, z0), (xa, z0)]      # front crown left to right, then the back on the cheek's back face (Z 39)

        def cuff_sec(y_, zl):
            P_ = _Poly([(q[0], q[2]) for q in EV.sleeve_section(y_)]).buffer(0).intersection(_box(RX - 80, zl, RX + 80, 90))
            return list(P_.exterior.coords)[:-1]

        def ring(pts, n=60):
            P_ = _Poly(pts).buffer(0)
            ex = P_.exterior
            if ex.is_ccw:
                ex = type(ex)(list(ex.coords)[::-1])
            L_ = ex.length
            c0 = max(ex.coords, key=lambda q: q[1])
            d0 = ex.project(_Pt(c0))
            return [ex.interpolate((d0 + L_ * i / n) % L_).coords[0] for i in range(n)]
        r0, r3 = ring(cuff_sec(356.0, z0_)), ring(cheek_sec(Y_CUT + 0.5))
        lerp = lambda t: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(r0, r3)]
        # the drum rule (Z >= 38.5) only where the chin is within 59 of the roll axis: near the centre; the sides stay low
        # (they are what carries the cheek into the seat ring, as the lobes did)
        def drum_ok(pts, y_):
            out = []
            for x, z in pts:
                if math.hypot(x - RX, RY - y_) < 59.0:
                    z = max(z, 40.5)
                out.append((x, z))
            return out
        r1 = drum_ok(lerp(0.35), 361.5)
        r2 = drum_ok(lerp(0.65), 366.5)
        r4 = ring(cheek_sec(Y_CUT + 6.0))
        secs_ = []
        for i_, (y_, pts) in enumerate(((356.0, r0), (361.5, r1), (366.5, r2), (Y_CUT + 0.5, r3), (Y_CUT + 6.0, r4))):
            secs_.append(ysk(d, y_, f'CHIN_S{i_}', lambda s_, pts=pts, y_=y_: s_.spline([(x, y_, z) for x, z in pts])))
        loft(d, secs_, 'CHIN')
        # keep the RS02 rear cap clear (r 32.5 + 2 above the seat)
        yaw_rev(d, 'CHIN_RS02_CLEAR', [(0, 361.0), (34.5, 361.0), (34.5, 367.0), (0, 367.0)], cut=True)
        # chin root: the load path from the cheek into the seat ring, as the lobes carried it: a ring segment r 34.5-41 over the
        # front (40-140 deg) from the seat top to Y 367, inside the chin's outer surface (RS02 cap r 32.5 + 2; drum rule held)
        extrude(d, ysk(d, SEAT_Y[1], 'CHIN_ROOT', lambda s_: sector(s_, lambda r, a: ypt(r, a, SEAT_Y[1]), 34.5, 41.0, 40.0, 140.0, 2.0)),
                'CHIN_ROOT', 367.0 - SEAT_Y[1], Y, lo=-1.0)
        # driver access to the two front RS02 screws (64 / 104 deg), blocked by the cheek: Ø7 straight up, plugged flush after
        extrude(d, ysk(d, SEAT_Y[1] - 3.5, 'RS02_ACCESS', lambda s_: [s_.circle(ypt(36.5, a_, SEAT_Y[1] - 3.5), 3.5) for a_ in RS02_ACCESS_ANG]),
                'RS02_ACCESS', 140.0, Y, cut=True)
    # (the round-2 rear web is dropped: it sat 0.5 mm off the fork rear arm, carried no load and cost 6.5 g)
    # ---- cuts
    if SOLID and YK:
        log('  DOME_POCKETS: none (solid neck)')
    elif SOLID:
        extrude(d, zsk(d, z0 - 1, 'DOME_POCKETS', lambda s: [sector(s, lambda r, a: rpt(r, a, z0 - 1), dm['pocket_r'][0], dm['pocket_r'][1], a0, a1, 3.0)
                                                             for a0, a1 in dm['pockets'] if a0 < 200.0]), 'DOME_POCKETS', z1 - z0 - dm['back_t'] + 1, Z, cut=True)
    elif YK:
        # only the two lower pockets, kept inside the yoke's outline (today's 2.4 mm wall); the hub's head is solid
        extrude(d, zsk(d, z0 - 1, 'DOME_POCKETS', lambda s: [s.poly([(x, y, z0 - 1) for x, y in pk]) for pk in YKM.pockets()]),
                'DOME_POCKETS', z1 - z0 - dm['back_t'] + 1, Z, cut=True)
    else:
        extrude(d, zsk(d, z0 - 1, 'DOME_POCKETS', lambda s: [sector(s, lambda r, a: rpt(r, a, z0 - 1), dm['pocket_r'][0], dm['pocket_r'][1], a0, a1, 3.0)
                                                             for a0, a1 in dm['pockets']]), 'DOME_POCKETS', z1 - z0 - dm['back_t'] + 1, Z, cut=True)
    if SOLID:
        roll_rev(d, 'BOSS_ROOT', [(21.8, z0 + 0.3), (26.5, z0 + 0.3), (26.5, z0), (22.0, z0 - 4.5), (21.8, z0 - 4.5)])
    try:     # the sleeve's back is open toward the fork rear, so the notch may find nothing left to cut
        if SC47:
            raise SystemExit('closed ring: the exit runs inside it, no notch')
        _ynb = SL['y_bot'] - 1 - SKIRT_DROP
        extrude(d, ysk(d, _ynb, 'CUFF_NOTCH', lambda s: sector(s, lambda r, a: ypt(r, a, _ynb), cf['ri'] - 1, YZ - JZ0 + 3.0, cf['notch'][0], cf['notch'][1], 2.0)),
                'CUFF_NOTCH', Y_EX + 3 + WALL + 1.5 - _ynb, Y, cut=True)
    except SystemExit:
        log('  CUFF_NOTCH: nothing to cut (sleeve open at the back)')
    if SC:
        exit_bend(d, 'EXIT_BEND')
    extrude(d, ysk(d, SEAT_Y[0] - 1, 'SEAT_BORE', lambda s: s.circle((RX, SEAT_Y[0] - 1, YZ), SEAT_RI)), 'SEAT_BORE', 12, Y, cut=True)
    extrude(d, zsk(d, ROLL_OUT - 1, 'ROLL_BORE', lambda s: s.circle((RX, RY, ROLL_OUT - 1), 10.75)), 'ROLL_BORE', 30, Z, cut=True)
    extrude(d, zsk(d, ROLL_OUT - 1, 'OUT_HOLES', lambda s: [s.circle(rpt(15.2, 30 + 60 * k, ROLL_OUT - 1), 2.25) for k in range(6)]), 'OUT_HOLES', 30, Z, cut=True)
    # roll-output pins (C_LOAD_SHARE.md): three blind holes at 0 and +-120 deg on r 15.2, matching the RS03's plain locating
    # holes (official RS03 depth 7.0 mm); rev 2 cuts 7.5 mm deep for Ø4 x 12 chamfered steel pins (>= 2.5 mm bottom margin)
    _pin_d = 7.5 if FORK_REV in ('optA', 'optC') else 9.0
    extrude(d, zsk(d, ROLL_OUT - 1, 'PIN_HOLES', lambda s: [s.circle(rpt(15.2, 120.0 * k, ROLL_OUT - 1), 1.9) for k in range(3)]), 'PIN_HOLES', 1.0 + _pin_d, Z, cut=True)
    extrude(d, zsk(d, CAP_FLOOR - 2, 'OUT_CB', lambda s: [s.circle(rpt(15.2, 30 + 60 * k, CAP_FLOOR - 2), 4.25) for k in range(6)]), 'OUT_CB', 10, Z, cut=True)
    extrude(d, zsk(d, CAP_FLOOR, 'CAP_RECESS', lambda s: s.circle((RX, RY, CAP_FLOOR), 24.0)), 'CAP_RECESS', 8, Z, cut=True)
    if LOOK in IB_OPEN:
        # IN-BETWEEN LOOK mock-ups (2026-11-14, pictures only): the fork front's face opened above the hub so the roll motor's
        # face shows dark behind it. Cut from in front of the crown back to Z 38.5 (the plate's back is Z 39, the drum's lip
        # ends at Z 36). The hub (r 26.5: output screws, pins, cap recess) and the lower cheek down to the sleeve stay whole.
        zc_ = 53.0
        extrude(d, zsk(d, zc_, 'IB_OPEN', lambda s: [sector(s, lambda r, a: rpt(r, a, zc_), ri_, ro_, a0_, a1_, rc_) for ri_, ro_, a0_, a1_, rc_ in IB_OPEN[LOOK]]),
                'IB_OPEN', zc_ - 38.5, NZ, cut=True)
    extrude(d, ysk(d, SEAT_Y[0] - 5, 'RS02_HOLES', lambda s: [s.circle(ypt(36.5, a, SEAT_Y[0] - 5), 2.0 if (FORK_REV == 'optA' and abs(a - 104.0) < 0.5) else 1.8) for a in RS02_SCREWS]), 'RS02_HOLES', 30, Y, cut=True)
    if RS02_SEAT_FIX:
        # the screw seats for M3 washers on a thicker floor: seat 2.0 mm below SEAT_Y[1] (floor 8.04 mm),
        # flat to r 3.5, then R into counterbore wall. With FORK_REV=optA the 104 deg pocket roof is raised +18 mm (F-03).
        ys_ = SEAT_Y[1] - RS02_SEAT_DEPTH
        for i_, a in enumerate(RS02_SCREWS):
            cx, _, cz = ypt(36.5, a, 0.0)
            with Sk(d, plane(d, 'Z', cz, f'P_RS02_CB{i_}'), f'RS02_CB{i_}') as s_:
                sm_ = d.SketchManager
                Pt = lambda dx_, y_: s_.p((cx + dx_, y_, cz))
                rr_ = RS02_SEAT_R_CHEEK if a in RS02_ACCESS_ANG else (0.5 if FORK_REV == 'optC' else 1.0)      # keeps r=36.5+4.0=40.5 clear of CUFF top round (0 non-manifold edges)
                ch_ = 18.0 if (FORK_REV == 'optA' and abs(a - 104.0) < 0.5) else 10.0
                A_, B_, C_, D_, E_ = Pt(0.0, ys_), Pt(3.5, ys_), Pt(3.5 + rr_, ys_ + rr_), Pt(3.5 + rr_, ys_ + ch_), Pt(0.0, ys_ + ch_)
                M_ = Pt(3.5 + rr_ * math.sqrt(0.5), ys_ + rr_ - rr_ * math.sqrt(0.5))      # the fillet's mid point: a three-point arc has one way round only
                for u_, v_ in ((A_, B_), (C_, D_), (D_, E_), (E_, A_)):
                    sm_.CreateLine(u_[0], u_[1], 0, v_[0], v_[1], 0)
                sm_.Create3PointArc(B_[0], B_[1], 0, C_[0], C_[1], 0, M_[0], M_[1], 0)
                s_.cline((cx, ys_ - 5.0, cz), (cx, ys_ + ch_ + 5.0, cz))
            try:
                revolve(d, s_.feat, f'RS02_CB{i_}', cut=True, lo=0.5)
            except SystemExit as e_:      # a seat on the ring's top with nothing standing beside it: no cut to make
                log(f'  RS02_CB{i_}: nothing to cut ({e_})')
    else:
        extrude(d, ysk(d, SEAT_Y[1] - 3.5, 'RS02_CB', lambda s: [s.circle(ypt(36.5, a, SEAT_Y[1] - 3.5), 3.3) for a in RS02_SCREWS]), 'RS02_CB', 10, Y, cut=True)
    if FORK_REV == 'optC':
        # Option C (+40 deg re-clock -> 268 deg in-use socket): low Phillips-screw relief around both sockets (r 40.5, Y 350.9..355.8),
        # compact upper pocket for unused 88 deg socket (r 38.8, Y 355..362 -> >= 4.6 mm front cuff wall), solid 2.8 mm bridge above
        # rear plug bay (Y 362.0..364.8, extended to r 34.5 RS02 rear-cap clear so zero thin roof slivers remain), and straight-through
        # 18 x 10 mm rear plug bay along -Z with flat top at Y 362.0 (clears SEAT_Y[1]=361.9 cleanly inside r < 34.5).
        extrude(d, zsk(d, JZ0, 'PLUG_BRIDGE', lambda s_: s_.rpoly(rect_pts((RX - 4.0, 363.2, JZ0), X, Y, 28.0, 3.2), [1.2] * 4)),
                'PLUG_BRIDGE', 21.5, Z, lo=-1.0)
        yaw_rev(d, 'PLUG_BRIDGE_RS02_CLEAR', [(0, 361.5), (34.5, 361.5), (34.5, 366.0), (0, 366.0)], cut=True)
        extrude(d, ysk(d, SEAT_Y[0] - 1, 'SOCKETS_LOW', lambda s: [sector(s, lambda r, a: ypt(r, a, SEAT_Y[0] - 1), 30.0, 40.5, a0, a1, 1.5) for a0, a1 in SOCKET_POCKETS]),
                'SOCKETS_LOW', 6.8, Y, cut=True)
        extrude(d, ysk(d, SEAT_Y[0] + 3.0, 'SOCKETS_HI', lambda s: sector(s, lambda r, a: ypt(r, a, SEAT_Y[0] + 3.0), 30.0, 38.8, 66.0, 102.0, 1.5)),
                'SOCKETS_HI', 7.2, Y, cut=True)
        extrude(d, zsk(d, JZ0 - 0.6, 'PLUG_BAY', lambda s_: s_.rpoly(rect_pts((RX - 4.0, 357.0, JZ0 - 0.6), X, Y, 18.0, 10.0), [1.5, 1.5, 0.0, 0.0])),
                'PLUG_BAY', 24.0, Z, cut=True)
    elif FORK_REV == 'optA':
        # Option A (228 deg clocking): open-top plug pocket (zero 0.8 mm enclosed roof) + over-deck lead channel clear of M4 inserts
        extrude(d, ysk(d, SEAT_Y[0] - 1, 'SOCKETS', lambda s: [sector(s, lambda r, a: ypt(r, a, SEAT_Y[0] - 1), 30.0, 40.5, a0, a1, 1.5) for a0, a1 in SOCKET_POCKETS]),
                'SOCKETS', 10.5, Y, cut=True)
        from shapely.geometry import Polygon as _Pg, box as _bx2
        a_ = math.radians(228.0); u_, v_ = (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_))
        pg = _Pg([(r_ * u_[0] + w_ * v_[0], r_ * u_[1] + w_ * v_[1]) for r_, w_ in ((36.0, -9.0), (53.0, -9.0), (53.0, 9.0), (36.0, 9.0))])
        pg = pg.intersection(_bx2(-80.0, -39.5, 80.0, 80.0))
        pc = [(RX + x_, 352.5, YZ + z_) for x_, z_ in list(pg.exterior.coords)[:-1]]
        extrude(d, ysk(d, 352.5, 'PLUG_CHANNEL', lambda s_: s_.poly(pc)), 'PLUG_CHANNEL', 12.5, Y, cut=True)
        extrude(d, ysk(d, 359.5, 'TAP_DECK', lambda s: sector(s, lambda r, a: ypt(r, a, 359.5), 40.5, 48.5, -148.0, -82.0)),
                'TAP_DECK', 6.0, Y, cut=True)
        tz = YZ - 41.0
        extrude(d, zsk(d, tz, 'TAP_LINK', lambda s: s.poly(rect_pts((RX - 4.0, 362.0, tz), X, Y, 10.0, 5.0))), 'TAP_LINK', tz - RZ, NZ, cut=True, lo=-1.0)
    else:
        extrude(d, ysk(d, SEAT_Y[0] - 1, 'SOCKETS', lambda s: [sector(s, lambda r, a: ypt(r, a, SEAT_Y[0] - 1), 30.0, 40.5, a0, a1, 1.5) for a0, a1 in SOCKET_POCKETS]),
                'SOCKETS', 10, Y, cut=True)
        extrude(d, ysk(d, TAP_Y[0], 'TAP_ARC', lambda s: sector(s, lambda r, a: ypt(r, a, TAP_Y[0]), 40.5, 47.5, -168, -94)), 'TAP_ARC', TAP_Y[1] - TAP_Y[0], Y, cut=True)
        tz = YZ - 41.0
        extrude(d, zsk(d, tz, 'TAP_LINK', lambda s: s.poly(rect_pts((RX - 4.0, sum(TAP_Y) / 2, tz), X, Y, 7.0, 6.0))), 'TAP_LINK', tz - RZ, NZ, cut=True)
        if RS02_RECLOCK:
            from shapely.geometry import Polygon as _Pg, box as _bx2
            a_ = math.radians(228.0); u_, v_ = (math.cos(a_), math.sin(a_)), (-math.sin(a_), math.cos(a_))
            pg = _Pg([(r_ * u_[0] + w_ * v_[0], r_ * u_[1] + w_ * v_[1]) for r_, w_ in ((36.0, -8.25), (50.0, -8.25), (50.0, 8.25), (36.0, 8.25))])
            pg = pg.intersection(_bx2(-80.0, -39.4, 80.0, 80.0))
            pc = [(RX + x_, 353.9, YZ + z_) for x_, z_ in list(pg.exterior.coords)[:-1]]
            extrude(d, ysk(d, 353.9, 'PLUG_CHANNEL', lambda s_: s_.poly(pc)), 'PLUG_CHANNEL', 361.1 - 353.9, Y, cut=True)
    if os.environ.get('PLUG_POCKET') == 'a':      # mock-up only: the power leads' bend does not fit under the drum at the worst-credible plug height (plug_pocket/README.md)
        # PLUG POCKET (a) mock-up (look-options/plug_pocket): a hidden column straight up from the 173 deg RS02 socket, inside
        # the wall (2-4 mm to the outer skin), opening only into the drum-facing surface: room for the XT30(2+2)-F pushed
        # down from above and its lead's U-turn into the socket pocket and tap
        extrude(d, ysk(d, 360.0, 'PLUG_COLUMN', lambda s_: sector(s_, lambda r, a: ypt(r, a, 360.0), 30.5, 41.0, 159.0, 187.0, 2.0)),
                'PLUG_COLUMN', 374.0 - 360.0, Y, cut=True)
    if LOOK == 'c':
        # LOOK c: the arm's front/back seam (upper_arm_organic_front/back split plane through the yaw axis, seen on the arm's
        # outboard and inboard sides) carried up the cuff as a 1.0 x 0.6 mm shut line at yaw 0 and 180 deg
        prof = []
        for y_ in np.arange(EV.SLEEVE['y_bot'], SEAT_Y[1] - 4.0 + 0.01, 1.0):
            prof.append(y_)
        pl0 = plane(d, 'Z', YZ, 'P_Z_YZ')
        with Sk(d, pl0, 'SEAM_LINES') as s_:
            for sg, a_ in ((1, 0.0), (-1, 180.0)):
                inner = [(RX + sg * (EV.sleeve_r(a_, y_) - 0.6), y_, YZ) for y_ in prof]
                outer = [(RX + sg * (EV.sleeve_r(a_, y_) + 3.0), y_, YZ) for y_ in prof[::-1]]
                s_.poly(inner + outer)
        extrude(d, s_.feat, 'SEAM_LINES', 1.0, (0, 0, 1), cut=True, mode=MID)
    # insert bosses inside the sleeve's hollow, from the joint face 12.0 mm in (>= 2.8 mm floor behind 9.2 mm insert bores;
    # optC starts flush at JZ0 with r=4.6 mm so the outer -30.8 mm boss keeps >= 1.80 mm radial wall right at Z=JZ0 while staying >= 2.8 mm inside the sleeve)
    _boss_pts = JOINT_PTS if FORK_REV in ('optA', 'optC') else JOINT_PTS[2:]
    _boss_z0 = JZ0 if FORK_REV == 'optC' else (JZ0 + 0.5)
    _boss_r = 4.6 if FORK_REV == 'optC' else 4.5
    _boss_d = 12.0 if FORK_REV == 'optC' else (11.5 if FORK_REV == 'optA' else 11.0)
    _ins_d = 10.2 if FORK_REV in ('optA', 'optC') else 12.0   # starts at JZ0 - 1 -> 9.2 mm deep (M4 x 8.1 + 1.1 mm melt pocket)
    for i_, (dx, jy) in enumerate(_boss_pts):
        extrude(d, zsk(d, _boss_z0, f'INSERT_BOSS_{i_}', lambda s, dx=dx, jy=jy: s.circle((RX + dx, jy, _boss_z0), _boss_r)),
                f'INSERT_BOSS_{i_}', _boss_d, Z, lo=-1.0)
    extrude(d, zsk(d, JZ0 - 1, 'JOINT_INSERTS', lambda s: [s.circle((RX + dx, jy, JZ0 - 1), 2.8) for dx, jy in JOINT_PTS]),
            'JOINT_INSERTS', _ins_d, Z, cut=True)
    return finish_part(d, 'fork_front')


# ====================================================================================================== fork rear cheek
def build_fork_rear():
    d = new_part(OUT / f"{NAMES['fork_rear']}.SLDPRT")
    roll_rev(d, 'CHEEK', [(0, JZ0), (CHEEK_R, JZ0), (CHEEK_R, BACK_Z), (0, BACK_Z)], [0, 1.0, 6.0, 0])   # DRESSED 2: R6 back edge (arm drum R7)
    extrude(d, zsk(d, HOUSE_Z0, 'HOUSING', lambda s: s.circle((RX, RY, HOUSE_Z0), HOUSE_R)), 'HOUSING', HOUSE_Z0 - JZ0, NZ)
    # STOP REV 2: a pad on the housing under the tooth (sector outside the housing's r 33, between the housing face and
    # the joint plane, so nothing outside the present outline changes)
    _ss = STOP_SLOT
    extrude(d, zsk(d, HOUSE_Z0, 'STOP_PAD', lambda s: sector(s, lambda r, a: rpt(r, a, HOUSE_Z0), _ss['pad_r'][0] - 1.0, _ss['pad_r'][1],
                                                            _ss['tooth_angle'] - _ss['pad_half'], _ss['tooth_angle'] + _ss['pad_half'], _ss['pad_corner'])),
            'STOP_PAD', HOUSE_Z0 - JZ0, NZ)
    # SLEEVE: above the cuff the arm is the D-section loft; from the cuff top down it is the rear half of the sleeve
    # outline the fork front's cuff shares (envelope.SLEEVE), so cuff and arm read as one surface split at the joint plane
    import envelope as EV
    SL = EV.SLEEVE
    asecs = []

    def clip_sk(y_, side, inset=0.0, top=0.0, nm='', zc=None):
        def drw(s_):
            pts = EV.sleeve_clip(y_, side, inset, top, zc=zc)
            if side == 'rear':
                pts = pts[::-1]
            s_.spline(pts, closed=False)
            s_.line(pts[-1], pts[0])
        return ysk(d, y_, nm, drw)
    rst = ((SL['y_bot'], 0.8, 0.0), (SL['y_bot'] + 1.2, 0.25, 0.0), (320.0, 0.0, 0.0), (325.0, 0.0, 0.0), (330.0, 0.0, 0.0), (335.0, 0.0, 0.0), (340.0, 0.0, 0.0), (344.0, 0.0, 0.0), (348.0, 0.0, 0.0), (352.0, 0.0, 0.0),
           (356.0, 0.0, 0.0), (358.5, 0.0, 0.8), (360.5, 0.0, 2.0), (SEAT_Y[1], 0.0, SL['top_round']))
    if SC47:      # the fork rear starts on the ring's flat top
        rst = [(Y_SPLIT, 0.0, 0.0)] + [q for q in rst if q[0] > Y_SPLIT + 1.0]
    for i, (y_, k_, top_) in enumerate(rst):
        asecs.append(clip_sk(y_, 'rear', k_, top_, f'SLEEVE_R{i}'))
    for i, (y_, cx_, w_, dp_) in enumerate(EV.ARM_STATIONS[:2][::-1]):
        def drw(s_, y_=y_, cx_=cx_, w_=w_, dp_=dp_):
            pts = EV.arm_section(y_, cx_, w_, dp_)
            s_.spline(pts, closed=False)
            s_.line(pts[-1], pts[0])
        asecs.append(ysk(d, y_, f'ARM_S{i}', drw))
    loft(d, asecs, 'ARM')
    ym = (SEAT_Y[0] + SEAT_Y[1]) / 2
    # SMOOTH: the stop tooth on the housing's front face runs in the cap's arc slot (2 mm all round, contact at the stops)
    ss = STOP_SLOT
    extrude(d, zsk(d, HOUSE_Z0, 'STOP_TOOTH', lambda s: sector(s, lambda r, a: rpt(r, a, HOUSE_Z0), ss['tooth_r'][0], ss['tooth_r'][1],
                                                               ss['tooth_angle'] - ss['tooth_half'], ss['tooth_angle'] + ss['tooth_half'], 0.8)),
            'STOP_TOOTH', (ss['z_floor'] - 2.0) - HOUSE_Z0, Z)
    def _in_root(p):
        r_ = math.hypot(p[0] - RX, p[1] - RY)
        a_ = math.degrees(math.atan2(p[1] - RY, p[0] - RX)) % 360.0
        return abs(p[2] - HOUSE_Z0) < 0.05 and ss['tooth_r'][0] - 0.6 < r_ < ss['tooth_r'][1] + 0.6 and abs(a_ - ss['tooth_angle']) < ss['tooth_half'] + 2.0
    fillet(d, edges_where(d, _in_root), [ss['root_r'], 1.0], 'TOOTH_ROOT')
    # the hollow stops 1.6 short of the joint plane: a front plate, so the skin does not run out to a knife edge where the
    # outline meets the plane at a shallow angle (the cable channel cuts through the plate where the cables pass)
    # front plate at the joint: 1.6 as first built. With the thicker counterbore floors (JOINT_FLOOR over 3) it is at least
    # 0.4 more than the floor, so every screw head seats on solid plate: as first built the hollow reached under the lower
    # pair's counterbores, the head sat partly on the 1.6 mm plate, and the floor plane touched the hollow along an edge
    _plate = max(1.6 + JOINT_EXTRA, JOINT_FLOOR + 0.4) if JOINT_FLOOR > 3.0 else 1.6 + JOINT_EXTRA
    hy = [y_ for y_ in ((Y_SPLIT - 0.5, 344.0, 349.0) if SC47 else (SL['y_bot'] + 2.0, 322.0, 330.0, 338.0, 344.0, 349.0)) if min(q[2] for q in EV.sleeve_section(y_, 2.0)) < JZ0 - _plate - 1.0]
    hs = [clip_sk(y_, 'rear', 2.0, 0.0, f'SLEEVE_R_IN{i}', zc=JZ0 - _plate) for i, y_ in enumerate(hy)]   # SIDE CENTRE: the thin bottom stays solid
    d.ClearSelection2(True)
    for k in hs:
        k.Select2(True, 1)
    v0 = vol(d)
    fh = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
    d.ForceRebuild3(False)
    log('  SLEEVE_R_HOLLOW', fh is not None, round(v0 - vol(d), 1))
    # ---- cuts
    roll_rev(d, 'SEAT', [(0, HOUSE_Z0 + 1), (BRG_SEAT_R, HOUSE_Z0 + 1), (BRG_SEAT_R, BRG_LIP_Z), (BRG_LIP_R, BRG_LIP_Z), (BRG_LIP_R, RZ), (0, RZ)],
             [0, 0, 0, 0, 3.0 if DRUM_REV == 'C' else 0, 0], cut=True)
    # flat-topped teardrop over the housing bore (the fork rear prints upright, so the bore's top is an overhang): 45 deg
    # flanks tangent to the bore, cut flat 0.4 above it
    _t, _f = BRG_SEAT_R / math.sqrt(2), BRG_SEAT_R * math.sqrt(2) - (BRG_SEAT_R + 0.4)
    extrude(d, zsk(d, HOUSE_Z0 + 1, 'SEAT_TEARDROP', lambda s_: s_.poly([(RX - _t, RY + _t, HOUSE_Z0 + 1), (RX - _f, RY + BRG_SEAT_R + 0.4, HOUSE_Z0 + 1),
                                                                          (RX + _f, RY + BRG_SEAT_R + 0.4, HOUSE_Z0 + 1), (RX + _t, RY + _t, HOUSE_Z0 + 1), (RX, RY, HOUSE_Z0 + 1)])),
            'SEAT_TEARDROP', (HOUSE_Z0 + 1) - BRG_LIP_Z, NZ, cut=True, lo=-1.0)
    zc = RZ + PH / 2 + CH_DZ
    ch_lo = (Y_EX + SC_BEND_R) if SC else (Y_EX - 3.0)       # SIDE CENTRE: the straight run stops where the bend starts
    extrude(d, zsk(d, zc, 'CH_P', lambda s: s.rpoly(rect_pts((RX + P_OFF + CH_DX, (RY + 9.0 + ch_lo) / 2, zc), X, Y, PW, RY + 9.0 - ch_lo), [1] * 4)),
            'CH_P', PH, NZ, cut=True)
    zc = RZ + SH / 2 + CH_DZ
    sig_end = SEAT_Y[0] + WALL

    def ch_s(s):
        s.rpoly(rect_pts((RX + S_OFF + CH_DX, (RY + 9.0 + sig_end) / 2, zc), X, Y, SW, RY + 9.0 - sig_end), [1] * 4)
    extrude(d, zsk(d, zc, 'CH_S', ch_s), 'CH_S', SH, NZ, cut=True)
    if FR_JOIN_H > 6.0:
        # the opening between the signal and the power channel taller, so the dividing wall ends higher and the signal wires
        # cross over a longer run (OPEN_ASSUMPTIONS item 47); the wall's end sloped, higher on the signal side
        x0_ = RX + CH_DX
        extrude(d, zsk(d, zc, 'CH_JOIN', lambda s: s.poly([(x0_, sig_end, zc), (x0_ + 6.0, sig_end, zc), (x0_ + 6.0, sig_end + FR_JOIN_H, zc), (x0_, sig_end + FR_JOIN_H - 4.0, zc)])),
                'CH_JOIN', SH, NZ, cut=True)
    else:
        extrude(d, zsk(d, zc, 'CH_JOIN', lambda s: s.poly(rect_pts((RX + 3.0 + CH_DX, sig_end + 3.0, zc), X, Y, 6.0, 6.0))), 'CH_JOIN', SH, NZ, cut=True)
    if SC:
        exit_bend(d, 'EXIT_BEND')
    else:
        extrude(d, zsk(d, RZ - 3.0, 'EXIT_CH', lambda s: s.poly(rect_pts((RX - 6.0 + CH_DX, Y_EX, RZ - 3.0), X, Y, 16.0, 6.0))), 'EXIT_CH', (YZ - 37.0) - RZ + 3.0 + 1, Z, cut=True, lo=-1.0)
    if FR_TIE_BAR:
        _tb = 3.0 if FORK_REV in ('optA', 'optC') else 2.0
        xb_ = RX + P_OFF + CH_DX + 3.4
        z_tb0 = (BACK_Z + 0.5) if DRUM_REV == 'C' else -57.4
        extrude(d, ysk(d, 340.0, 'TIE_BAR', lambda s: s.poly([(xb_ - _tb / 2, 340.0, z_tb0), (xb_ + _tb / 2, 340.0, z_tb0), (xb_ + _tb / 2, 340.0, -47.0), (xb_ - _tb / 2, 340.0, -47.0)])),
                'TIE_BAR', _tb, Y, lo=0.5)
    # joint bosses through the sleeve's hollow, from the joint plane back to 1 mm inside the outline
    _jb_r = 5.6 if FORK_REV in ('optA', 'optC') else 4.5
    for i_, (dx, jy) in enumerate(JOINT_PTS[2:]):
        _sec = EV.sleeve_section(jy, 0.0, 0.0, 720)
        zs_ = [q[2] for q in _sec if abs(q[0] - (RX + dx)) <= _jb_r and q[2] < JZ0]
        if zs_:
            z_end = max(zs_) + 1.0
            if JZ0 - z_end > 0.5:
                extrude(d, zsk(d, JZ0, f'JOINT_BOSS_{i_}', lambda s, dx=dx, jy=jy, r_=_jb_r: s.circle((RX + dx, jy, JZ0), r_)), f'JOINT_BOSS_{i_}', JZ0 - z_end, NZ, lo=-1.0)
    extrude(d, zsk(d, BACK_Z - 4, 'JOINT_HOLES', lambda s: [s.circle((RX + dx, jy, BACK_Z - 4), 2.25) for dx, jy in JOINT_PTS]), 'JOINT_HOLES', SHH + 5, Z, cut=True)
    # counterbores one at a time: inner pair 5.5 behind JZ0, lower pair JOINT_FLOOR (4.0), outer pair 3.5 in FORK_REV (recessed cleanly)
    for dx, jy in JOINT_PTS:
        nm_ = f'JOINT_CB_{dx:+.0f}_{jy:.0f}'.replace('+', 'p').replace('-', 'm')
        if FORK_REV in ('optA', 'optC'):
            zf_ = JZ0 - (5.5 if abs(dx) < 25 and jy > 350 else (3.5 if abs(dx) >= 25 else JOINT_FLOOR))
        else:
            zf_ = JZ0 - (5.5 if abs(dx) < 20 else JOINT_FLOOR)
        try:
            if os.environ.get('JOINT_CAPS'):
                extrude(d, zsk(d, BACK_Z - 4, nm_, lambda s, dx=dx, jy=jy: [s.circle((RX + dx, jy, BACK_Z - 4), 4.0), s.circle((RX + dx, jy, BACK_Z - 4), 3.7)]),
                        nm_, 1.0 + (max(q[2] for q in EV.sleeve_section(jy, 0.0, 0.0, 720) if abs(q[0] - (RX + dx)) <= 4.0 and q[2] < JZ0) - (BACK_Z - 4)), Z, cut=True)
            else:
                extrude(d, zsk(d, BACK_Z - 4, nm_, lambda s, dx=dx, jy=jy: s.circle((RX + dx, jy, BACK_Z - 4), 4.0)), nm_, zf_ - (BACK_Z - 4), Z, cut=True)
        except SystemExit as e_:
            log(f'  {nm_} failed: {e_}')
    if FORK_REV == 'optC':
        # Wide 18 x 10 mm direct port from fork-front rear plug bay straight into CH_P + CH_JOIN (M13 cavity)
        extrude(d, zsk(d, JZ0 + 0.5, 'TAP_LINK', lambda s: s.rpoly(rect_pts((RX - 4.0, 357.0, JZ0 + 0.5), X, Y, 18.0, 10.0), [1.5] * 4)),
                'TAP_LINK', JZ0 + 0.5 - RZ, NZ, cut=True, lo=-1.0)
    elif FORK_REV == 'optA':
        extrude(d, zsk(d, JZ0 + 0.5, 'TAP_LINK', lambda s: s.poly(rect_pts((RX - 4.0, 362.0, JZ0 + 0.5), X, Y, 10.0, 5.0))),
                'TAP_LINK', JZ0 + 0.5 - RZ, NZ, cut=True, lo=-1.0)
    else:
        tz = YZ - 41.0
        extrude(d, zsk(d, JZ0 + 0.5, 'TAP_LINK', lambda s: s.poly(rect_pts((RX - 4.0, sum(TAP_Y) / 2, JZ0 + 0.5), X, Y, 7.0, 6.0))), 'TAP_LINK', JZ0 + 0.5 - RZ, NZ, cut=True, lo=-1.0)
    # (YAW_CLEAR, the r 41.5 cylinder, no longer touches the fork rear: everything of it is behind the joint plane)
    # DRESSED: soft back edges
    fillet(d, edges_where(d, lambda p: abs(p[2] - BACK_Z) < 0.05 and np.hypot(p[0] - (RX + 30), p[1] - 357) > 6.0 and np.hypot(p[0] - (RX - 30), p[1] - 357) > 6.0), [3.0, 2.0, 1.5], 'BACK_ROUND')
    return finish_part(d, 'fork_rear')


# ==================================================================================================== fork press-in cap
def build_fork_cap():
    d = new_part(OUT / f"{NAMES['fork_cap']}.SLDPRT")
    z0 = CAP_FLOOR
    zt = FRONT_CROWN['z1'] - 1.5           # recessed 1.5 below the crown at its rim, like the arm's caps
    roll_rev(d, 'CAP', [(0, z0), (23.8, z0), (23.8, zt - 1.0), (18.0, zt), (0, zt + 0.8)], [0, 0.4, 1.0, 6.0, 0])
    return finish_part(d, 'fork_cap')


# ========================================================================================================== pitch cover
def feed_outline(xa, xc, yr, y0, y1, h, z):
    """Closed L/J outline (plane Z = z) of a duct of half-thickness h: up at X xa from y0 to the run at Y yr, along +X to
    xc, up to y1."""
    return [(xa - h, y0, z), (xa + h, y0, z), (xa + h, yr - h, z), (xc + h, yr - h, z), (xc + h, y1, z), (xc - h, y1, z),
            (xc - h, yr + h, z), (xa - h, yr + h, z)]


def feed_ramp(xa, xc, y0, ym0, ym1, y1, h, z):
    """Smooth ~14 deg diagonal chute (Rev C, F-14): shared bend knees (ym0, ym1) keep uniform 2.4 mm walls."""
    return [(xa - h, y0, z), (xa + h, y0, z), (xa + h, ym0, z), (xc + h, ym1, z), (xc + h, y1, z),
            (xc - h, y1, z), (xc - h, ym1, z), (xa - h, ym0, z)]


def build_cover():
    d = new_part(OUT / f"{NAMES['cover']}.SLDPRT")
    c = COVER
    f = FEED
    pitch_rev(d, 'WALLS', [(c['in_'][0], c['back_x'][0]), (c['out'][1], c['back_x'][0]), (c['out'][1], c['x1']), (c['out'][0], c['x1']),
                           (c['out'][0], c['back_x'][1]), (c['in_'][1], c['back_x'][1]), (c['in_'][1], c['in_x1']), (c['in_'][0], c['in_x1'])],
              [0.5, 3.0, 1.19, 1.19, 1.5, 1.5, 0.9, 0.9])     # DRESSED: full round on the exposed rim (clean band)
    # fixing tabs (placeholders): local 5 mm pads on the back wall, M5 clearance, screws from outboard into T-nuts
    bx = c['back_x'][0]
    extrude(d, xsk(d, c['back_x'][1], 'TABS', lambda s: [s.circle((c['back_x'][1], y, z), 7.0) for y, z in COVER_TABS]), 'TABS', 5.0 - (c['back_x'][1] - bx), X)
    extrude(d, xsk(d, bx - 1, 'TAB_HOLES', lambda s: [s.circle((bx - 1, y, z), 2.75) for y, z in COVER_TABS]), 'TAB_HOLES', 8.0, X, cut=True)
    # bottom feed (FEED_*): Rev C uses a gentle ~14 deg diagonal chute (flat X=75 bed face, >= R25 bend radius, clear of torso 20A fuse)
    ytop = RY - math.sqrt(max(1.0, c['out'][0] ** 2 - (abs(f['z']) + SHW / 2) ** 2)) + 1.5 if DRUM_REV == 'C' else RY - c['out'][0] - 0.3
    h2 = SHH / 2
    xa, xc, yr = f['x_rise'], f['x_up'], f['y_run']
    if DRUM_REV == 'C':
        ym0, ym1 = f['y0'] + 10.0, 342.0
        extrude(d, zsk(d, f['z'] - SHW / 2, 'FEED_SHELL', lambda s: s.rpoly(feed_ramp(xa, xc, f['y0'], ym0, ym1, ytop, h2, f['z'] - SHW / 2), [0, 0, 18, 18, 0, 0, 18, 18])),
                'FEED_SHELL', SHW, Z)
        # Trim chute flush with inner circular pitch channel wall (r <= c['out'][0])
        pitch_rev(d, 'FEED_TRIM', [(c['in_'][1] + 0.5, c['back_x'][1] + 0.5), (c['out'][0], c['back_x'][1] + 0.5),
                                   (c['out'][0], c['x1'] + 0.5), (c['in_'][1] + 0.5, c['x1'] + 0.5)], cut=True)
        for nm, off, w, h in (('POWER', P_OFF, PW, PH), ('SIGNAL', S_OFF, SW, SH)):
            z0 = f['z'] + off - w / 2
            extrude(d, zsk(d, z0, f'FEED_{nm}', lambda s, h=h, z0=z0: s.rpoly(feed_ramp(xa, xc, f['y0'] - 1, ym0, ym1, ytop + 4.0, h / 2, z0), [0, 0, 18, 18, 0, 0, 18, 18])),
                    f'FEED_{nm}', w, Z, cut=True)
        # Round mouth edges where diagonal chute opens into the circular pitch loop (zero sharp 90 deg rub edges!)
        mouth_e = edges_where(d, lambda p: 82.0 < p[0] < 100.0 and 347.0 < p[1] < 362.0 and (f['z'] - SHW / 2 - 1.0) < p[2] < (f['z'] + SHW / 2 + 1.0))
        fillet(d, mouth_e, [3.0, 2.0, 1.2], 'FEED_MOUTH_ROUND')
    else:
        extrude(d, zsk(d, f['z'] - SHW / 2, 'FEED_SHELL', lambda s: s.rpoly(feed_outline(xa, xc, yr, f['y0'], ytop, h2, f['z'] - SHW / 2), [0, 0, 4, 6, 0, 0, 4, 6])),
                'FEED_SHELL', SHW, Z)
        for nm, off, w, h in (('POWER', P_OFF, PW, PH), ('SIGNAL', S_OFF, SW, SH)):
            z0 = f['z'] + off - w / 2
            extrude(d, zsk(d, z0, f'FEED_{nm}', lambda s, h=h, z0=z0: s.rpoly(feed_outline(xa, xc, yr, f['y0'] - 1, ytop + 6.0, h / 2, z0), [0, 0, 2, 4, 0, 0, 2, 4])),
                    f'FEED_{nm}', w, Z, cut=True)
    return finish_part(d, 'cover', dict(Note='Rev C flat-back R25+ feed chute; tabs track rev A frame'))


# ================================================================================================================== hub
def build_hub():
    sw = app()
    # a STEP import started in the same second as SolidWorks' start-up dialog leaves both waiting on each other (a hidden
    # instance sat 20 min with the import open and nothing saved, twice, 2026-11-14): let the start-up settle first
    time.sleep(12)
    step = CAD / 'reference' / 'shoulder' / 'upper_arm_hub_left.step'
    e = L()
    dd = sw.GetImportFileData(str(step))
    d = sw.LoadFile4(str(step), 'r', dd, e)
    if d is None:
        raise SystemExit(f'hub import failed {e.value}')
    e2, w2 = L(), L()
    d.Extension.SaveAs(str(OUT / f"{NAMES['hub']}.SLDPRT"), 0, 1, NUL, e2, w2)
    log('hub imported', bodies(d))
    yaw_rev(d, 'DISH', [(DISH_R0, DISH_Y), (45.0, DISH_Y), (45.0, 330.0), (DISH_R0, 330.0)], cut=True)
    # the imported hub's top plate ends at r 19.0 between its six screw spokes; a ring started at 19.5 leaves six arc slits
    # 0.5 mm wide right through the top (found 2026-11-15). HUB_SLIT_FILL starts the ring inside the plate's edge
    _sr0 = 18.8 if HUB_SLIT_FILL else 19.5
    yaw_rev(d, 'STEP_RING', [(_sr0, 312.8), (DISH_R0 + 0.01, 312.8), (DISH_R0 + 0.01, RS02_OUT), (_sr0, RS02_OUT)])
    yaw_rev(d, 'FLOOR', [(DISH_R0 - 0.5, 312.8), (38.6, 312.8), (38.6, DISH_Y), (DISH_R0 + DISH_FILLET, DISH_Y), (DISH_R0 - 0.5, min(DISH_Y + DISH_FILLET, RS02_OUT - 0.01))],
            [0, 0, 0.8, 1.0, 0])     # HUB REV B: thicker floor, with a fillet into the step ring
    yaw_rev(d, 'RIM', [(38.5, 305.0), (39.3, 305.0), (39.3, DISH_Y), (38.5, DISH_Y)])
    if HUB_NOSUP:      # before HUB_WIN, so the window cuts it; the wall and band fills below merge into it
        yaw_rev(d, 'NOSUP_CONE', [(22.9, 302.2), (35.9, 302.2), (35.9, 313.1), (33.8, 313.1)])
    ax = ref_axis(d, plane(d, 'X', RX, 'P_X_RX'), plane(d, 'Z', YZ, 'P_Z_YZ'), 'YAW_AXIS')
    t = math.radians(HUB_WIN_A)
    u = (math.cos(t), 0.0, math.sin(t))
    pl, _ = plane_axis_angle(d, ax, d.FeatureByName('Front Plane'), HUB_WIN_A, u, 'P_HUB_WIN')
    p0 = (RX + 31.0 * u[0], DISH_Y + 2, YZ + 31.0 * u[2])
    p1 = (RX + 15.5 * u[0], 298.0, YZ + 15.5 * u[2])
    win = [np.array(q) for q in seg_rect(p0, p1, np.cross(np.subtract(p1, p0), (-u[2], 0, u[0])), 9.0)]
    win_r = [1.5] * 4
    if HUB_WIN_CLIP:
        # D3c6: the two boss tubes beside the window reach 15.4 mm along its centre line (inside the +-8 mm width), and the
        # slot's bore end reached in to 11.8, cutting their walls to 0-0.3 mm over the lowest 4 mm. Clip the slot at
        # HUB_WIN_CLIP along the centre line: a flat inner wall there, the rest of the slot as it was.
        along = lambda q: (q[0] - RX) * u[0] + (q[2] - YZ) * u[2]
        out, rad = [], []
        for i_ in range(4):
            a_, b_ = win[i_], win[(i_ + 1) % 4]
            ia, ib = along(a_) >= HUB_WIN_CLIP, along(b_) >= HUB_WIN_CLIP
            if ia:
                out.append(a_); rad.append(1.5)
            if ia != ib:
                t_ = (HUB_WIN_CLIP - along(a_)) / (along(b_) - along(a_))
                out.append(a_ + (b_ - a_) * t_); rad.append(0.0)
        win, win_r = out, rad
        log('  HUB_WIN clipped at %.1f along its line: ' % HUB_WIN_CLIP + ' '.join('(%.2f, %.2f)' % (along(q), q[1]) for q in win))
    with Sk(d, pl, 'HUB_WIN') as s:
        s.rpoly([tuple(q) for q in win], win_r)
    extrude(d, s.feat, 'HUB_WIN', 16.0, (0, 0, 0), cut=True, mode=MID)
    # ---- prepared, suppressed by default: spigot extension below Y 296 (length, taper) and a second lug pair (angle)
    hb = HUB
    sk = ysk(d, hb['spigot_y0'], 'SPIGOT_EXT', lambda s: [s.circle((RX, hb['spigot_y0'], YZ), hb['spigot_ro']), s.circle((RX, hb['spigot_y0'], YZ), hb['spigot_ri'])])
    d.ClearSelection2(True); sk.Select2(False, 0)
    f = None
    for rev in (False, True):
        f = d.FeatureManager.FeatureExtrusion3(True, False, rev, 0, 0, hb['spigot_ext_len'] * m, 0, True, False, False, False,
                                                math.radians(max(hb['spigot_taper'], 0.01)), 0, False, False, False, False, True, False, True, 0, 0, False)
        if f is not None:
            d.ForceRebuild3(False)
            lo, hi = f.GetFaces[0].GetBox[1] * 1e3, f.GetFaces[0].GetBox[4] * 1e3
            if min(lo, hi) < hb['spigot_y0'] - 1:
                break
            d.EditUndo2(1); d.ClearSelection2(True); sk.Select2(False, 0); f = None
    if f is not None:
        f.Name = 'SPIGOT_EXT'
    t2 = math.radians(hb['lug2_angle'])
    u2 = (math.cos(t2), 0.0, math.sin(t2))
    pl2, _ = plane_axis_angle(d, ax, d.FeatureByName('Front Plane'), hb['lug2_angle'] % 180, u2, 'P_LUG2')
    w2 = 2 * hb['lug_r'][1] * math.sin(math.radians(hb['lug_half_deg']))
    with Sk(d, pl2, 'LUG2') as s:
        for sg in (1, -1):
            r0, r1 = hb['lug_r']
            s.rpoly([(RX + sg * r0 * u2[0], hb['lug_y'][0], YZ + sg * r0 * u2[2]), (RX + sg * r1 * u2[0], hb['lug_y'][0], YZ + sg * r1 * u2[2]),
                     (RX + sg * r1 * u2[0], hb['lug_y'][1], YZ + sg * r1 * u2[2]), (RX + sg * r0 * u2[0], hb['lug_y'][1], YZ + sg * r0 * u2[2])], [0, 1.5, 0, 0])
    extrude(d, s.feat, 'LUG2', w2, (0, 0, 0), mode=MID)
    # ---- the spigot groove (arm thread's ridge section); full depth over the centre arcs, stepped run-outs at the ends
    g = hb['groove']
    def groove_profile(k):
        d_ = (g['r_out'] - g['r_bot']) * k
        rb = g['r_out'] - d_
        # mouth corners stay at Y 297.0 / 301.0; the bottom narrows with depth along the same flank angles
        y0b = g['y_open'][0] + (g['y_bot'][0] - g['y_open'][0]) * k
        y1b = g['y_open'][1] - (g['y_open'][1] - g['y_bot'][1]) * k
        return [(g['r_out'] + 1.0, g['y_open'][0] - 0.58), (g['r_out'], g['y_open'][0]), (rb, y0b), (rb, y1b), (g['r_out'], g['y_open'][1]),
                (g['r_out'] + 3.0, g['y_open'][1])]
    # REV C+ (arm thread, 2026-11-11 19:40Z): 0.4 rounds at both groove bottom corners; the high flank blends into the disc
    # underside at Y 302 with R1.2 (as large as the 45 deg flank allows while the Y 302 bearing face stays from r 37)
    GR = [0.0, 0.0, 0.4, 1.0, 1.2, 0.0]     # 19:27Z: the 45 deg side bottom corner 1.0 (the arm tries the same), the load side 0.4
    # full-depth arcs as revolve cuts; run-outs as loft cuts through sections of growing depth (smooth)
    def gplane(a_deg, tag):
        ta = math.radians(a_deg)
        ua = (math.cos(ta), 0.0, math.sin(ta))
        plg, _ = plane_axis_angle(d, ax, d.FeatureByName('Front Plane'), a_deg % 180, ua, f'P_GROOVE_{tag}')
        return plg, ua
    if HUB_GROOVE_RING:
        # REV D candidate: the same section revolved all the way round (full depth, no run-outs)
        yaw_rev(d, 'GROOVE_RING', groove_profile(1.0), GR, cut=True)
    for ci, cen in enumerate(() if HUB_GROOVE_RING else g['centres']):
        a0, a1 = cen - g['full_half'], cen + g['full_half']
        plg, ua = gplane(a0, f'{ci}_full')
        with Sk(d, plg, f'GROOVE_{ci}_full') as s_:
            s_.rpoly([(RX + r_ * ua[0], y_, YZ + r_ * ua[2]) for r_, y_ in groove_profile(1.0)], GR)
            s_.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
        want = math.radians(cen)
        done = False
        for rev in (False, True):
            v0, m0 = vol_com(d)
            d.ClearSelection2(True)
            s_.feat.Select2(False, 0)
            f = d.FeatureManager.FeatureRevolve2(True, True, False, True, rev, False, 0, 0, math.radians(a1 - a0), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
            d.ForceRebuild3(False)
            v1, m1 = vol_com(d)
            if f is not None and v0 - v1 > 1e-3:
                cen_ = (m0 - m1) / (v0 - v1)
                ang = math.atan2(cen_[2] - YZ, cen_[0] - RX)
                if abs(((ang - want + math.pi) % (2 * math.pi)) - math.pi) < 0.2:
                    f.Name = f'GROOVE_{ci}_full'
                    done = True
                    break
            if f is not None:
                d.EditUndo2(1)
                d.ForceRebuild3(False)
        log(f'  GROOVE_{ci}_full {a0:.0f}-{a1:.0f}', done)
        # REV C+: each run-out is one revolve of the full section about an axis parallel to the yaw axis at r 55 on the
        # radial plane where the full arc ends: the cut leaves the arc tangentially and its depth falls to zero at 10 deg
        # (1.48 / 1.28 / 0.90 / 0.34 / 0 mm at 1.3 / 3.9 / 6.5 / 8.9 / 10 deg); plain, no lofts
        E_RO = 54.988
        for side, a_end, sgn in (('lo', a0, -1), ('hi', a1, 1)):
            plg, ua = gplane(a_end, f'{ci}_{side}_ro')
            with Sk(d, plg, f'GROOVE_{ci}_{side}') as s_:
                s_.rpoly([(RX + r_ * ua[0], y_, YZ + r_ * ua[2]) for r_, y_ in groove_profile(1.0)], GR)
                s_.cline((RX + E_RO * ua[0], 280.0, YZ + E_RO * ua[2]), (RX + E_RO * ua[0], 330.0, YZ + E_RO * ua[2]))
            want_ = math.radians(a_end + sgn * 4.0)
            ok_ = False
            for rev in (False, True):
                v0, m0 = vol_com(d)
                d.ClearSelection2(True)
                s_.feat.Select2(False, 0)
                f = d.FeatureManager.FeatureRevolve2(True, True, False, True, rev, False, 0, 0, math.radians(19.0), 0, False, False, 0, 0, 0, 0, 0, True, False, True)
                d.ForceRebuild3(False)
                v1, m1 = vol_com(d)
                if f is not None and v0 - v1 > 1e-3:
                    cen_ = (m0 - m1) / (v0 - v1)
                    ang = math.atan2(cen_[2] - YZ, cen_[0] - RX)
                    if abs(((ang - want_ + math.pi) % (2 * math.pi)) - math.pi) < 0.06:
                        f.Name = f'GROOVE_{ci}_{side}'
                        ok_ = True
                        log(f'  GROOVE_{ci}_{side} run-out revolve: cut {v0 - v1:.1f} mm3 centroid {math.degrees(ang):.1f} deg')
                        break
                if f is not None:
                    d.EditUndo2(1)
                    d.ForceRebuild3(False)
            if not ok_:
                log(f'  GROOVE_{ci}_{side} run-out revolve FAILED')
    # REV C: fill the window band over the fore-aft sectors
    bf = hb['band_fill']
    if bf['on']:
        extrude(d, ysk(d, bf['y'][0], 'BAND_FILL', lambda s: [sector(s, lambda r, a: ypt(r, a, bf['y'][0]), bf['r'][0], bf['r'][1], a0_, a1_, 2.0)
                                                             for a0_, a1_ in bf['sectors']]), 'BAND_FILL', bf['y'][1] - bf['y'][0], Y, lo=-1.0)
    # REV C+ lever (a): wall fill inside the spigot over the groove arcs (parametric: HUB['wall_fill'], global WALL_FILL_ON)
    wf = hb['wall_fill']
    if wf['on']:
        if HUB_GROOVE_RING:      # REV D candidate: the fill a full ring
            extrude(d, ysk(d, wf['y'][0], 'WALL_FILL', lambda s: [s.circle((RX, wf['y'][0], YZ), wf['r'][1]), s.circle((RX, wf['y'][0], YZ), wf['r'][0])]),
                    'WALL_FILL', wf['y'][1] - wf['y'][0], Y, lo=-1.0)
        else:
            extrude(d, ysk(d, wf['y'][0], 'WALL_FILL', lambda s: [sector(s, lambda r, a: ypt(r, a, wf['y'][0]), wf['r'][0], wf['r'][1], a0_, a1_, wf['end_r'])
                                                                 for a0_, a1_ in wf['sectors']]), 'WALL_FILL', wf['y'][1] - wf['y'][0], Y, lo=-1.0)
    if HUB_D2:
        hub_d2(d, gplane)
    if HUB_D3:
        # topology (the surface is rev D's, see the geometric check in A_HUB_LUGS): the imported hub's spigot skin (r 35.8,
        # Y 296-302: the land band and the groove) is split into patches (seams at theta -90, 90, 135 and -45, and a 0.01 mm step
        # to r 35.81 at Y 296.4 over theta -45..135). The R0.4 spigot-edge cut below inherits that, and the STL exporter makes
        # zero-area triangles where the seams meet the round's tangent line. So the skin is remade: cut out to r 36.0 (past the
        # surface, so the old faces really go; a cut that only meets the surface leaves them) from Y 296 to 301.6 (under the R0.3
        # disc corner), revolved back to r 35.8 (filling the groove), and the full-ring groove cut again with the same profile
        # and rounds. Remaking only the land band (Y 296-298) is not enough: the groove's old faces carry the same seams and
        # leave non-manifold edges where they meet it at Y 298
        yaw_rev(d, 'SKIN_RESURF_CUT', [(35.0, 295.9), (36.0, 295.9), (36.0, 301.6), (35.0, 301.6)], cut=True)
        yaw_rev(d, 'SKIN_RESURF', [(34.9, 296.0), (35.8, 296.0), (35.8, 301.6), (34.9, 301.6)])
        yaw_rev(d, 'GROOVE_RING_2', groove_profile(1.0), GR, cut=True)
        # (before the R0.3 disc corner below: the groove re-cut covers that corner, so the R0.3 is made after it)
    # REV C+: R0.3 in the concave corner between the spigot (r 35.8) and the disc face (Y 302.0); the arm breaks its bore-to-end-face
    # edge by 0.5 (20:33Z). A revolve boss of the fillet region, overlapping the solid by 0.05
    rc_ = hb['disc_corner_r']
    pl0 = plane(d, 'Z', YZ, 'P_Z_YZ')
    with Sk(d, pl0, 'DISC_CORNER') as s_:
        sm_ = d.SketchManager
        P = lambda r_, y_: s_.p((RX + r_, y_, YZ))
        A, B, E1, E2, O = P(35.75, 302.05), P(35.75, 302.0 - rc_), P(35.8, 302.0 - rc_), P(35.8 + rc_, 302.0), P(35.8 + rc_, 302.0 - rc_)
        C = P(35.8 + rc_, 302.05)
        for u_, v_ in ((A, B), (B, E1), (E2, C), (C, A)):
            sm_.CreateLine(u_[0], u_[1], 0, v_[0], v_[1], 0)
        sm_.CreateArc(O[0], O[1], 0, E1[0], E1[1], 0, E2[0], E2[1], 0, -1)     # the short quarter (the long way made a bead proud of r 35.8)
        s_.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
    try:
        revolve(d, s_.feat, 'DISC_CORNER')
    except SystemExit:
        log('  DISC_CORNER revolve FAILED')
    # REV C+ (required by the arm: its bore corner gets a 0.25 fillet): R0.4 round on the spigot's bottom outer edge
    # (r 35.8, Y 296), made as a revolve cut of the exact corner region (the fillet feature will not build on the imported
    # edge): the square r 35.4-35.8 x Y 296-296.4 less the quarter disc about (35.4, 296.4)
    pl0 = plane(d, 'Z', YZ, 'P_Z_YZ')
    with Sk(d, pl0, 'SPIGOT_EDGE') as s_:
        sm_ = d.SketchManager
        P = lambda r_, y_: s_.p((RX + r_, y_, YZ))
        A, B, C, O = P(35.4, 295.6), P(36.2, 295.6), P(36.2, 296.4), P(35.4, 296.4)
        E1, E2 = P(35.8, 296.4), P(35.4, 296.0)
        # outline: from the bottom face below (Y 295.6) round to the cylinder side (r 36.2), then the arc closes it
        for u_, v_ in ((E2, A), (A, B), (B, C), (C, E1)):
            sm_.CreateLine(u_[0], u_[1], 0, v_[0], v_[1], 0)
        sm_.CreateArc(O[0], O[1], 0, E1[0], E1[1], 0, E2[0], E2[1], 0, -1)
        s_.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
    try:
        revolve(d, s_.feat, 'SPIGOT_EDGE', cut=True)
    except SystemExit:
        log('  SPIGOT_EDGE revolve cut FAILED')
    if HUB_D3:       # after the SPIGOT_EDGE revolve cut, which would otherwise notch the extensions
        hub_d3(d, gplane)
    # REV C: root fillets where the seam lugs meet the spigot's underside
    # REV C+ (arm side): 1.0 only on the lugs' X-facing sides (the arcs at r 19 and r 30); nothing on the Z-facing sides,
    # where the arm's hub posts sit 0.1 under the spigot; no lug thickening
    d.ForceRebuild3(False)
    def _r(q):
        return math.hypot(q[0] - RX, q[2] - YZ)
    roots = edges_where(d, lambda p: abs(p[1] - 296.0) < 0.05 and abs(p[2] - YZ) < 9.0,
                        pair=lambda p0, p1: all(29.2 < _r(q) < 31.0 for q in (p0, p1)))     # the flat outer (X-facing) face at r 29.5; the inner side runs into the bore with no root corner
    log('  LUG_ROOTS edges', len(roots))
    fillet(d, roots, [1.0], 'LUG_ROOTS')
    for k, v in (('GROOVE_ON', hb['groove_on']), ('WALL_FILL_ON', hb['wall_fill']['on']), ('SPIGOT_EXT_ON', hb['spigot_ext_on']), ('SPIGOT_EXT_LEN', hb['spigot_ext_len']), ('SPIGOT_TAPER', hb['spigot_taper']),
                 ('LUG2_ON', hb['lug2_on']), ('LUG2_ANGLE', hb['lug2_angle'])):
        add_global(d, k, v)
    for dims_ in (('D1@SPIGOT_EXT', '"SPIGOT_EXT_LEN"'), ('D1@P_LUG2', '"LUG2_ANGLE"')):
        link_dim(d, *dims_)
    em = d.GetEquationMgr
    for feat_, var in (('SPIGOT_EXT', 'SPIGOT_EXT_ON'), ('LUG2', 'LUG2_ON')):
        em.Add2(-1, f'"{feat_}" = IIF("{var}" = 1, "unsuppressed", "suppressed")', True)
    d.ForceRebuild3(False)
    log('  hub prepared features:', [(n, d.FeatureByName(n).IsSuppressed2(1, NUL)[0] if d.FeatureByName(n) else None) for n in ('SPIGOT_EXT', 'LUG2')])
    if HUB_LUG_D:
        # D3c7: the lug bolt holes (imported as dia 3.4, along Z at X offset 23, Y 292) opened to HUB_LUG_D, the arm's plate
        # hole size: under the stop load the lug moves about 0.18 mm against the M3 shank, and 0.2 mm of radial room is too
        # little for a printed hole
        extrude(d, zsk(d, -3.0, 'LUG_HOLES_OPEN', lambda s_: [s_.circle((RX + sg_ * 23.0, 292.0, -3.0), HUB_LUG_D / 2) for sg_ in (-1, 1)]),
                'LUG_HOLES_OPEN', 20.0, Z, cut=True)
    # locating holes (A_HUB_LUGS.md, "Cheapest fix"): two of the six hub-top screw holes, at -142 and 38 deg (180 deg apart),
    # printed 3.8 and hand-reamed 4.00 so the plain shank of an M4 x 30 partially threaded screw locates the hub in yaw;
    # the other four stay 4.3 clearance (the RS02 pattern's own tolerance)
    for a_ in (-142.0, 38.0):
        t_ = math.radians(a_)
        cx_, cz_ = RX + 12.0 * math.cos(t_), YZ + 12.0 * math.sin(t_)
        extrude(d, ysk(d, 298.06, f'LOC_FILL_{a_:+.0f}'.replace('+', 'p').replace('-', 'm'), lambda s_, cx_=cx_, cz_=cz_: s_.circle((cx_, 298.06, cz_), 2.2)),
                f'LOC_FILL_{a_:+.0f}'.replace('+', 'p').replace('-', 'm'), RS02_OUT - 298.06, Y, lo=-1.0)
        extrude(d, ysk(d, 297.0, f'LOC_HOLE_{a_:+.0f}'.replace('+', 'p').replace('-', 'm'), lambda s_, cx_=cx_, cz_=cz_: s_.circle((cx_, 297.0, cz_), 1.9)),
                f'LOC_HOLE_{a_:+.0f}'.replace('+', 'p').replace('-', 'm'), RS02_OUT + 1.0 - 297.0, Y, cut=True)
    if HUB_RIM_CHAMFER:
        # hub-top fix: a small chamfer on the six screw-hole rims at the RS02 output face (case A's layer peak sat on a rim)
        hc = []
        for a_ in (-142.0, -82.0, -22.0, 38.0, 98.0, 158.0):
            t_ = math.radians(a_)
            cx_, cz_ = RX + 12.0 * math.cos(t_), YZ + 12.0 * math.sin(t_)
            hc += edges_where(d, lambda p, cx_=cx_, cz_=cz_: abs(p[1] - RS02_OUT) < 0.05 and math.hypot(p[0] - cx_, p[2] - cz_) < 2.6,
                              pair=lambda p0, p1, cx_=cx_, cz_=cz_: all(abs(math.hypot(q[0] - cx_, q[2] - cz_) - 2.15) < 0.15 for q in (p0, p1)))
        d.ClearSelection2(True)
        for e_ in hc:
            e_.Select4(True, NUL)
        f_ = d.FeatureManager.InsertFeatureChamfer(4, 1, HUB_RIM_CHAMFER * 1e-3, math.radians(45.0), 0, 0, 0, 0)
        d.ForceRebuild3(False)
        log('  HOLE_RIM_CHAMFER', len(hc), 'edges', f_ is not None)
    return finish_part(d, 'hub', dict(Note='Interface frozen: spigot, lugs, seam bolts, hub screws from upper_arm_hub_left'))


def _build_hub_dispatch():
    if os.environ.get('HUB_REV', 'E2') == 'E2':
        import hub_e2
        return hub_e2.main(close_sw=False)
    return (build_hub(), hub_lug_roots())[-1]


BUILD = dict(drum=build_drum, ring=build_ring, cap=lambda: finish_part(build_cap(), 'cap'), fork_front=build_fork_front, fork_rear=build_fork_rear,
             fork_cap=build_fork_cap, cover=build_cover, hub=_build_hub_dispatch, port_cap=build_port_cap, top_port_cap=build_top_port_cap,
             roll_grommet=build_roll_grommet, access_plugs=build_access_plugs, cover_ring=build_cover_ring)

if __name__ == '__main__':
    which = sys.argv[1:] or list(BUILD)
    res = {}
    try:
        for k in which:
            log('#### build', k)
            res[k] = BUILD[k]()
    finally:
        if not os.environ.get('SW_KEEP'):      # one instance per run: exit it (a long-lived instance grew to 24 GB)
            try:
                app().CloseAllDocuments(True)
            except Exception:
                pass
            finish()
    for k, v in res.items():
        log(f'{k:12s} {v:10.0f} mm3 {v * PETG:7.1f} g')

"""Left arm concept A: printable parts from the two masters (organic_master.py). Arm frame, mm.

Upper arm: front and back halves split on the side plane Z 5.99, each printed cut face down; two M3 seam posts in the neck
(inserts in the front half, heads from the back). Today's hub is held by an M3 seam bolt through each of its two lugs. The RS02
is screwed (6 x M3 x 16 button heads) to a separate mounting ring on the bench; ring and RS02 drop into the back half (the
ring behind a rib, the rib's four keys in its slots, the housing face on the thickened end wall) and the front half closes
over them, so no screw has to be driven inside the closed drum.

Forearm: inboard and outboard shells split on X 170.49; the cheek discs come off on lap joint A so the RS02 mating face and
the 6808 seat print flat:
  outboard: disc = cheek inside r 30, plus the inner layer (X 199-205) of r 30-38.5 on phi 131-190; the shell keeps the
            outer layer. 4 x M3 from the outer face (under the cap ring) into M3 x 5.7 inserts in the disc.
  inboard:  the cap pocket takes the outer layer, so the lap runs the other way: the disc keeps the pocket-side layer
            (X 131.5-134.3) of r 30-38.5 on the sector, the shell keeps the slot-side layer (X 134.3-141, deep enough for the
            standard M3 x 5.7 insert). 4 x M3 x 8 button heads from inside the pocket (cap off) into the shell's inserts.
The outboard disc prints on its RS02 face (outer face down would put support in the visible M4 counterbores); three printed
Ø3.95 x 8.7 pins, printed lying down so the layers run along them, locate it on the RS02 output.
Caps press into their recesses (a lip with 0.05-0.15 mm interference) and lift out at a pry notch, so they come off with the arm assembled.

    python organic_parts.py [front back inboard outboard disc_in disc_out caps ring pin]
"""
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

import organic_master as M
from organic_master import CY, CZ, HX, CHEEKS, P, x_revolve, x_holes, arc_band, fillet_edges, edges_where, fine_stl, sw
from swg import *

CAD = M.CAD
EXP = {'upper': CAD / 'exports' / 'upper-arm', 'fore': CAD / 'exports' / 'forearm'}
NAMES = {'front': ('upper', 'upper_arm_organic_front_left'), 'back': ('upper', 'upper_arm_organic_back_left'),
         'inboard': ('fore', 'forearm_organic_shell_inboard_left'), 'outboard': ('fore', 'forearm_organic_shell_outboard_left'),
         'disc_in': ('fore', 'forearm_organic_cheek_inboard_left'), 'disc_out': ('fore', 'forearm_organic_cheek_outboard_left'),
         'ring': ('upper', 'upper_arm_organic_rs02_ring_left'), 'stub_retainer': ('upper', 'upper_arm_elbow_stub_retainer_left'),
         'pin': ('fore', 'forearm_organic_output_pin'), 'cap_in': ('fore', 'forearm_organic_cap_inboard_left'), 'cap_out': ('fore', 'forearm_organic_cap_outboard_left')}
DIRS = {'upper': CAD / 'upper-arm', 'fore': CAD / 'forearm'}
if M.ARM_WIP_TAG:
    DIRS['upper'] = M.WIP
    DIRS['fore'] = M.WIP
    EXP['upper'] = M.WIP / 'exports'
    EXP['fore'] = M.WIP / 'exports'
elif M.R1C and not M.ARM_ADOPT:
    DIRS['upper'] = M.WIP
    EXP['upper'] = M.WIP / 'exports'
CL = 0.1
SLOT_CL = float(os.environ.get('ARM_SLOT_CL', '0.6' if M.ARM_REV == '2' else str(CL)))
SECTOR = (130.0, 215.5) if M.ARM_REV == '2' else (131.0, 190.0)
R_FULL, R_LAP = 30.0, 38.5
R_LAP_OUT = R_LAP
Y_SHELF = 171.5
SCREW_R = 34.75
SCREW_PHI = (138.0, 154.0, 198.0, 210.0) if M.ARM_REV == '2' else (138.0, 152.0, 170.0, 182.0)
IN = dict(outer=CHEEKS[0][0], inner=CHEEKS[0][1], lap=135.3 if M.ARM_REV == '2' else 134.3,
          floor=M.CHEEKS[0][0] + M.CAP['recess'] + M.CAP['pocket'])  # floor 131.5
OUT = dict(outer=CHEEKS[1][1], inner=CHEEKS[1][0], lap=205.0)
UA_POSTS = [(151.0, 272.0), (190.0, 272.0)]
POST_R = 4.5
HUB_COLS = [(147.5, 292.0), (193.5, 292.0)]
HUB_LUGS = [(141.0, 151.75), (189.25, 200.0)]
HUB_LUG_Y = (288.0, 300.0)
HUB_LUG_HZ = 5.0
FA_POSTS = [(156.5, CZ + 13.0), (156.5, CZ - 13.0)] if M.ARM_REV == '2' else [(150.5, CZ + 13.0), (150.5, CZ - 13.0)]   # Rev 2: +2.6 mm above official 2026 RS00 top (Y 149.4)
FA_POST_R = 4.5
HUB_POST_Y = 291.4                    # post top 295.9, just under the spigot (Y 296)


def ray_to_shelf(phi):
    f = math.radians(phi)
    t = (Y_SHELF - CY) / math.cos(f)
    return Y_SHELF, CZ - t * math.sin(f)


def root_region(r, grow=0.0):
    """(Y, Z) region that stays with the shell in a layer whose disc reaches r: the lap sector outside r, and everything
    below the shelf line."""
    arc = [P(r, a) for a in np.linspace(SECTOR[0], SECTOR[1], int(SECTOR[1] - SECTOR[0]) * 2 + 1)]
    pts = arc + [ray_to_shelf(SECTOR[1]), (Y_SHELF, 170.0), (20.0, 170.0), (20.0, -170.0), (Y_SHELF, -170.0), ray_to_shelf(SECTOR[0])]
    g = Polygon(pts)
    return g.buffer(-grow, join_style=2) if grow else g


def disc_region(r):
    return sbox(40.0, -150.0, 330.0, 150.0).difference(root_region(r, CL))


def region_x(d, name, g, x0, x1, cut=True):
    xm = (x0 + x1) / 2
    with Sk(d, plane(d, 'X', xm, name + '_P'), name) as s:
        s.poly([(xm, y, z) for y, z in list(g.exterior.coords)[:-1]])
    return feat(d, s.feat, name, abs(x1 - x0), cut, mode=MID, lo=0.01)


def open_copy(job):
    src = M.OUT[NAMES[job][0]]
    p = DIRS[NAMES[job][0]] / (NAMES[job][1] + '.SLDPRT')
    shutil.copy(src, p)
    e, w = L(), L()
    d = sw.OpenDoc6(str(p), 1, 1, '', e, w)
    if d is None:
        raise SystemExit('open ' + str(p))
    return d, p


def cut_half_space(d, axis, at, keep_sign, name, span=150.0):
    """Remove everything on the -keep_sign side of the plane axis = at."""
    c = at - keep_sign * span / 2
    pl = plane(d, axis, c, name + '_P')
    big = 400.0
    with Sk(d, pl, name) as s:
        if axis == 'Z':
            s.poly([(0, -big, c), (big, -big, c), (big, big, c), (0, big, c)])
        else:
            s.poly([(c, -big, -big), (c, big, -big), (c, big, big), (c, -big, big)])
    feat(d, s.feat, name, span, True, mode=MID)


def finish(d, p, job):
    d.ForceRebuild3(False)
    bs = bodies(d)
    print('  bodies', bs, flush=True)
    for b in bs:
        if b[1] < 0.2:
            delete_body(d, b[0])
    if len(bodies(d)) != 1:
        raise SystemExit(f'{job}: expected one body, got {bodies(d)}')
    e, w = L(), L()
    d.Save3(1, e, w)
    region, name = NAMES[job]
    EXP[region].mkdir(parents=True, exist_ok=True)
    for ext in ('.stl', '.step'):
        d.Extension.SaveAs(str(EXP[region] / (name + ext)), 0, 1, NUL, e, w)
    fine_stl(d, M.WIP / f'{name}.stl')
    sw.CloseDoc(d.GetTitle)


def z_cyl(d, name, pts, r, z0, z1, cut):
    zm = (z0 + z1) / 2
    with Sk(d, plane(d, 'Z', zm, name + '_P'), name) as s:
        for x, y in pts:
            if cut:
                s.circle((x, y, zm), r)
            else:
                s.poly([(x + r * math.cos(a), y + r * math.sin(a), zm) for a in np.linspace(0, 2 * math.pi, 33)[:-1]])
    return feat(d, s.feat, name, abs(z1 - z0), cut, mode=MID, lo=0.01)


_MESH = {}
AX = {'Z': (2, CZ, (0, 1)), 'X': (0, HX, (1, 2))}       # axis: (index, seam coordinate, indices of the two other coordinates)


def _load_stl_tris(path: Path) -> np.ndarray:
    """Fast pure-numpy binary STL reader (avoids trimesh/rtree dependency on VM)."""
    raw = path.read_bytes()
    n = int(np.frombuffer(raw, dtype='<u4', count=1, offset=80)[0])
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    arr = np.frombuffer(raw, dtype=dt, count=n, offset=84)
    return arr['v'].astype(np.float64)


def skin_hits(q, sign, axis='Z', master='upper'):
    """Inner and outer skin depth (along sign, from the seam plane) through the point q (the two other coordinates)."""
    if master not in _MESH:
        tris = _load_stl_tris(M.WIP / f'{master}_master.stl')
        _MESH[master] = (tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    v0, e1, e2 = _MESH[master]
    i, c0, (j, k) = AX[axis]
    o = np.zeros(3, dtype=np.float64)
    o[i], o[j], o[k] = c0, q[0], q[1]
    dr = np.zeros(3, dtype=np.float64)
    dr[i] = float(sign)
    # Vectorized Moller-Trumbore ray-triangle intersection
    pvec = np.cross(dr, e2)
    det = np.einsum('ij,ij->i', e1, pvec)
    ok = np.abs(det) > 1e-12
    inv_det = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tvec = o - v0
    u = np.einsum('ij,ij->i', tvec, pvec) * inv_det
    ok &= (u >= -1e-7) & (u <= 1.0 + 1e-7)
    qvec = np.cross(tvec, e1)
    v = np.einsum('j,ij->i', dr, qvec) * inv_det
    ok &= (v >= -1e-7) & (u + v <= 1.0 + 1e-7)
    t = np.einsum('ij,ij->i', e2, qvec) * inv_det
    hits = np.sort(t[ok & (t > 1e-4)])
    # Deduplicate edge/vertex double hits within 0.05 mm
    uniq = []
    for val in hits:
        if not uniq or val - uniq[-1] > 0.05:
            uniq.append(float(val))
    return uniq[0], uniq[1]


def pt3(axis, a, q):
    i, _, (j, k) = AX[axis]
    o = [0.0, 0.0, 0.0]
    o[i], o[j], o[k] = a, q[0], q[1]
    return tuple(o)


def post_z(d, name, q, sign, z0=None, inset=1.0, axis='Z', master='upper', r=None):
    """A post from z0 out to 'inset' mm inside the outer skin, its end following the skin (offset-from-surface end): the neck
    skin slopes more across a post than the skin is thick, so a flat end either gaps at the centre or breaks out at the rim."""
    r = r or POST_R
    c0 = AX[axis][1]
    z0 = c0 if z0 is None else z0
    t_in, t_out = skin_hits(q, sign, axis, master)
    zo = c0 + sign * t_out
    area = math.pi * r ** 2
    want = area * (t_in - abs(z0 - c0))           # the cavity part it fills (the skin overlap adds nothing)
    with Sk(d, plane(d, axis, z0, name + '_P'), name) as s:
        s.circle(pt3(axis, z0, q), r)
    fm = d.FeatureManager
    best = None
    for rev in (False, True):
        for orev in (False, True):
            v0 = vol(d)
            d.ClearSelection2(True)
            s.feat.Select2(False, 0)
            sd = d.SelectionManager.CreateSelectData
            sd.Mark = 1
            fp = pt3(axis, zo, q)
            d.Extension.SelectByID2('', 'FACE', fp[0] * m, fp[1] * m, fp[2] * m, True, 1, NUL, 0)
            f = fm.FeatureExtrusion3(True, False, rev, 5, 0, inset * m, inset * m, False, False, False, False, 0, 0, orev, False,
                                     False, False, True, False, True, 0, 0, False)
            if f is None:
                continue
            d.ForceRebuild3(False)
            dv = vol(d) - v0
            print(f'   {name} rev={rev} orev={orev}: dv {dv:.0f} (want ~{want:.0f})', flush=True)
            ia = AX[axis][0]
            vals = []
            for fc in (f.GetFaces or []):
                b = fc.GetBox
                vals += [b[ia] * 1e3, b[ia + 3] * 1e3]
            right_way = bool(vals) and (sum(vals) / len(vals) - z0) * sign > 0
            if abs(dv - want) < 0.1 * want and right_way:
                f.Name = name
                return f
            d.EditUndo2(1)
    raise SystemExit(name + ' failed')


FIN_END = 276.0      # R1c fins end inside the seam post (r 7 at Y 272), clear of its bolt counterbore / insert (to Y 275.25)


def r1d_post_trim(d):
    """R1d: the hub-post tops (and anything else inside the bore radius) cut back to the floor at Y 295.7, 0.3 under the hub spigot
    and its fill, so the end face on the disc at Y 302 is the only axial contact besides the ridge."""
    if M.R1D:
        M.y_revolve(d, 'R1D_POST_TRIM', [(0.0, M.FLOOR_Y), (M.SEAT_R, M.FLOOR_Y), (M.SEAT_R, 296.3), (0.0, 296.3)], cut=True)


SLOT_BREAK_X = [(139.75, 149.0), (192.0, 201.25)]      # the lug-root fillets X spans (bc16e97: 140.25-148.5, 192.5-200.75, by section) + 0.5


def r1d_slot_break(d, sg, zl):
    """R1d, ARM_SLOT_BREAK="a,b" (2026-11-12, prepared, not released): break the lug slot's top edges, where each post's lug-facing
    face (Z = zl) meets the floor / post top (Y FLOOR_Y), so they clear the R1.2 fillet the shoulder study adds at the hub lug
    roots (lug Z faces meeting the spigot underside at Y 296). A chamfer a down the face (Y) by b across the post top (Z), along
    each lug's X span only, inside the seat (no outside surface). The thin end is on the face, so the print sees a slope a over b
    (steeper than 45 deg when b > a) under the face's own support. Not near the ridge, ribs, end face or bore."""
    v = os.environ.get('ARM_SLOT_BREAK')
    if not (M.R1D and v):
        return
    a, b = (float(t) for t in v.split(','))
    top = M.FLOOR_Y
    for i, (x0, x1) in enumerate(SLOT_BREAK_X):
        xm = (x0 + x1) / 2
        name = f'SLOT_BREAK{i}{"F" if sg > 0 else "B"}'
        with Sk(d, plane(d, 'X', xm, name + '_P'), name) as s:
            s.poly([(xm, top - a, zl - sg * 0.3), (xm, top - a, zl), (xm, top, zl + sg * b), (xm, top + 0.3, zl + sg * b), (xm, top + 0.3, zl - sg * 0.3)])
        feat(d, s.feat, name, x1 - x0, True, mode=MID, lo=0.01)


# R1f lug pocket (hub rev D3: the lugs grown out to r 36.8 into seam-split pockets in our collar; shoulder study,
# 2026-11-12). Offsets are X from the yaw axis on each lug's side. Our pocket edge: the hub's outer edge + 0.2, the hub's edge
# capped so our wall to the skin keeps >= 1.2 (skin at Z 5.5: 36.3 at Y 288 ... 38.1 at Y 294 ... 38.5 at Y 298).
# D3 as built by the shoulder study (decision 2026-11-13 01:35Z): lug Z faces Z 1.0 / 11.0; outer edge X offset 34.4 for
# Y 288-294.5, stepping to 36.35 for Y 294.5-297.6 (45 deg top chamfer 36.35 @ Y 296.7 to the land 35.45 @ 297.6); R1.2 Z roots
# along Y 296 out to X 35.45 (tangents Y 294.8, |Z| 6.2); R0.5 inside corner at (34.4, 294.5). Our pocket 0.2 outside:
# wall to the skin (at Z 5.5) 1.7 at Y 288, 1.55 at Y 294.3, 1.95 at Y 297.8.
R1F_POCKET_DEEP = [(287.5, 34.6), (294.3, 34.6), (294.3, 36.55), (297.8, 36.55)]      # R1f (D3 with the step and column)
# R1g (2026-11-13, shoulder study): the lug loses its step and column (straight outer face at X offset 34.4 up to the
# spigot underside), so the pocket is X offset 34.6 for the whole lug height up to our floor; no cut into the collar
R1F_POCKET = R1F_POCKET_DEEP if os.environ.get('ARM_LUG_POCKET_DEEP') == '1' else [(287.5, 34.6), (295.75, 34.6)]
R1F_POCKET_TOP = 297.8 if os.environ.get('ARM_LUG_POCKET_DEEP') == '1' else 295.75
R1F_RELIEF_OUT = 36.3 if os.environ.get('ARM_LUG_POCKET_DEEP') == '1' else 35.2      # R1g: the R1.2 roots end at the lug face (34.4)
R1F_LUG_SIDES = (-1, 1)      # the -X lug (theta 180) and the +X lug (theta 0)


def r1f_on():
    return M.R1D and os.environ.get('ARM_LUG_POCKET', '1' if M.ARM_REV == '2' else '0') == '1'


def r1f_lug_web(d, sg, zl):
    """R1f: a web from each hub post out to our wall, Y 288-295.7 (our floor), from the lug face (zl) to 12 off the seam, so the
    lug's Z face bears on one flat face r 18.5-35 instead of the cantilevered post. Outside the slot, clear of the bolt (r 20-26)
    and of the harness (it runs between the post pairs, X 151.75-189.25). Kept inside the skin: hypot(off, 12) < skin r."""
    if not r1f_on():
        return
    z1 = CZ + sg * 12.0
    zc, dz = (zl + z1) / 2, abs(z1 - zl)
    for k, side in enumerate(R1F_LUG_SIDES):
        name = f'R1F_WEB{k}{"F" if sg > 0 else "B"}'
        prof = [(26.0, 288.0), (34.0, 288.0), (35.6, 295.7), (26.0, 295.7)]      # from 26.0: merges with the round post top (27.0 left a 0.3 slot)
        with Sk(d, plane(d, 'Z', zc, name + '_P'), name) as s:
            s.poly([(HX + side * o, y, zc) for o, y in prof])
        feat(d, s.feat, name, dz, False, mode=MID, lo=0.01)


def r1f_lug_pocket(d, sg, zl):
    """R1f: (1) the seam pocket for the extended lug, |Z - CZ| < SLOT_CL + 5.0, out to R1F_POCKET, Y 287.5-297.8;
    (2) the root relief for the hub's R1.2 Z roots, which now run out to r 35.8 at Y 296 (tangent Y 294.8 / Z +-6.2): Y 294.3-296.4,
    from the face out to 1.3 past it with a 45 deg lower edge, offsets 18.3-36.3."""
    if not r1f_on():
        return
    zc, dz = CZ + sg * (abs(zl - CZ) - 0.5) / 2, abs(zl - CZ) + 0.5      # Z from -0.5 (into the cut-away half) to the face
    for k, side in enumerate(R1F_LUG_SIDES):
        tag = f'{k}{"F" if sg > 0 else "B"}'
        prof = [(18.3, 287.5)] + [(o, y) for y, o in R1F_POCKET] + [(18.3, R1F_POCKET_TOP)]
        with Sk(d, plane(d, 'Z', zc, f'R1F_POCKET{tag}_P'), f'R1F_POCKET{tag}') as s:
            s.poly([(HX + side * o, y, zc) for o, y in prof])
        feat(d, s.feat, f'R1F_POCKET{tag}', dz, True, mode=MID, lo=0.01)
        # (no relief needed for the hub's R0.5 inside corner at (34.4, 294.5): our wall's inner face there is at r 35.0-35.2,
        # 0.6+ outside it; a relief cut found nothing to remove, 2026-11-12)
        # root relief, extruded along X over offsets 18.3-36.3
        o0, o1 = 18.3, R1F_RELIEF_OUT
        xm = HX + side * (o0 + o1) / 2
        zf = zl
        rel = [(294.3, zf - sg * 0.3), (294.3, zf), (295.6, zf + sg * 1.3), (296.4, zf + sg * 1.3), (296.4, zf - sg * 0.3)]
        with Sk(d, plane(d, 'X', xm, f'R1F_ROOTREL{tag}_P'), f'R1F_ROOTREL{tag}') as s:
            s.poly([(xm, y, z) for y, z in rel])
        feat(d, s.feat, f'R1F_ROOTREL{tag}', o1 - o0, True, mode=MID, lo=0.01)
        # (no 0.5 breaks at the bore edge: as planar cuts at offset 35.9 they left knife-thin slivers against the curved bore
        # (gate, 2026-11-12), and the D3 hub needs none: its column top is chamfered 45 deg and the strip's vertical edges are sharp)


R1F_PLATE = (18.96, 34.2, 288.2, float(os.environ.get('ARM_PLATE_TOP', '294.6')))      # r1g4: ARM_PLATE_TOP=294.7; the lug plate's flat area: X offset, Y (main face only, 2026-11-13)


def r1f_plate_lump(d, sg, zl):
    """R1f FEA only (ARM_PLATE_LUMP=1): the lug plates lumped into our part, inside the plate outline only. A boss on our lug face
    (zl, the real 0.5 slot) out to the lug's Z face (CZ +- 5.0), over R1F_PLATE, with the plate's Dia 3.6 bolt hole; outside the
    outline the real 0.5 gap stays, so the lug's step and column carry nothing."""
    if not (r1f_on() and os.environ.get('ARM_PLATE_LUMP') == '1'):
        return
    z0, z1 = CZ + sg * 5.0, zl + sg * 0.05      # 0.05 into our face so the boss merges
    zc, dz = (z0 + z1) / 2, abs(z1 - z0)
    x0, x1, y0, y1 = R1F_PLATE
    for k, side in enumerate(R1F_LUG_SIDES):
        tag = f'{k}{"F" if sg > 0 else "B"}'
        with Sk(d, plane(d, 'Z', zc, f'R1F_PLATE{tag}_P'), f'R1F_PLATE{tag}') as s:
            s.poly([(HX + side * o, y, zc) for o, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])
        feat(d, s.feat, f'R1F_PLATE{tag}', dz, False, mode=MID, lo=0.01)
        bx = HUB_COLS[0][0] if side < 0 else HUB_COLS[1][0]
        with Sk(d, plane(d, 'Z', zc, f'R1F_PLATEHOLE{tag}_P'), f'R1F_PLATEHOLE{tag}') as s:
            s.circle((bx, HUB_COLS[0][1], zc), float(os.environ.get('ARM_PLATE_HOLE_R', '2.2')))      # the plate's Dia 4.4 hole (was 3.6)
        feat(d, s.feat, f'R1F_PLATEHOLE{tag}', dz + 0.04, True, mode=MID, lo=0.01)


def r1c_fins(d, sg, zl):
    # R1c fins: each hub post carries the hub joint's lift-off tie as Y-shear at its lug face (about 155 N per post at G90,
    # 43 MPa across the layers at a bare Dia 9 post root). A 9 mm fin from the post toward -Y (Y 276 to the post's centre),
    # from the lug-face level out to 0.4 into the skin, makes the root about 9 x 16: about 8 MPa. Cut by the bolt holes below.
    for i, q in enumerate(HUB_COLS):
        x = q[0]
        ys = list(np.round(np.arange(HUB_POST_Y, FIN_END - 0.01, -0.7), 2)) + [FIN_END]   # grown (2026-11-11): into the seam post; dense samples follow the skin
        top = []
        for y in ys:
            t_in, t_out = skin_hits((x, y), sg)
            top.append((y, CZ + sg * min(t_in + 0.4, t_out - 1.5)))      # 0.4 into the skin: clear of the bolt counterbore's exit chamfer (starts 2 inside the outer skin)
        pts = [(HUB_POST_Y, zl)] + top + [(FIN_END, zl)]      # full depth from the lug-face level to the skin
        with M.Sk(d, M.plane(d, 'X', x, f'R1C_FIN{i}_P'), f'R1C_FIN{i}') as s_:
            s_.poly([(x, y, z) for y, z in pts])
        M.feat(d, s_.feat, f'R1C_FIN{i}', 9.0, False, mode=M.MID, lo=0.01)


# R1h (2026-11-13): harness tie point in the back half. A bridge on the -X inner wall at the neck (Y 255-261), standing
# on the seam face (the back half prints on it, so no support): a bar 2.0 thick (X 147.9-149.9) 1.6 off the wall (inner face X 146.3),
# two posts 1.5 long at its ends embedded 0.7 into the wall, and a 3.0 x 1.6 slot between them for a 2.5 x 1.0 cable tie passing along
# Z round the bar and the bundle. 4.0 deep (Z CZ-4 to CZ). Every corner the wires can touch is rounded: the outline's vertical edges
# R 0.5 and the lower edges R 0.5, both as fillets on the solid (2026-11-13; see r1h_tie_bridge). The seam face stays flat.
TIE_BRIDGE = os.environ.get('ARM_TIE_BRIDGE', '1' if M.ARM_REV == '2' else '0') == '1'
TIE = dict(x_wall=145.6, x_bar0=147.9, x_bar1=149.9, y0=255.0, y1=261.0, post=1.5, depth=4.0, r=0.5)
# Keystone 3568 ATO blade fuse holder (16.0 x 7.4 x 17.0 mm incl. Littelfuse 0997010.WXN 10A 58V fuse):
# snap-in cradle integrated into back-half neck cavity (+X side, clear of -X harness, UA_POSTS, HUB_COLS, and elbow drum).
FUSE_CRADLE = dict(x0=170.3, x1=181.7, y0=259.0, y1=280.0, wall=1.8, depth=17.5, wire_w=5.0, seam_drop=0.8)


def keystone_3568_cradle(d):
    """Integrated zero-support snap-in cradle for Keystone 3568 + Littelfuse 0997010.WXN 10A ATO fuse (F-19).
    Extrudes from Z=CZ-seam_drop to 1.0 mm inside the curved back outer skin (Offset-From-Surface, same as post_z),
    then cuts the 7.8 x 16.4 x 17.5 mm holder pocket and 5.0 mm +-Y wire slots opening at the seam for tool-free swaps."""
    fc = FUSE_CRADLE
    xc, yc = (fc['x0'] + fc['x1']) / 2, (fc['y0'] + fc['y1']) / 2
    t_in, t_out = skin_hits((xc, yc), -1, 'Z', 'upper')
    zo = CZ - t_out
    z0 = CZ - fc['seam_drop']
    want = (fc['x1'] - fc['x0']) * (fc['y1'] - fc['y0']) * (t_in - fc['seam_drop'])
    with Sk(d, plane(d, 'Z', z0, 'FUSE_CRADLE_P'), 'FUSE_CRADLE') as s:
        s.poly([(fc['x0'], fc['y0'], z0), (fc['x1'], fc['y0'], z0), (fc['x1'], fc['y1'], z0), (fc['x0'], fc['y1'], z0)])
    fm = d.FeatureManager
    built = False
    for rev in (True, False):
        for orev in (False, True):
            v0 = vol(d)
            d.ClearSelection2(True)
            s.feat.Select2(False, 0)
            sd = d.SelectionManager.CreateSelectData
            sd.Mark = 1
            d.Extension.SelectByID2('', 'FACE', xc * m, yc * m, zo * m, True, 1, NUL, 0)
            f = fm.FeatureExtrusion3(True, False, rev, 5, 0, 1.0 * m, 1.0 * m, False, False, False, False, 0, 0, orev, False,
                                     False, False, True, False, True, 0, 0, False)
            if f is None:
                continue
            d.ForceRebuild3(False)
            dv = vol(d) - v0
            vals = []
            for fface in (f.GetFaces or []):
                b = fface.GetBox
                vals += [b[2] * 1e3, b[5] * 1e3]
            right_way = bool(vals) and (sum(vals) / len(vals) < z0) and (len(bodies(d)) == 1)
            print(f'   FUSE_CRADLE rev={rev} orev={orev}: dv={dv:.0f} (want ~{want:.0f}) right_way={right_way}', flush=True)
            if right_way and 0.65 * want < dv < 1.35 * want:
                f.Name = 'FUSE_CRADLE'
                print(f'  FUSE_CRADLE built: dv={dv:.0f} mm3 (rev={rev} orev={orev})', flush=True)
                built = True
                break
            d.EditUndo2(1)
        if built:
            break
    if not built:
        raise SystemExit('FUSE_CRADLE extrude failed')
    # Cut 7.8 x 16.4 x 17.5 mm pocket for Keystone 3568 + ATO fuse (opens toward +Z seam)
    w_ = fc['wall']
    z_top = CZ + 0.5
    with Sk(d, plane(d, 'Z', z_top, 'FUSE_POCKET_P'), 'FUSE_POCKET') as sp:
        sp.poly([(fc['x0'] + w_, fc['y0'] + w_ + 0.5, z_top), (fc['x1'] - w_, fc['y0'] + w_ + 0.5, z_top),
                 (fc['x1'] - w_, fc['y1'] - w_ - 0.5, z_top), (fc['x0'] + w_, fc['y1'] - w_ - 0.5, z_top)])
    feat(d, sp.feat, 'FUSE_POCKET', fc['depth'] + fc['seam_drop'] + 0.5, True, want=(2, -1, z_top))
    # Cut 5.0 mm wide +-Y wire slots for 16 AWG crimp leads
    hw = fc['wire_w'] / 2
    with Sk(d, plane(d, 'Z', z_top, 'FUSE_WIRES_P'), 'FUSE_WIRES') as sw_:
        sw_.poly([(xc - hw, fc['y0'] - 0.5, z_top), (xc + hw, fc['y0'] - 0.5, z_top),
                  (xc + hw, fc['y1'] + 0.5, z_top), (xc - hw, fc['y1'] + 0.5, z_top)])
    feat(d, sw_.feat, 'FUSE_WIRES', fc['depth'] + fc['seam_drop'] - 1.0, True, want=(2, -1, z_top))


def r1h_tie_bridge(d):
    # (2026-11-13) the sketch is the sharp outline; the rounds are SolidWorks fillets: the shapely-rounded outline came out as
    # dozens of short straight segments, and a lower-edge fillet over them failed (100 edges, not tangent)
    t_ = TIE
    ya, yb = t_['y0'] + t_['post'], t_['y1'] - t_['post']
    pts = [(t_['x_wall'], t_['y0']), (t_['x_bar1'], t_['y0']), (t_['x_bar1'], t_['y1']), (t_['x_wall'], t_['y1']),
           (t_['x_wall'], yb), (t_['x_bar0'], yb), (t_['x_bar0'], ya), (t_['x_wall'], ya)]
    rr = t_['r']
    zc = CZ - t_['depth'] / 2
    with Sk(d, plane(d, 'Z', zc, 'R1H_TIE_P'), 'R1H_TIE') as s:
        s.poly([(x, y, zc) for x, y in pts])
    feat(d, s.feat, 'R1H_TIE', t_['depth'], False, mode=MID, lo=0.01)
    zb = CZ - t_['depth']
    inbox = lambda q: t_['x_wall'] - 0.05 < q[0] < t_['x_bar1'] + 0.05 and t_['y0'] - 0.05 < q[1] < t_['y1'] + 0.05
    # vertical edges of the outline (convex bar corners, the slot's concave corners), the part between the seam and Z CZ-4
    vert = [e for e in M.edges_where(d, lambda q: inbox(q) and zb - 0.02 < q[2] < CZ + 0.02)
            if abs(np.subtract(e.GetCurveParams3.StartPoint[:2], e.GetCurveParams3.EndPoint[:2])).max() < 1e-6
            and abs(e.GetCurveParams3.StartPoint[2] - e.GetCurveParams3.EndPoint[2]) * 1000 > t_['depth'] - 0.1]
    print('  R1H_TIE vertical edges', len(vert), flush=True)
    if vert and M.fillet_edges(d, vert, [rr, 0.3], 'R1H_TIE_VR') is None:
        free = [e for e in vert if e.GetCurveParams3.StartPoint[0] * 1000 > t_['x_wall'] + 0.05]      # without the edges on the wall
        print('  R1H_TIE vertical edges off the wall', len(free), flush=True)
        if free:
            M.fillet_edges(d, free, [rr, 0.3], 'R1H_TIE_VR')
    # every lower edge of the bridge (bar and posts) except where it meets the wall
    low = [e for e in M.edges_where(d, lambda q: abs(q[2] - zb) < 0.02 and inbox(q))
           if max(e.GetCurveParams3.StartPoint[0], e.GetCurveParams3.EndPoint[0]) * 1000 > t_['x_wall'] + 0.05]
    print('  R1H_TIE lower bar edges', len(low), flush=True)
    if low:
        M.fillet_edges(d, low, [rr, 0.3], 'R1H_TIE_LOWR')
    print('  R1H_TIE built', d.FeatureByName('R1H_TIE') is not None, 'vertical round', d.FeatureByName('R1H_TIE_VR') is not None, 'lower round', d.FeatureByName('R1H_TIE_LOWR') is not None, flush=True)


def upper_half(front):
    job = 'front' if front else 'back'
    d, p = open_copy(job)
    cut_half_space(d, 'Z', CZ, 1 if front else -1, 'OTHER_HALF')
    sg = 1 if front else -1
    for i, q in enumerate(UA_POSTS):
        post_z(d, f'SEAM_POST{i}', q, sg)
    zl = CZ + sg * (HUB_LUG_HZ + SLOT_CL)                                     # lug face in this half (R1f: ARM_SLOT_CL)
    for i, q in enumerate(HUB_COLS):                                          # posts from the lug face out to the skin; the lug
        post_z(d, f'HUB_POST{i}', (q[0], HUB_POST_Y), sg, z0=zl)              # sits between them, its bolt locating it
    if M.R1C:
        r1c_fins(d, sg, zl)
        r1d_post_trim(d)
        r1f_lug_web(d, sg, zl)
        r1d_slot_break(d, sg, zl)
        r1f_lug_pocket(d, sg, zl)
    if front:
        z_cyl(d, 'SEAM_INSERTS', UA_POSTS, 2.0, CZ - 0.01, CZ + 6.5, True)
        z_cyl(d, 'SEAM_PILOTS', UA_POSTS, 1.6, CZ + 6.4, CZ + 10.0, True)
        z_cyl(d, 'HUB_INSERTS', HUB_COLS, 2.0, zl - 0.01, zl + 6.5, True)
        z_cyl(d, 'HUB_PILOTS', HUB_COLS, 1.6, zl + 6.4, zl + 10.0, True)
    else:
        z_cyl(d, 'SEAM_HOLES', UA_POSTS, 1.7, CZ + 0.5, CZ - 60.0, True)
        z_cyl(d, 'SEAM_CBORES', UA_POSTS, 3.25, CZ - 12.0, CZ - 60.0, True)   # heads 12 below the seam: M3 x 18 into 5.7
        z_cyl(d, 'HUB_HOLES', HUB_COLS, 1.7, zl + 0.5, CZ - 60.0, True)
        z_cyl(d, 'HUB_CBORES', HUB_COLS, 3.0 if M.R1D else 3.25, zl - 7.0, CZ - 60.0, True)    # M3 x 25 through the lug into 5.7; R1d: Dia 6.0 (DIN 912 socket head Dia 5.5) so the post top at Y 295.7 keeps 0.7 over it
        if TIE_BRIDGE:
            r1h_tie_bridge(d)
        if M.ARM_REV == '2':
            keystone_3568_cradle(d)
    finish(d, p, job)


def exit_chamfer(d, name, q, sign, axis, master, r0=3.25, w=2.5):
    """45 deg chamfer where a counterbore leaves the sloped skin: a cone from r0 2 mm inside the skin out to r0 + w + 2
    1 mm past it, so the hole edge is no knife edge."""
    t_out = skin_hits(q, sign, axis, master)[1]
    c0 = AX[axis][1]
    a0, a1 = c0 + sign * (t_out - 2.0), c0 + sign * (t_out + 1.0 + w)
    i, _, (j, k) = AX[axis]
    with Sk(d, plane(d, 'X' if axis == 'Z' else 'Z', q[0] if axis == 'Z' else q[1], name + '_P'), name) as s:
        prof = [(0.0, a0), (r0, a0), (r0 + 3.0 + w, a1), (0.0, a1)]
        if axis == 'Z':
            s.poly([(q[0], q[1] + rr, a) for rr, a in prof])
            centerline(s, (q[0], q[1], a0 - 5 * sign), (q[0], q[1], a1 + 5 * sign))
        else:
            s.poly([(a, q[0] + rr, q[1]) for rr, a in prof])
            centerline(s, (a0 - 5 * sign, q[0], q[1]), (a1 + 5 * sign, q[0], q[1]))
    revolve(d, s.feat, name, None, True)


def fore_shell(side):
    job = 'inboard' if side == 'in' else 'outboard'
    d, p = open_copy(job)
    cut_half_space(d, 'X', HX, -1 if side == 'in' else 1, 'OTHER_HALF')
    if side == 'out':
        # the disc: inside r 30 everywhere, and the inner layer of the lap band; the shell keeps the rest
        region_x(d, 'DISC_FULL', disc_region(R_FULL), OUT['inner'] - 3.0, OUT['outer'] + 1.0)
        region_x(d, 'DISC_LAP', disc_region(R_LAP_OUT), OUT['inner'] - 3.0, OUT['lap'])
        x_holes(d, 'LAP_HOLES', [P(SCREW_R, a) for a in SCREW_PHI], 1.7, OUT['lap'] - 0.1, OUT['outer'] + 1.0)
        x_holes(d, 'LAP_CBORES', [P(SCREW_R, a) for a in SCREW_PHI], 3.1, OUT['outer'] - 2.0, OUT['outer'] + 1.0)
    else:
        region_x(d, 'DISC_FULL', disc_region(R_FULL), IN['floor'] - 0.01, IN['inner'] + 3.0)
        region_x(d, 'DISC_LAP', disc_region(R_LAP), IN['floor'] - 0.01, IN['lap'])
        ins_d = 4.8 if M.ARM_REV == '2' else 5.8
        x_holes(d, 'LAP_INSERTS', [P(SCREW_R, a) for a in SCREW_PHI], 2.0, IN['lap'] - 0.1, IN['lap'] + ins_d)      # Rev 2: M3 x 4.0 (4.8 mm) + 0.9 mm Ø3.2 tip
        x_holes(d, 'LAP_TIPS', [P(SCREW_R, a) for a in SCREW_PHI], 1.6, IN['lap'] + ins_d - 0.1, IN['inner'] + 0.1)
    sg = -1 if side == 'in' else 1
    for i, q in enumerate(FA_POSTS):
        post_z(d, f'FA_POST{i}', q, sg, axis='X', master='fore', r=FA_POST_R)
    if side == 'out':
        x_holes(d, 'FA_POST_INSERTS', FA_POSTS, 2.0, HX - 0.01, HX + 6.5)
        x_holes(d, 'FA_POST_PILOTS', FA_POSTS, 1.6, HX + 6.4, HX + 10.0)
    else:
        x_holes(d, 'FA_POST_HOLES', FA_POSTS, 1.7, HX - 60.0, HX + 0.5)
        x_holes(d, 'FA_POST_CBORES', FA_POSTS, 3.25, HX - 60.0, HX - 12.0)   # heads 12 from the seam: M3 x 18 into 5.7
    finish(d, p, job)


def disc(side):
    job = 'disc_in' if side == 'in' else 'disc_out'
    d, p = open_copy(job)
    if side == 'out':
        cut_half_space(d, 'X', OUT['inner'] - 5.5, 1, 'PAST_DISC')            # keeps X > 193.5 (output boss and locating bosses)
        region_x(d, 'ROOT_OUTER', root_region(R_FULL), OUT['lap'], OUT['outer'] + 1.0)
        region_x(d, 'ROOT_INNER', root_region(R_LAP_OUT), OUT['inner'] - 6.0, OUT['lap'])
        x_holes(d, 'LAP_INSERTS', [P(SCREW_R, a) for a in SCREW_PHI], 2.0, OUT['inner'] - 0.5, OUT['lap'] + 0.1)
        # lightening: six pockets under the cap ring (r 19.5-31, 8.6 deep from the recess floor), 3 mm spokes between them
        for k in range(6):
            arc_band(d, f'LIGHTEN{k}', 19.5, 31.0, 60.0 * k + 3.5, 60.0 * k + 56.5, 201.0, OUT['outer'] - 1.4, cut=True)
    else:
        cut_half_space(d, 'X', IN['inner'] + 0.5, -1, 'PAST_DISC')
        cut_half_space(d, 'X', IN['floor'], 1, 'UNDER_POCKET')
        region_x(d, 'ROOT_POCKET_SIDE', root_region(R_LAP), IN['floor'] - 1.0, IN['lap'])
        region_x(d, 'ROOT_SLOT_SIDE', root_region(R_FULL), IN['lap'], IN['inner'] + 1.0)
        x_holes(d, 'LAP_HOLES', [P(SCREW_R, a) for a in SCREW_PHI], 1.7, IN['floor'] - 1.0, IN['lap'] + 0.1)
        _cb_d = 2.0 if M.ARM_REV == '2' else 1.2   # Rev 2: ISO 7380 M3 button heads recessed 0.35 mm below pocket floor (F-20)
        x_holes(d, 'LAP_CBORES', [P(SCREW_R, a) for a in SCREW_PHI], 3.1, IN['floor'] - 1.0, IN['floor'] + _cb_d)
    finish(d, p, job)


def ring():
    """RS02 mounting ring: bore for the RS02's Ø65 back, 6 x M3 on Ø73 (button heads in 2 mm counterbores on the rib side),
    four slots on the rib side for the halves' keys, a window for the RS02's plug and a notch for its unused socket. Prints
    flat on its RS02 face."""
    region, name = NAMES['ring']
    p = DIRS[region] / (name + '.SLDPRT')
    d = M.new_part(p)
    x0, x1 = M.BULKHEAD[0] + 0.1, M.BULKHEAD[1]
    r_in, r_out = 32.75, M.DRUM['r'] - M.SHELL_T - 0.2
    if M.ARM_REV == '2':
        # Stepped bore behind RS02 back (X < 152.0): r_in_rear=29.5 gives 3.70 mm radial wall around M3x20 + Ø6 washer CBs (F-18)
        x_step = 152.0
        r_in_rear = 29.5
        x_revolve(d, 'RING', [(x0, r_in_rear), (x_step, r_in_rear), (x_step, r_in), (x1, r_in), (x1, r_out), (x0, r_out)])
    else:
        x_revolve(d, 'RING', [(x0, r_in), (x1, r_in), (x1, r_out), (x0, r_out)])
    # slots for the halves' four keys, each running out through the rim the way its key comes in (back half -Z, front +Z)
    for k, q in enumerate(M.RIB_KEYS):
        c, cf = M.KEY_CL, (M.KEY_CL_FREE if q[0] > -20 else M.KEY_CL)    # keys 0 and 3: their +Y faces never bear first
        out = (q[2] - 20.0, q[3] + c) if q[2] < 0 else (q[2] - c, q[3] + 20.0)
        M.rect_x(d, f'KEY_SLOT{k}', (q[0] - c, q[1] + cf, out[0], out[1]), x0 - 1.0, x1 + 1.0, cut=True)     # right through
        g = M.KEY_ROOT_R + 0.1      # mouth relief for the keys' root rounds, all round
        inner = (out[0], out[1] + g) if q[2] < 0 else (out[0] - g, out[1])
        M.rect_x(d, f'SLOT_MOUTH{k}', (q[0] - c - g, q[1] + cf + (g if cf == c else 0.0), *inner), x0 - 1.0, x0 + g, cut=True)   # the free faces' 1 mm clears the root round
    # trim the wedges where a slot wall meets the rim at a grazing angle (they would print as slivers)
    for k, q in enumerate(M.RIB_KEYS):
        sz = -1 if q[2] < 0 else 1
        if q[0] < -20:      # keys 1 and 2: the slot's outer wall runs out almost along the rim
            inner = q[3] if q[2] < 0 else q[2]
            box_ = (-45.0, q[0] + 0.2, *sorted((sz * (abs(inner) - M.KEY_ROOT_R - 0.1), sz * 60.0)))   # from the mouth relief's inner edge
        else:               # keys 0 and 3: the tip of the wedge beside the slot's outer wall, below the flank
            box_ = (q[1] + M.KEY_CL_FREE - 0.3, q[1] + M.KEY_CL_FREE + 3.0, *sorted((sz * 38.4, sz * 44.0)))
        M.rect_x(d, f'SLOT_TRIM{k}', box_, x0 - 1.0, x1 + 1.0, cut=True)
        if q[0] > -20:      # keys 0 and 3: clear the round where the key meets the drum wall, at the flank's outer end
            M.rect_x(d, f'SLOT_WALL_ROUND{k}', (q[0] - 2.5, q[0] + 0.1, *sorted((sz * 40.3, sz * 44.0))), x0 - 1.0, x1 + 1.0, cut=True)
    holes = [P(36.5, a) for a in M.RING_SCREWS]
    if M.ARM_REV == '2':
        # 1.4 x 45 deg chamfer clears Rev 2 R1.2 RIB_CORNER without overlapping r=36.5+3.3=39.8 CBs (41.3-1.4=39.9)
        x_revolve(d, 'RIB_CLEAR', [(x0 - 0.1, r_out - 1.5), (x0 + 1.5, r_out + 0.1), (x0 - 0.1, r_out + 0.1)], cut=True)
        x_holes(d, 'RS02_SCREWS', holes, 1.7, x0 - 1, x1 + 1)
        x_holes(d, 'RS02_CBORES', holes, 3.3, x0 - 0.01, x0 + 3.8)   # M3x20 DIN 912 + Ø6 DIN 433 washer = 3.5 mm (0.3 mm recessed)
    else:
        x_revolve(d, 'RIB_CLEAR', [(x0 - 0.1, r_out - 2.3), (x0 + 2.3, r_out + 0.1), (x0 - 0.1, r_out + 0.1)], cut=True)
        x_holes(d, 'RS02_SCREWS', holes, 1.7, x0 - 1, x1 + 1)
        x_holes(d, 'RS02_CBORES', holes, 3.1, x0 - 0.01, x0 + 2.0)
    # socket window (the plug goes in through it on the bench and its cable leaves up the neck) and the notch for the unused socket
    S = M.SOCKET
    _r_win = 28.5 if M.ARM_REV == '2' else (r_in - 1.0)
    arc_band(d, 'SOCKET_WINDOW', _r_win, r_out + 1.0, S['phi'] - S['half'], S['phi'] + S['half'], x0 - 1.0, x1 + 1.0, cut=True)
    # the screw heads that hold the socket tabs stand 2.4 proud of the flange (Ø5.6 on r 36.5 at phi 20, 180 and 340)
    # (the two beside the window as 3 mm deep steps running on from the window edges, so no sliver is left between them)
    x_holes(d, 'TAB_HEAD_BOTTOM', [P(36.5, 180.0)], 3.7, x1 - 3.0, x1 + 1.0)
    arc_band(d, 'TAB_HEAD_STEP_HI', r_in - 1.0, 40.4, S['phi'] + S['half'] - 0.5, 26.0, x1 - 3.0, x1 + 1.0, cut=True)
    arc_band(d, 'TAB_HEAD_STEP_LO', r_in - 1.0, 40.4, 334.0, 360.0 + S['phi'] - S['half'] + 0.5, x1 - 3.0, x1 + 1.0, cut=True)
    arc_band(d, 'SOCKET_NOTCH', r_in - 1.0, S['notch_r'], S['other'] - S['half'], S['other'] + S['half'], x0 - 1.0, x1 + 1.0, cut=True)
    d.ForceRebuild3(False)
    e, w = L(), L()
    d.Save3(1, e, w)
    for ext in ('.stl', '.step'):
        d.Extension.SaveAs(str(EXP[region] / (name + ext)), 0, 1, NUL, e, w)
    fine_stl(d, M.WIP / f'{name}.stl')
    print('  bodies', bodies(d), flush=True)
    sw.CloseDoc(d.GetTitle)


def stub_retainer():
    """Printed clamping & axial retainer collar for the split upper-arm elbow 6808 stub (F-21) + OTS Amazon 25 mm silicone grommet seat.
    Seats flush on stub end face (X 131.5..134.0, 2.5 mm thick, r 12.5..21.1 -> Ø25.0 mm grommet hole), axially retains the 6808
    inner race (r 20..21.1, clear of seal & STUB_PASS r=21.5), and clamps the front/back split stub halves together with 2 x M2.5x8
    ISO 10642 flush countersunk screws at r=17.7 (100% clear of Ø30 mm silicone grommet flange)."""
    region, name = NAMES['stub_retainer']
    p = DIRS[region] / (name + '.SLDPRT')
    d = M.new_part(p)
    x0 = M.STUB['x0']
    # 2.5 mm thick flat collar X=[131.5..134.0], r=[12.5..21.1] (Ø25.0 mm snap-in seat for standard Amazon 25 mm / 20 mm ID silicone grommet)
    x_revolve(d, 'RETAINER', [(x0 - 2.5, 12.5), (x0, 12.5), (x0, 21.1), (x0 - 2.5, 21.1)])
    pts = [(CY, CZ - 17.7), (CY, CZ + 17.7)]
    x_holes(d, 'SCREW_HOLES', pts, 1.4, x0 - 3.0, x0 + 0.5)
    # 90 deg flush countersinks for M2.5 ISO 10642 heads (Ø5.0 -> Ø5.2 at X=131.5, depth 1.25 mm)
    for k, (yy, zz) in enumerate(pts):
        pl = plane(d, 'Z', zz, f'CSK{k}_P')
        with Sk(d, pl, f'CSK{k}') as s:
            s.poly([(x0 - 2.7, yy + 1.3, zz), (x0 - 2.7, yy + 2.8, zz), (x0 - 2.5, yy + 2.6, zz),
                    (x0 - 1.25, yy + 1.35, zz), (x0 - 1.25, yy + 1.3, zz)])
            centerline(s, (x0 - 3.5, yy, zz), (x0 + 1.0, yy, zz))
        revolve(d, s.feat, f'CSK{k}', None, True)
    d.ForceRebuild3(False)
    e, w = L(), L()
    d.Save3(1, e, w)
    EXP[region].mkdir(parents=True, exist_ok=True)
    for ext in ('.stl', '.step'):
        d.Extension.SaveAs(str(EXP[region] / (name + ext)), 0, 1, NUL, e, w)
    fine_stl(d, M.WIP / f'{name}.stl')
    print('  bodies', bodies(d), flush=True)
    sw.CloseDoc(d.GetTitle)


def pin():
    """Locating pin, Ø3.95 x 8.7 with 0.4 chamfers and a 0.3 flat (prints lying on the flat)."""
    region, name = NAMES['pin']
    p = DIRS[region] / (name + '.SLDPRT')
    d = M.new_part(p)
    r, L_, c = 1.975, 8.7, 0.4
    x_revolve(d, 'PIN', [(150.0, 0.0), (150.0, r - c), (150.0 + c, r), (150.0 + L_ - c, r), (150.0 + L_, r - c), (150.0 + L_, 0.0)])
    with Sk(d, plane(d, 'X', 150.0 + L_ / 2, 'FLAT_P'), 'FLAT') as s:
        yc = CY - r + 0.3
        s.poly([(150.0 + L_ / 2, yc - 3, CZ - 3), (150.0 + L_ / 2, yc, CZ - 3), (150.0 + L_ / 2, yc, CZ + 3), (150.0 + L_ / 2, yc - 3, CZ + 3)])
    feat(d, s.feat, 'FLAT', L_ + 2, True, mode=MID, lo=0.01)
    d.ForceRebuild3(False)
    e, w = L(), L()
    d.Save3(1, e, w)
    for ext in ('.stl', '.step'):
        d.Extension.SaveAs(str(EXP[region] / (name + ext)), 0, 1, NUL, e, w)
    print('  bodies', bodies(d), flush=True)
    sw.CloseDoc(d.GetTitle)


def fea_upper():
    """Upper-arm FEA model for the drum, neck and stop: the master (halves as one body) with the RS02 ring merged into the rib
    and the drum wall, the load going in through the ring bore. The key torque path is checked by hand (the merged ring
    carries the torque by its bond, so the zone within 3 mm of the ring is excluded from the drum results). Contact pads on
    the lug end faces carry the stop load where the slot end bears (X 135.7-139.4)."""
    sim = CAD / '_sim' / 'upper-arm'
    sim.mkdir(parents=True, exist_ok=True)
    p = sim / ('UA_ORGANIC_BONDED_v29.SLDPRT' if M.R2 else 'UA_ORGANIC_BONDED_v30.SLDPRT' if M.R1B else (os.environ.get('ARM_FEA_NAME', 'UA_ORGANIC_BONDED_v32.SLDPRT') if M.R1D else 'UA_ORGANIC_BONDED_v31.SLDPRT') if M.R1C else 'UA_ORGANIC_BONDED_v28.SLDPRT')     # v29: R2 trial, v30: R1b, v31: R1c
    shutil.copy(M.OUT['upper'], p)
    e, w = L(), L()
    d = sw.OpenDoc6(str(p), 1, 1, '', e, w)
    r_wall = M.DRUM['r'] - M.SHELL_T
    x_revolve(d, 'RING_BONDED', [(M.RIB[1] - 0.05, 32.75), (M.BULKHEAD[1], 32.75), (M.BULKHEAD[1], r_wall + 0.05), (M.RIB[1] - 0.05, r_wall + 0.05)])
    S = M.SOCKET
    arc_band(d, 'RING_WINDOW', 31.0, r_wall - 0.2, S['phi'] - S['half'], S['phi'] + S['half'], M.RIB[1] + 0.05, M.BULKHEAD[1] + 0.5, cut=True)
    arc_band(d, 'RING_NOTCH', 31.0, S['notch_r'], S['other'] - S['half'], S['other'] + S['half'], M.RIB[1] + 0.05, M.BULKHEAD[1] + 0.5, cut=True)
    lo_, hi_ = M.STOP['lug_phi'] - M.STOP['lug_span'] / 2, M.STOP['lug_phi'] + M.STOP['lug_span'] / 2
    arc_band(d, 'PAD_LO', M.STOP['r0'] + 0.6, M.STOP['r1'] - 0.6, lo_ - 0.4, lo_ + 0.05, 135.7, 139.4, cut=False)
    arc_band(d, 'PAD_HI', M.STOP['r0'] + 0.6, M.STOP['r1'] - 0.6, hi_ - 0.05, hi_ + 0.4, 135.7, 139.4, cut=False)
    d.ForceRebuild3(False)
    print('  bodies', bodies(d), flush=True)
    if len(bodies(d)) != 1:
        raise SystemExit('expected one body')
    d.Save3(1, e, w)
    sw.CloseDoc(d.GetTitle)


OLD_KEYS = [(0.4, 12.0, -37.8, -33.6), (0.4, 12.0, 33.6, 37.8), (33.6, 39.0, -6.0, 6.0)]     # the ring before 2026-11-10


def fea_ring(old=False):
    """RS02 ring FEA model: the ring with 0.3 mm pads on its keys' bearing faces over X 150.9-155.5, where the rib notch
    bears (the notch mouth is relieved over the last 1.2 mm, so the rib never touches the key root). Each pad face is a fixture;
    the torque comes in through the screw holes. old: the ring before 2026-11-10 (9 screws, a top key, no window)."""
    sim = CAD / '_sim' / 'upper-arm'
    src = sim / 'RING_OLD.SLDPRT' if old else DIRS['upper'] / (NAMES['ring'][1] + '.SLDPRT')
    p = sim / ('RING_OLD_PADS.SLDPRT' if old else 'RING_PADS_v3.SLDPRT')
    shutil.copy(src, p)
    e, w = L(), L()
    d = sw.OpenDoc6(str(p), 1, 1, '', e, w)
    keys, bears = (OLD_KEYS, ['y', 'y', 'z']) if old else (M.KEYS, M.BEARS)
    for k, (q, bear) in enumerate(zip(keys, bears)):
        if bear == 'y':
            for s_, v in ((0, q[0]), (1, q[1])):
                pad = (v - 0.3, v, q[2] + 0.3, q[3] - 0.3) if s_ == 0 else (v, v + 0.3, q[2] + 0.3, q[3] - 0.3)
                M.rect_x(d, f'PAD{k}{s_}', pad, 150.9, 155.5, cut=False)
        else:
            for s_, v in ((0, q[2]), (1, q[3])):
                pad = (q[0] + 0.3, q[1] - 0.3, v - 0.3, v) if s_ == 0 else (q[0] + 0.3, q[1] - 0.3, v, v + 0.3)
                M.rect_x(d, f'PAD{k}{s_}', pad, 150.9, 155.5, cut=False)
    d.ForceRebuild3(False)
    print('  bodies', bodies(d), flush=True)
    if len(bodies(d)) != 1:
        raise SystemExit('expected one body')
    d.Save3(1, e, w)
    sw.CloseDoc(d.GetTitle)


def fea_contact():
    """Upper-arm FEA model with the RS02 ring as its own body in its printed clearances (0.2 radial, 0.1 axial, dogs in their
    notches), for no-penetration contact: the housing torque then has to go through the two dogs."""
    sim = CAD / '_sim' / 'upper-arm'
    p = sim / 'UA_ORGANIC_CONTACT_v7.SLDPRT'
    shutil.copy(M.OUT['upper'], p)
    e, w = L(), L()
    d = sw.OpenDoc6(str(p), 1, 1, '', e, w)
    f = d.InsertPart3(str(DIRS['upper'] / (NAMES['ring'][1] + '.SLDPRT')), 1, '')
    d.ForceRebuild3(False)
    print('  insert', f is not None, 'bodies', bodies(d), flush=True)
    if len(bodies(d)) != 2:
        raise SystemExit('expected 2 bodies')
    d.Save3(1, e, w)
    sw.CloseDoc(d.GetTitle)


def fea_fore():
    """Bonded FEA model of the forearm: the master (shells and cheek discs as one body)."""
    sim = CAD / '_sim' / 'upper-arm'
    p = sim / 'FA_ORGANIC_BONDED_v10.SLDPRT'
    shutil.copy(M.OUT['fore'], p)
    e, w = L(), L()
    d = sw.OpenDoc6(str(p), 1, 1, '', e, w)
    lo_ = M.STOP['lug_phi'] - M.STOP['travel'] - M.STOP['lug_span'] / 2
    hi_ = M.STOP['lug_phi'] + M.STOP['lug_span'] / 2
    # contact pads on the slot ends, where the lug bears (X 136.7-140.0), for the fixtures of the stop cases
    arc_band(d, 'PAD_LO', M.STOP['r0'] + 0.6, M.STOP['r1'] - 0.6, lo_ - 0.05, lo_ + 0.4, 135.7, 139.4, cut=False)
    arc_band(d, 'PAD_HI', M.STOP['r0'] + 0.6, M.STOP['r1'] - 0.6, hi_ - 0.4, hi_ + 0.05, 135.7, 139.4, cut=False)
    d.ForceRebuild3(False)
    print('  bodies', bodies(d), flush=True)
    d.Save3(1, e, w)
    sw.CloseDoc(d.GetTitle)


def cap(side):
    """Caps: revolved discs with a snap lip; the outboard one is a ring that shows the RS02 output bolt circle."""
    job = 'cap_in' if side == 'in' else 'cap_out'
    region, name = NAMES[job]
    p = DIRS[region] / (name + '.SLDPRT')
    d = M.new_part(p)
    rec = M.CAP['recess']
    if side == 'in':
        x_face, sg, r_out, r_in = IN['outer'], -1, M.CAP['r'], 0.0
        if M.ARM_REV == '2':
            # Clean 0.15 mm radial clearance inside pocket wall (r=37.3 -> lip_r1=37.15) & 1.6 mm lip depth -> 3.9 mm coil room (F-20)
            lip_r0, lip_r1 = M.CAP['r'] - 2.4, M.CAP['r'] - 1.0 - 0.15
        else:
            lip_r0, lip_r1 = M.CAP['r'] - 2.4, M.CAP['r'] - 1.0 + 0.15
    else:
        x_face, sg, r_out, r_in = OUT['outer'], 1, 35.0, 17.0
        lip_r0, lip_r1 = 32.5, 33.65                         # press-fit lip in the groove (r 32.4-33.6), 0.05 interference
    x_seat = x_face - sg * rec                               # bottom of the recess
    lip = x_seat - sg * (1.6 if (side == 'in' and M.ARM_REV == '2') else 1.8)
    if M.ARM_REV == '2':
        # Concept B stepped concentric medallion profile (prints outer-face down with zero supports, unified r=25.5..26.3 step on both sides)
        x_top = x_face + sg * 1.8
        x_step = x_face + sg * 1.2
        r_m0, r_m1 = 25.5, 26.2
        if side == 'in':
            prof = [(x_top, r_in), (x_top, r_m0), (x_step, r_m1), (x_step, r_out - 1.2), (x_face, r_out),
                    (x_seat, r_out), (x_seat, lip_r1), (lip, lip_r1), (lip, lip_r0), (x_seat, lip_r0), (x_seat, r_in)]
        else:
            prof = [(x_top - sg * 0.6, r_in), (x_top, r_in + 0.6), (x_top, r_m0), (x_step, r_m1), (x_step, r_out - 1.2), (x_face, r_out),
                    (x_seat, r_out), (x_seat, lip_r1), (lip, lip_r1), (lip, lip_r0), (x_seat, lip_r0), (x_seat, r_in)]
    else:
        x_top = x_face + sg * 1.4                            # 1.4 proud of the cheek face
        prof = [(x_top, r_in), (x_top, r_out - 1.2), (x_top - sg * 1.2, r_out), (x_seat, r_out), (x_seat, lip_r1),
                (lip, lip_r1), (lip, lip_r0), (x_seat, lip_r0), (x_seat, r_in)]
    x_revolve(d, 'CAP', prof)
    # hollow underside: prints top face down, so the recess opens upward (Rev 2 keeps >= 1.3 mm wall under the stepped bezel)
    _u_in = (x_face - sg * 0.1) if M.ARM_REV == '2' else (x_top - sg * 1.6)
    if side == 'in':
        x_revolve(d, 'UNDERSIDE', [(x_seat - sg * 0.5, 0.0), (x_seat - sg * 0.5, r_out - 3.5), (_u_in, r_out - 3.5), (_u_in, 0.0)], cut=True)
    else:
        x_revolve(d, 'UNDERSIDE', [(x_seat - sg * 0.5, r_in + 2.0), (x_seat - sg * 0.5, 31.0), (_u_in, 31.0), (_u_in, r_in + 2.0)], cut=True)
    # pry notch at the back (phi 90): a 6 x 1.2 slot in the rim
    _x_pry = (x_face + sg * 0.6) if M.ARM_REV == '2' else (x_top - sg * 0.6)
    with Sk(d, plane(d, 'X', _x_pry, 'PRY_P'), 'PRY') as s:
        yc, zc = P(r_out - 0.5, 90.0)
        s.poly([(_x_pry, yc - 3, zc - 1.5), (_x_pry, yc + 3, zc - 1.5), (_x_pry, yc + 3, zc + 1.5), (_x_pry, yc - 3, zc + 1.5)])
    feat(d, s.feat, 'PRY', 1.2, True, mode=MID, lo=0.01)
    d.ForceRebuild3(False)
    e, w = L(), L()
    d.Save3(1, e, w)
    for ext in ('.stl', '.step'):
        d.Extension.SaveAs(str(EXP[region] / (name + ext)), 0, 1, NUL, e, w)
    fine_stl(d, M.WIP / f'{name}.stl')
    print('  bodies', bodies(d), flush=True)
    sw.CloseDoc(d.GetTitle)


if __name__ == '__main__':
    jobs = dict(front=lambda: upper_half(True), back=lambda: upper_half(False), inboard=lambda: fore_shell('in'),
                outboard=lambda: fore_shell('out'), disc_in=lambda: disc('in'), disc_out=lambda: disc('out'),
                caps=lambda: (cap('in'), cap('out')), ring=ring, stub_retainer=stub_retainer, pin=pin,
                fea_upper=fea_upper, fea_fore=fea_fore, fea_contact=fea_contact, fea_ring_old=lambda: fea_ring(True))
    for k in sys.argv[1:] or jobs:
        print('==', k, flush=True)
        jobs[k]()

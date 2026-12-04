"""Hub rev E2 (F-15, D-3, D-4, I-10): widens the P12 dog-leg cable tunnel from 4.5 x 11 mm to 6.0 x 13.0 mm for
2 x 16 AWG + 3 twisted pairs and reorders TUBE_FILLET BEFORE NEW_WIN to eliminate the 0.82 mm bore intrusion.

    LOOK=hub_E2 python hub_e2.py

Starts from cad/_archive/hub_revD3c7/shoulder_hub_left.SLDPRT (arm frame) and translates -3.0 mm in Y to assembly frame.
"""
import inspect
import math
import os
import shutil

import numpy as np

from build_parts import NAMES, STEPD, STL, finish_part, ysk, yaw_rev
from dims import DISH_R0, DISH_Y, HUB_WIN_A, RS02_OUT, RX, YZ
from hub_candidate_mod import clip, part_rev
from swk import *

ADOPT = os.environ.get('HUB_ADOPT') == '1'
assert LOOK or ADOPT, 'look builds only, unless HUB_ADOPT=1'
SRC = CAD / '_archive' / 'hub_revD3c7' / f"{NAMES['hub']}.SLDPRT"
DST = OUT / f"{NAMES['hub']}.SLDPRT"
K = math.tan(math.radians(50.0))
YAX, ZAX = (0, 1, 0), (0, 0, 1)
SCREWS = (-142.0, -82.0, -22.0, 38.0, 98.0, 158.0)
TW = math.radians(HUB_WIN_A)
U = np.array((math.cos(TW), 0.0, math.sin(TW)))
# Rev E2 widened P12 tunnel: 6.2 x 14.5 mm (fits PTN0.25BK power + PTN0.13BK signal braided loom, +1.7 mm clear of boss tubes)
WIN_T, WIN_W, WIN_DEG, MOUTH = 6.2, 14.5, 50.0, (26.3, 32.5)
WIN_CLIP = 17.5
KNEE_R = float(os.environ.get('KNEE_R', '2.0'))


def win_xyz(q):
    return (RX + q[0] * U[0], q[1], YZ + q[0] * U[2])


def aw(p):
    x_, z_ = p[0] - RX, p[2] - YZ
    return x_ * math.cos(TW) + z_ * math.sin(TW), -x_ * math.sin(TW) + z_ * math.cos(TW)


def main(close_sw=True):
    h = float(os.environ.get('TOP_RAISE', '3.0'))
    shutil.copy2(SRC, DST)
    e_, w_ = L(), L()
    d = app().OpenDoc6(str(DST), 1, 1, '', e_, w_)
    if d is None:
        raise SystemExit(f'open failed {e_.value}')
    v0 = vol(d)
    log('hub E2 from archived rev D3c7', bodies(d), 'top raise', h)
    ax = d.FeatureByName('YAW_AXIS')
    pwin = d.FeatureByName('P_HUB_WIN')

    # ---- 1. Fill inner pocket solid (50 deg printable underside, zero interior support)
    A = [(23.0, 302.2), (36.3, 302.2), (36.3, 313.1), (23.0, 313.1)]
    B = [(20.05, 299.2), (23.4, 299.2), (23.4, 302.2), (36.3, 302.2), (36.3, 313.1), (23.0, 313.1), (23.0, 299.2 + (23.0 - 20.05) * K)]
    part_rev(d, ax, 'POCKET_FILL_A1', A, 39.5, 101.0)
    part_rev(d, ax, 'POCKET_FILL_A2', A, 219.5, 101.0)
    part_rev(d, ax, 'POCKET_FILL_B1', B, 140.0, 80.0)
    part_rev(d, ax, 'POCKET_FILL_B2', B, -40.0, 80.0)
    v1 = vol(d)
    log(f'  pocket fill added {v1 - v0:.0f} mm3')
    pl0 = plane(d, 'Z', 6.0, 'P_Z_6')
    with Sk(d, pl0, 'NOSUP_RIB') as s_r:
        for sg in (-1, 1):
            s_r.poly([(RX + sg * 18.76, 299.8, 6.0), (RX + sg * 23.3, 299.8 + (23.3 - 18.76) * K, 6.0), (RX + sg * 23.3, 299.8, 6.0)])
    extrude(d, s_r.feat, 'NOSUP_RIB', 10.0, ZAX, mode=MID)

    # ---- 2. Fill old slot completely before reinforcing the top and tubes
    p0, p1 = np.array((31.0, DISH_Y + 2)), np.array((15.5, 298.0))
    ax_ = (p1 - p0) / np.linalg.norm(p1 - p0)
    nr_ = np.array((-ax_[1], ax_[0]))
    old = [p0 + nr_ * 4.5, p1 + nr_ * 4.5, p1 - nr_ * 4.5, p0 - nr_ * 4.5]
    for nm, keeps in (('WIN_FILL_1', (lambda q: q[0] - 23.0, lambda q: DISH_Y - q[1])),
                      ('WIN_FILL_2', (lambda q: q[0] - 18.85, lambda q: 23.05 - q[0], lambda q: q[1] - 312.8, lambda q: DISH_Y - q[1]))):
        poly = old
        for keep in keeps:
            poly = clip(poly, keep)
        with Sk(d, pwin, nm) as s:
            s.poly([win_xyz(q) for q in poly])
        extrude(d, s.feat, nm, 16.1, (0, 0, 0), mode=MID, lo=-1.0)
    v2 = vol(d)
    log(f'  old slot filled: {v2 - v1:.0f} mm3 with rib')

    # ---- 3. Reinforce top plate, boss tubes, and TUBE_FILLET BEFORE NEW_WIN (fixes F-15 0.82 mm bore intrusion!)
    yaw_rev(d, 'SLIT_FILL', [(18.8, 312.8), (19.6, 312.8), (19.6, RS02_OUT), (18.8, RS02_OUT)])
    cen = [(a_, RX + 12.0 * math.cos(math.radians(a_)), YZ + 12.0 * math.sin(math.radians(a_))) for a_ in SCREWS]
    v4 = vol(d)
    extrude(d, ysk(d, 311.9, 'PLATE_THICK', lambda s: [s.circle((RX, 311.9, YZ), 18.9), s.circle((RX, 311.9, YZ), 1.7)] + [s.circle((cx, 311.9, cz), 4.3) for _, cx, cz in cen]),
            'PLATE_THICK', 4.1, YAX)
    extrude(d, ysk(d, 298.06, 'TUBE_THICK', lambda s: [c for _, cx, cz in cen for c in (s.circle((cx, 298.06, cz), 5.4), s.circle((cx, 298.06, cz), 4.3))]),
            'TUBE_THICK', 311.95 - 298.06, YAX)
    rf = float(os.environ.get('TUBE_FILLET', '4.0'))
    if rf:
        va = vol(d)
        if rf > 1.4:
            yaw_rev(d, 'PLATE_STEP_FILL', [(18.85, 311.9), (23.05, 311.9), (23.05, 312.95), (18.85, 312.95)])
        for i_, (_, cx, cz) in enumerate(cen):
            with Sk(d, plane(d, 'Z', cz, f'P_TUBE_FILLET{i_}'), f'TUBE_FILLET{i_}') as s_t:
                sm_ = d.SketchManager
                Pt = lambda dx_, y_: s_t.p((cx + dx_, y_, cz))
                A_, B_, C_, D_, E_ = Pt(5.3, 311.95), Pt(5.4 + rf, 311.95), Pt(5.4 + rf, 311.9), Pt(5.4, 311.9 - rf), Pt(5.3, 311.9 - rf)
                M_ = Pt(5.4 + rf - rf * math.sqrt(0.5), 311.9 - rf + rf * math.sqrt(0.5))
                for u_, v_ in ((A_, B_), (B_, C_), (D_, E_), (E_, A_)):
                    sm_.CreateLine(u_[0], u_[1], 0, v_[0], v_[1], 0)
                sm_.Create3PointArc(C_[0], C_[1], 0, D_[0], D_[1], 0, M_[0], M_[1], 0)
                s_t.cline((cx, 290.0, cz), (cx, 325.0, cz))
            revolve(d, s_t.feat, f'TUBE_FILLET{i_}', lo=0.5)
        log(f'  TUBE_FILLET (before NEW_WIN): added {vol(d) - va:.0f} mm3 (R {rf})')
    seat = float(os.environ.get('SEAT_Y', '299.26'))
    if seat > 298.07:
        extrude(d, ysk(d, 297.5, 'SEAT_CUT', lambda s: [s.circle((cx, 297.5, cz), 5.6) for _, cx, cz in cen]), 'SEAT_CUT', seat - 297.5, YAX, cut=True)
    log(f'  head seats at Y {seat:.2f} (arm coords); grip to top face {RS02_OUT + h - seat:.2f}')

    # ---- 4. Cut widened 6.0 x 13.0 mm P12 dog-leg tunnel AFTER TUBE_FILLET (zero bore bulge!)
    c_, s_ = math.cos(math.radians(WIN_DEG)), math.sin(math.radians(WIN_DEG))
    y_s = 301.8
    y_l = y_s + WIN_T / c_
    k1 = (MOUTH[1], y_s + (MOUTH[1] - 23.0) / c_ * s_)
    k2 = (MOUTH[0], y_l + (MOUTH[0] - 23.0) / c_ * s_)
    e1 = (WIN_CLIP, y_s - (23.0 - WIN_CLIP) / c_ * s_)
    yb = y_l + 1.2
    b2 = (23.0 + (yb - y_l) / s_ * c_, yb)
    new = [(MOUTH[0], DISH_Y + 4.0), (MOUTH[1], DISH_Y + 4.0), k1, e1, (WIN_CLIP, yb), b2, k2]
    log('  NEW_WIN (E2 6.0x13.0) outline: ' + ' '.join('(%.2f, %.2f)' % q for q in new))
    v_pre = vol(d)
    with Sk(d, pwin, 'NEW_WIN') as s:
        s.rpoly([win_xyz(q) for q in new], [0, 0, 1.0, 0, 0, 0, KNEE_R])
    extrude(d, s.feat, 'NEW_WIN', WIN_W, (0, 0, 0), cut=True, mode=MID)
    v3 = vol(d)
    log(f'  NEW_WIN cut {v_pre - v3:.0f} mm3')
    hw = WIN_W / 2

    def mouth(p):
        a_, w__ = aw(p)
        return abs(p[1] - DISH_Y) < 0.05 and MOUTH[0] - 0.2 < a_ < MOUTH[1] + 0.2 and abs(w__) < hw + 0.2
    ed = edges_where(d, mouth)
    log(f'  slot mouth edges in dish floor: {len(ed)}')
    fillet(d, ed, [1.5, 1.0, 0.6], 'WIN_MOUTH') or fillet_each(d, ed, [1.5, 1.0, 0.6], 'WIN_MOUTH')

    # ---- 5. Raise centre +3.0 mm (8.5 mm dish height) + STEP_FILLET + translate -3.0 mm to assembly frame
    if h:
        top = RS02_OUT + h
        v5 = vol(d)
        yaw_rev(d, 'TOP_RAISE', [(1.7, RS02_OUT - 0.56), (DISH_R0 + 0.01, RS02_OUT - 0.56), (DISH_R0 + 0.01, top), (1.7, top)])
        extrude(d, ysk(d, RS02_OUT - 1.0, 'TOP_HOLES', lambda s: [s.circle((cx, RS02_OUT - 1.0, cz), 1.9 if a_ in (-142.0, 38.0) else 2.15) for a_, cx, cz in cen]),
                'TOP_HOLES', h + 1.5, YAX, cut=True)
        RF = float(os.environ.get('TOP_FILLET', '2.0'))
        pz = plane(d, 'Z', YZ, 'P_Z_YZ')
        for sense in (-1, 1):
            va = vol(d)
            with Sk(d, pz, 'STEP_FILLET') as s_f:
                sm_ = d.SketchManager
                Pt = lambda r_, y_: s_f.p((RX + r_, y_, YZ))
                A_, B_, E1, E2, C_, O_ = (Pt(DISH_R0 - 0.05, DISH_Y - 0.06), Pt(DISH_R0 + RF, DISH_Y - 0.06), Pt(DISH_R0 + RF, DISH_Y), Pt(DISH_R0, DISH_Y + RF),
                                          Pt(DISH_R0 - 0.05, DISH_Y + RF), Pt(DISH_R0 + RF, DISH_Y + RF))
                for u_, v_ in ((A_, B_), (B_, E1), (E2, C_), (C_, A_)):
                    sm_.CreateLine(u_[0], u_[1], 0, v_[0], v_[1], 0)
                sm_.CreateArc(O_[0], O_[1], 0, E1[0], E1[1], 0, E2[0], E2[1], 0, sense)
                s_f.cline((RX, 280.0, YZ), (RX, 330.0, YZ))
            try:
                revolve(d, s_f.feat, 'STEP_FILLET', lo=0.5)
            except SystemExit:
                d.EditUndo2(1)
                continue
            if vol(d) - va < 400.0:
                break
            d.EditUndo2(2)
            d.ForceRebuild3(False)
        log(f'  taller centre +{h}: top face Y {top:.2f}, added {vol(d) - v5:.0f} mm3')
    if h and os.environ.get('NO_MOVE') != '1':
        d.ForceRebuild3(False)
        export(d, STL / 'hub_armframe.stl')
        export(d, STEPD / 'hub_armframe.step', stl_fine=False)
        bd = d.GetBodies2(0, True)[0]
        d.ClearSelection2(True)
        sd_ = d.SelectionManager.CreateSelectData
        sd_.Mark = 1
        ok_ = bd.Select2(False, sd_)
        f_mv = d.FeatureManager.InsertMoveCopyBody2(0.0, -h * m, 0.0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, False, 1)
        d.ForceRebuild3(False)
        bx_ = d.GetBodies2(0, True)[0].GetBodyBox
        bx_ = bx_() if inspect.ismethod(bx_) else bx_
        log(f'  moved {-h} in Y: selected {ok_}, body Y {bx_[1] * 1e3:.2f} to {bx_[4] * 1e3:.2f}')
        if f_mv is None or abs(bx_[4] * 1e3 - RS02_OUT) > 0.01:
            raise SystemExit('move to assembly frame failed')
        f_mv.Name = 'TO_ASSEMBLY_FRAME'
    v_out = finish_part(d, 'hub', dict(Note='Hub rev E2: 6.0x13.0 mm P12 tunnel cut after TUBE_FILLET, 8.5 mm dish, M4x30+washer seats'))
    if close_sw:
        finish()
    return v_out


if __name__ == '__main__':
    main()

"""Concept A rotating lower forearm, layout A2 (chosen 2026-11-10). Arm frame, mm; forearm (yaw) axis along Y through
X 170.49, Z 5.99; angles a about it measured from +X towards +Z (a 270 is the back). The static/turning boundary sits at
Y 92.3, 8 mm above the old rim, so the bay has room for a ring of 12 N20-class gearmotors.

The RS00 stays in the static belly. Below the belly the whole lower forearm turns on two 6808-2RS back to back on a static
stub, driven by the RS00 output through the stub bore. No adhesive anywhere; everything comes apart.

  stub_ring    static. Bolted to the RS00 housing (6 x M3 on Ø50, heads in counterbores underneath) and to the belly rim
               inserts (6 x M3 on r 32.6); the Ø40 stub below it carries both inner races, clamped by the nut against its
               shoulder. Its lower end (Y 70-76) carries the M40 x 1.5 thread for the nut (modelled as Ø40; thread cut at print
               prep). A stop lug hangs under it at a 30; a slot at the back takes the ribbon up to the belly's cable channel.
  stub_nut     static. Printed M40 x 1.5 nut, clamps both inner races up against the stub shoulder.
  drive_shaft  turns. Flange on the RS00 output (6 x M3 on Ø27, fitted on the bench before the stub ring goes on), Ø21/15
               tube down the stub bore, three dogs at its foot into the drive plate. A back window lets the ribbon into its bore.
  hub          turns. Bore Ø52.1 for both outer races under a top shoulder; flange below with 6 axial inserts for the drive
               plate and 2 radial inserts for the shell halves. The stop tab on its top meets the lug at +-170 deg.
  drive_plate  turns. Closes the hub, presses a Ø52 wave washer up under the lower outer race (the preload: both outer races
               pushed up while the clamped inner races sit on the stub shoulder), and takes the shaft's dogs.
  wrist_plate  turns. The hand face: Ø66, 6 x M3 heat-set on Ø50, Ø35 pilot 2 deep, Ø3 clocking pin, Ø24 opening; 6 inserts
               on its top face for a future motor pack; 2 radial inserts for the shell halves.
  shell_lower_front / _back   turn. The cone-and-cuff skin, 2 mm, split front and back (Z 5.99), one radial screw at the hub
               and one at the wrist plate per half. Taking one half off opens the bay.

The ribbon (48 V and CAN) coils in the stub bore between the shaft (r 10.5) and the stub (r 17), Y 77-89: static end out
through the ring's back slot, turning end into the shaft through its window and down the shaft bore into the bay.

    python organic_rot.py [stub_ring stub_nut drive_shaft hub drive_plate wrist_plate shell fea_rot]
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

import organic_master as M
from organic_master import CZ, HX, x_holes, y_revolve, fine_stl, sw
from swg import *

CAD = M.CAD
DIR = M.WIP if M.ARM_WIP_TAG else (CAD / 'forearm')
EXP = (M.WIP / 'exports') if M.ARM_WIP_TAG else (CAD / 'exports' / 'forearm')
ROT_REV = os.environ.get('ARM_REV', M.ARM_REV)
Y_RING = (92.3, 98.3)
if ROT_REV == '2':
    # Rev 2 forearm yaw stack (F-22): 18 mm bearing span (2.6x wider, cuts radial moment load 61%), bolted axial retainer
    # collar (3xM2.5 into Ø2.1 pilots in 6 mm stub wall, replaces 0.2 mm printed M40 nut), 6-tooth splined drive (6 mm axial,
    # >5x area for 14 N.m RS00 stall), straight 13 mm FFC slot, 14 mm shaft ribbon window, and zero insert breakouts.
    Y_BRG = ((83.0, 90.0), (65.0, 72.0))   # upper (83..90) + 11 mm spacers (72..83) + lower (65..72): 18 mm center span
    Y_SHOULDER = 90.0
    STUB_TIP = (65.2, 73.5)                # stub ends 0.2 mm above lower inner race face (65.0) so stub_nut clamps inner race; r_in=14.0 up to Y=73.5 (1.5 mm roof over 6.8 mm M2.5x8 pilots)
    RETAINER = (61.5, 65.0)                # bolted axial retainer collar clamping inner races + inner spacer
    HUB = dict(bore=26.05, top=91.5, r_out=29.0, flange=(57.0, 64.0), r_flange=33.0, plate_r=29.9)
    WAVE = (64.2, 65.0)
    PLATE = dict(y0=51.0, y1=57.0, boss_top=64.2, r_hole=10.6)
    SHAFT = dict(r_in=7.5, r_out=10.5, top=(94.0, 97.9), foot=51.0, dogs=(51.0, 57.0))
    WRIST = dict(face=14.9, top=24.0, r=33.0, rim_in=20.0, plate_top=18.9, opening=12.0, pilot=17.5, pilot_d=2.0)
    SHELL = dict(top=91.9, cone_end=16.1, r_top=35.4, r_cone=34.6, r_cuff=33.4, t=1.6)
    RIM_R = 32.2
    DOGS = [0.0, 60.0, 120.0, 180.0, 240.0, 300.0]   # 6-tooth splined drive
    THREAD = STUB_TIP
else:
    Y_BRG = ((83.0, 90.0), (76.0, 83.0))
    Y_SHOULDER = 90.0
    THREAD = (70.0, 76.0)
    HUB = dict(bore=26.05, top=91.5, r_out=29.0, flange=(68.0, 75.0), r_flange=33.0, plate_r=29.5)
    WAVE = (75.2, 76.0)
    PLATE = dict(y0=65.0, y1=68.0, boss_top=75.2, r_hole=10.6)
    SHAFT = dict(r_in=7.5, r_out=10.5, top=(94.0, 97.9), foot=65.0, dogs=(65.0, 68.0))
    WRIST = dict(face=14.9, top=22.0, r=33.0, rim_in=21.0, plate_top=18.9, opening=12.0, pilot=17.5, pilot_d=2.0)
    SHELL = dict(top=92.0, cone_end=24.4, r_top=36.0, r_cone=34.0, r_cuff=35.2, t=1.6)
    RIM_R = 32.6
    DOGS = [90.0, 210.0, 330.0]
LUG_A, TAB_A, STOP_SPAN = 30.0, 210.0, 10.0
SLOT = (258.0, 282.0)
H_SCREWS = [0.0 + 60.0 * k for k in range(6)]
OUT_SCREWS = [30.0 + 60.0 * k for k in range(6)]
RETAINER_SCREWS = [30.0, 150.0, 270.0]


def pa(r, a):
    t = math.radians(a)
    return HX + r * math.cos(t), CZ + r * math.sin(t)


def arc_y(d, name, r0, r1, a0, a1, y0, y1, cut, n=40):
    ym = (y0 + y1) / 2
    pts = [pa(r1, a) for a in np.linspace(a0, a1, n)] + [pa(r0, a) for a in np.linspace(a1, a0, n)]
    with Sk(d, plane(d, 'Y', ym, name + '_P'), name) as s:
        s.poly([(x, ym, z) for x, z in pts])
    return feat(d, s.feat, name, abs(y1 - y0), cut, mode=MID, lo=0.01)


def holes_y(d, name, pts, rad, y0, y1, cut=True):
    ym = (y0 + y1) / 2
    with Sk(d, plane(d, 'Y', ym, name + '_P'), name) as s:
        for r, a in pts:
            x, z = pa(r, a)
            s.circle((x, ym, z), rad)
    return feat(d, s.feat, name, abs(y1 - y0), cut, mode=MID, lo=0.01)


def z_holes(d, name, pts, rad, z0, z1, cut=True):
    """Holes along Z through (X, Y) points, between Z z0 and z1."""
    zm = (z0 + z1) / 2
    with Sk(d, plane(d, 'Z', zm, name + '_P'), name) as s:
        for x, y in pts:
            s.circle((x, y, zm), rad)
    return feat(d, s.feat, name, abs(z1 - z0), cut, mode=MID, lo=0.01)


def save(d, name, exports=True):
    d.ForceRebuild3(False)
    print('  bodies', bodies(d), flush=True)
    if len(bodies(d)) != 1:
        raise SystemExit(f'{name}: expected one body')
    e, w = L(), L()
    d.Save3(1, e, w)
    if exports:
        EXP.mkdir(parents=True, exist_ok=True)
        for ext in ('.stl', '.step'):
            d.Extension.SaveAs(str(EXP / (name + ext)), 0, 1, NUL, e, w)
        fine_stl(d, M.WIP / f'{name}.stl')
    sw.CloseDoc(d.GetTitle)


def stub_ring():
    name = 'forearm_organic_stub_ring_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    _r_ring = 35.4 if ROT_REV == '2' else 36.0
    y_revolve(d, 'RING', [(20.0, Y_RING[0]), (_r_ring, Y_RING[0]), (_r_ring, Y_RING[1]), (20.0, Y_RING[1])])
    y_revolve(d, 'SHOULDER', [(17.0, Y_SHOULDER), (22.2, Y_SHOULDER), (22.2, Y_RING[0] + 0.2), (17.0, Y_RING[0] + 0.2)])
    if ROT_REV == '2':
        # Long 6808 stub (Y 64.8..90.0) for 18 mm spaced bearings; inner bore r=17 in ribbon coil bay (72..90), steps to
        # r=14.0 at lower tip (64.8..72.0) for 6.0 mm radial wall taking 3 x M2.5x10 axial retainer screws (1.70 mm wall each side).
        y_revolve(d, 'STUB', [(17.0, STUB_TIP[1] - 0.1), (20.0, STUB_TIP[1] - 0.1), (20.0, Y_SHOULDER + 0.1), (17.0, Y_SHOULDER + 0.1)])
        y_revolve(d, 'STUB_TIP', [(14.0, STUB_TIP[0]), (20.0, STUB_TIP[0]), (20.0, STUB_TIP[1]), (14.0, STUB_TIP[1])])
        holes_y(d, 'RETAINER_PILOTS', [(17.25, a) for a in RETAINER_SCREWS], 1.05, STUB_TIP[0] - 0.5, STUB_TIP[0] + 7.0)
    else:
        y_revolve(d, 'STUB', [(17.0, THREAD[1] - 0.1), (20.0, THREAD[1] - 0.1), (20.0, Y_SHOULDER + 0.1), (17.0, Y_SHOULDER + 0.1)])
        y_revolve(d, 'THREAD_END', [(15.5, THREAD[0]), (20.0, THREAD[0]), (20.0, THREAD[1]), (15.5, THREAD[1])])
        z_holes(d, 'NUT_PIN', [(HX, 73.0)], 1.3, CZ + 14.0, CZ + 21.0)
    holes_y(d, 'HOUSING_SCREWS', [(25.0, a) for a in H_SCREWS], 1.7, Y_RING[0] - 1, Y_RING[1] + 1)
    holes_y(d, 'HOUSING_CBORES', [(25.0, a) for a in H_SCREWS], 2.85, Y_RING[0] - 1, Y_RING[0] + 1.8)
    holes_y(d, 'RIM_SCREWS', [(RIM_R, a) for a in H_SCREWS], 1.7, Y_RING[0] - 1, Y_RING[1] + 1)
    if ROT_REV == '2':
        # Straight 13.0 mm wide ribbon slot (matches 11 mm 10-way FFC + belly CABLE_CHANNEL_LOW, >= 3.1 mm clear of 240/300 screws)
        ym_s = (Y_SHOULDER - 0.2 + Y_RING[1] + 1.0) / 2
        with Sk(d, plane(d, 'Y', ym_s, 'RIBBON_SLOT_P'), 'RIBBON_SLOT') as s_:
            s_.poly([(HX - 6.5, ym_s, CZ - 16.5), (HX + 6.5, ym_s, CZ - 16.5), (HX + 6.5, ym_s, CZ - 33.5), (HX - 6.5, ym_s, CZ - 33.5)])
        feat(d, s_.feat, 'RIBBON_SLOT', Y_RING[1] + 1.2 - (Y_SHOULDER - 0.2), True, mode=MID, lo=0.01)
    else:
        arc_y(d, 'RIBBON_SLOT', 16.5, 33.5, SLOT[0], SLOT[1], Y_SHOULDER - 0.2, Y_RING[1] + 1, True)
    arc_y(d, 'STOP_LUG', 30.5, 33.0, LUG_A - STOP_SPAN / 2, LUG_A + STOP_SPAN / 2, 88.5, Y_RING[0] + 0.05, False)
    for k, a in enumerate(H_SCREWS):
        arc_y(d, f'RING_POCKET{k}', 27.6, 30.0, a + 8.0, a + 52.0, Y_RING[0] - 0.5, Y_RING[0] + 3.5, True)
    save(d, name)


def stub_nut():
    """Rev 2: bolted axial retainer collar (3 x M2.5x10 into stub tip, clamps both 6808 inner races + inner spacer);
    Rev 1: printed M40 x 1.5 nut."""
    name = 'forearm_organic_stub_nut_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    if ROT_REV == '2':
        y0, y1 = RETAINER
        y_revolve(d, 'COLLAR', [(13.5, y0), (22.2, y0), (22.2, y1), (13.5, y1)])
        holes_y(d, 'RETAINER_HOLES', [(17.25, a) for a in RETAINER_SCREWS], 1.4, y0 - 0.5, y1 + 0.5)
        holes_y(d, 'RETAINER_CB', [(17.25, a) for a in RETAINER_SCREWS], 2.6, y0 - 0.5, y0 + 1.7)
    else:
        y_revolve(d, 'NUT', [(20.05, THREAD[0]), (22.0, THREAD[0]), (22.0, THREAD[1] - 0.05), (20.05, THREAD[1] - 0.05)])
        arc_y(d, 'WRENCH_SLOTS', 21.2, 22.5, 85.0, 95.0, THREAD[0] - 0.5, THREAD[0] + 1.5, True)
        arc_y(d, 'WRENCH_SLOTS2', 21.2, 22.5, 265.0, 275.0, THREAD[0] - 0.5, THREAD[0] + 1.5, True)
        z_holes(d, 'LOCK_HOLE_F', [(HX, 73.0)], 1.3, CZ + 19.0, CZ + 23.0)
        z_holes(d, 'LOCK_HOLE_B', [(HX, 73.0)], 1.3, CZ - 23.0, CZ - 19.0)
        x_holes(d, 'LOCK_HOLE_S', [(73.0, CZ)], 1.3, HX - 23.0, HX + 23.0)
    save(d, name)


def brg_spacers():
    """Rev 2: inner-race and outer-race 11.0 mm spacer sleeves (Y 72.0..83.0) between the spaced 6808 bearings."""
    if ROT_REV != '2':
        return
    DIR.mkdir(parents=True, exist_ok=True)
    y0, y1 = Y_BRG[1][1], Y_BRG[0][0]
    for nm, r0, r1 in (('forearm_organic_brg_spacer_in_left', 20.1, 22.2), ('forearm_organic_brg_spacer_out_left', 24.0, 25.95)):
        d = M.new_part(DIR / (nm + '.SLDPRT'))
        y_revolve(d, 'SPACER', [(r0, y0), (r1, y0), (r1, y1), (r0, y1)])
        save(d, nm)


def drive_shaft():
    name = 'forearm_organic_drive_shaft_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    t0, t1 = SHAFT['top']
    y_revolve(d, 'SHAFT', [(SHAFT['r_in'], SHAFT['foot']), (SHAFT['r_out'], SHAFT['foot']), (SHAFT['r_out'], t0),
                           (19.4, t0), (19.4, t1), (SHAFT['r_in'], t1)])
    dog_ro = 14.8 if ROT_REV == '2' else 12.9
    dog_ha = 11.0 if ROT_REV == '2' else 10.0
    for k, a in enumerate(DOGS):
        arc_y(d, f'DOG{k}', SHAFT['r_out'] - 0.1, dog_ro, a - dog_ha, a + dog_ha, SHAFT['dogs'][0], SHAFT['dogs'][1], False)
    holes_y(d, 'OUTPUT_SCREWS', [(13.5, a) for a in OUT_SCREWS], 1.7, t0 - 1, t1 + 1)
    # Rev 2: 14 mm tall ribbon window (Y 74..88) for 11 mm 10-way FFC
    rw_y0, rw_y1 = (74.0, 88.0) if ROT_REV == '2' else (78.0, 88.0)
    arc_y(d, 'RIBBON_WINDOW', 7.0, 11.0, 252.0 if ROT_REV == '2' else 255.0, 288.0 if ROT_REV == '2' else 285.0, rw_y0, rw_y1, True)
    save(d, name)


def hub():
    name = 'forearm_organic_hub_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    f0, f1 = HUB['flange']
    y_revolve(d, 'HUB', [(HUB['bore'], f0), (HUB['r_flange'], f0), (HUB['r_flange'], f1), (HUB['r_out'], f1), (HUB['r_out'], HUB['top']),
                         (23.5, HUB['top']), (23.5, Y_BRG[0][1]), (HUB['bore'], Y_BRG[0][1])])
    arc_y(d, 'STOP_TAB', HUB['r_out'] - 0.1, 33.0, TAB_A - STOP_SPAN / 2, TAB_A + STOP_SPAN / 2, 88.5, HUB['top'], False)
    holes_y(d, 'PLATE_INSERTS', [(HUB['plate_r'], a) for a in H_SCREWS], 2.0, f0 - 0.01, f0 + 6.0)
    sh_d = 5.0 if ROT_REV == '2' else 6.0
    z_holes(d, 'SHELL_INSERTS', [(HX, (f0 + f1) / 2)], 2.0, CZ - HUB['r_flange'] - 0.5, CZ - HUB['r_flange'] + sh_d)
    z_holes(d, 'SHELL_INSERTS2', [(HX, (f0 + f1) / 2)], 2.0, CZ + HUB['r_flange'] - sh_d, CZ + HUB['r_flange'] + 0.5)
    save(d, name)


def drive_plate():
    name = 'forearm_organic_drive_plate_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    y_revolve(d, 'PLATE', [(PLATE['r_hole'], PLATE['y0']), (HUB['r_flange'], PLATE['y0']), (HUB['r_flange'], PLATE['y1']),
                           (HUB['bore'] - 0.1, PLATE['y1']), (HUB['bore'] - 0.1, PLATE['boss_top']), (23.5, PLATE['boss_top']),
                           (23.5, PLATE['y1']), (PLATE['r_hole'], PLATE['y1'])])
    slot_ro = 15.0 if ROT_REV == '2' else 13.2
    slot_ha = 12.2 if ROT_REV == '2' else 11.5
    for k, a in enumerate(DOGS):
        arc_y(d, f'DOG_SLOT{k}', PLATE['r_hole'] - 0.5, slot_ro, a - slot_ha, a + slot_ha, PLATE['y0'] - 0.5, PLATE['y1'] + 0.5, True)
    holes_y(d, 'HUB_SCREWS', [(HUB['plate_r'], a) for a in H_SCREWS], 1.7, PLATE['y0'] - 1, PLATE['y1'] + 1)
    win_r0 = 17.5 if ROT_REV == '2' else 14.0
    for k, a in enumerate(OUT_SCREWS):
        arc_y(d, f'WINDOW{k}', win_r0, 22.5, a - 18.0 if ROT_REV == '2' else a - 22.0, a + 18.0 if ROT_REV == '2' else a + 22.0, PLATE['y0'] - 0.5, PLATE['y1'] + 0.5, True)
    save(d, name)


def wrist_plate():
    name = 'forearm_organic_wrist_plate_left'
    DIR.mkdir(parents=True, exist_ok=True)
    d = M.new_part(DIR / (name + '.SLDPRT'))
    w = WRIST
    y_revolve(d, 'PLATE', [(w['opening'], w['face']), (w['r'], w['face']), (w['r'], w['top']), (w['rim_in'], w['top']),
                           (w['rim_in'], w['plate_top']), (w['opening'], w['plate_top'])])
    y_revolve(d, 'PILOT', [(w['opening'] - 0.1, w['face'] - 1), (w['pilot'], w['face'] - 1), (w['pilot'], w['face'] + w['pilot_d']),
                           (w['opening'] - 0.1, w['face'] + w['pilot_d'])], cut=True)
    holes_y(d, 'HAND_INSERTS', [(25.0, a) for a in H_SCREWS], 2.0, w['face'] - 0.01, w['face'] + 6.0)
    holes_y(d, 'CLOCK_PIN', [(25.0, 30.0)], 1.55, w['face'] - 0.01, w['face'] + 4.0)
    if ROT_REV == '2':
        # Staggered 30 deg from HAND_INSERTS (8.6 mm solid wall), r=23.5 (1.5 mm to rim_in=20.0, 2.5 mm to 5 mm SHELL_INSERTS),
        # depth 4.8 mm (Y 19.2..24.0) clear of CLOCK_PIN (Y 14.9..18.9).
        holes_y(d, 'PACK_INSERTS', [(23.5, a + 30.0) for a in H_SCREWS], 2.0, w['top'] - 4.8, w['top'] + 0.01)
        yr, sh_d = 19.4, 5.0
    else:
        holes_y(d, 'PACK_INSERTS', [(24.0, a + 15.0) for a in H_SCREWS], 2.0, w['top'] - 6.0, w['top'] + 0.01)
        yr, sh_d = 18.4, 6.0
    z_holes(d, 'SHELL_INSERTS', [(HX, yr)], 2.0, CZ - w['r'] - 0.5, CZ - w['r'] + sh_d)
    z_holes(d, 'SHELL_INSERTS2', [(HX, yr)], 2.0, CZ + w['r'] - sh_d, CZ + w['r'] + 0.5)
    if ROT_REV != '2':
        for k, a in enumerate(H_SCREWS):
            if not (a + 20.0 < 90.0 < a + 40.0 or a + 20.0 < 270.0 < a + 40.0):
                arc_y(d, f'RIM_POCKET{k}', 27.0, 31.5, a + 20.0, a + 40.0, w['top'] - 4.0, w['top'] + 0.5, True)
    save(d, name)


def shell_prof(close=False):
    s, t = SHELL, SHELL['t']
    g = 0.0 if close else 0.2
    if ROT_REV == '2':
        # Seamless anatomical taper (r 35.4 -> 34.6) with crisp 1.2x45 deg wrist chamfer to r=33.4 (zero soup-can cuff step)
        return [(s['r_top'], s['top']), (s['r_cone'], s['cone_end']), (s['r_cuff'], WRIST['face']),
                (WRIST['r'] + g, WRIST['face']), (WRIST['r'] + g, WRIST['top']), (s['r_cone'] - t, WRIST['top'] + 1.2),
                (HUB['r_flange'] + g, HUB['flange'][0]), (HUB['r_flange'] + g, HUB['flange'][1]),
                (s['r_top'] - t, s['top'])]
    return [(s['r_top'], s['top']), (s['r_cone'], s['cone_end']), (s['r_cuff'], s['cone_end']), (s['r_cuff'], WRIST['face']),
            (WRIST['r'] + g, WRIST['face']), (WRIST['r'] + g, WRIST['top']), (s['r_cone'] - t, WRIST['top'] + 1.0),
            (s['r_cone'] - t, s['cone_end'] + 2.0), (HUB['r_flange'] + g, HUB['flange'][0]), (HUB['r_flange'] + g, HUB['flange'][1]),
            (s['r_top'] - t, s['top'])]


def shell():
    """Both halves from one revolved skin, cut on Z 5.99."""
    DIR.mkdir(parents=True, exist_ok=True)
    yh = sum(HUB['flange']) / 2
    yw = 19.4 if ROT_REV == '2' else 18.4
    for side, keep in (('back', -1), ('front', 1)):
        name = f'forearm_organic_shell_lower_{side}_left'
        d = M.new_part(DIR / (name + '.SLDPRT'))
        y_revolve(d, 'SKIN', shell_prof())
        c = CZ - keep * 75.0
        with Sk(d, plane(d, 'Z', c, 'OTHER_P'), 'OTHER') as sk:
            sk.poly([(HX - 200.0, 0.0, c), (HX + 200.0, 0.0, c), (HX + 200.0, 120.0, c), (HX - 200.0, 120.0, c)])
        feat(d, sk.feat, 'OTHER', 150.0, True, mode=MID)
        for nm, yy, r_in in (('TOP', yh, HUB['r_flange'] + 0.2), ('BOT', yw, WRIST['r'] + 0.2)):
            z_in, z_out = CZ + keep * (r_in - 0.5), CZ + keep * (r_in + 4.0)
            z_holes(d, f'{nm}_HOLE', [(HX, yy)], 1.7, min(z_in, z_out), max(z_in, z_out))
        save(d, name)


def fea_rot():
    """FEA model of the turning section as one body: hub, drive plate, shell (gaps closed) and wrist plate."""
    sim = CAD / '_sim' / 'forearm'
    sim.mkdir(parents=True, exist_ok=True)
    d = M.new_part(sim / 'ROT_A2_v2.SLDPRT')
    f0, f1 = HUB['flange']
    y_revolve(d, 'SKIN', shell_prof(close=True))
    y_revolve(d, 'HUB', [(HUB['bore'], f0), (HUB['r_flange'], f0), (HUB['r_flange'], f1), (HUB['r_out'], f1), (HUB['r_out'], HUB['top']),
                         (23.5, HUB['top']), (23.5, Y_BRG[0][1]), (HUB['bore'], Y_BRG[0][1])])
    y_revolve(d, 'PLATE', [(PLATE['r_hole'], PLATE['y0']), (HUB['r_flange'], PLATE['y0']), (HUB['r_flange'], PLATE['y1']),
                           (HUB['bore'] - 0.1, PLATE['y1']), (HUB['bore'] - 0.1, PLATE['boss_top']), (23.5, PLATE['boss_top']),
                           (23.5, PLATE['y1']), (PLATE['r_hole'], PLATE['y1'])])
    w = WRIST
    y_revolve(d, 'WRIST', [(w['opening'], w['face']), (w['r'], w['face']), (w['r'], w['top']), (w['rim_in'], w['top']),
                           (w['rim_in'], w['plate_top']), (w['opening'], w['plate_top'])])
    save(d, 'ROT_A2_v2', exports=False)


def fea_stub():
    """FEA model of the stub ring with its retainer collar merged (bonded here)."""
    sim = CAD / '_sim' / 'forearm'
    sim.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copy(DIR / 'forearm_organic_stub_ring_left.SLDPRT', sim / 'STUB_A2_v2.SLDPRT')


if __name__ == '__main__':
    for k in sys.argv[1:] or ('stub_ring', 'stub_nut', 'brg_spacers', 'drive_shaft', 'hub', 'drive_plate', 'wrist_plate', 'shell', 'fea_rot', 'fea_stub'):
        print('==', k, flush=True)
        globals()[k]()

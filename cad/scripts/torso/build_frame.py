"""Phase 1A (Rev 2): Ground-up native SolidWorks build, export, 8-view sheets, and converged FEA
for the 100% Print-First, Zero-Cutting Stage 1 Open-Truss PETG-CF Inner Torso Frame.

Every structural part prints single-piece on a Bambu P2S (256 x 256 x 256 mm) with ZERO metal cutting:
  - torso_upper_core.SLDPRT      (216 x 166 x 151.4 mm, 1-piece PETG-CF; 16 mm side walls + Ø140 shear pockets)
  - torso_lower_truss.SLDPRT     (150 x 160 x 242.6 mm, 1-piece PETG-CF open X-truss + 4 mm interlocking top spigot)
  - torso_pitch_cup_left/right   (Ø140 x 31.5 mm, 1-piece PETG-CF scalloped 7-rib barrel + front RS03 flange;
                                  clears RS03 90-deg housing boss & all 8 cast lugs, 2.0 mm clear of roll drum)
  - torso_hs50_plate.SLDPRT      (96 x 80 x 4 mm flat Al thermal plate for 2x upright HS50 brake resistors)
  - torso_bench_pedestal.SLDPRT  (190 x 190 x 180 mm, 1-piece PETG-CF Stage 1 bench stand, vented center bore)

All coordinates are in the locked global torso frame (mm, +X left, +Y up, +Z forward)
imported directly from cad/scripts/torso/dims.py (single source of truth).

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/torso/build_frame.py -- --mode all
"""
import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks')))

import dims as D

OUT_DIR = REPO / 'cad' / '_wip' / 'torso_frame'

# 7 clear valleys around RS03 (omitting 90 deg where RS03 housing boss reaches r=51.0 mm)
VALLEY_ANGLES_7 = [0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0]


def _pts_circle(cx, cy, r, n=8, deg0=0.0):
    return [(cx + r * math.cos(math.radians(deg0 + 360.0 * k / n)),
             cy + r * math.sin(math.radians(deg0 + 360.0 * k / n))) for k in range(n)]


def _pts_angles(cx, cy, r, angles_deg):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in angles_deg]


def build_upper_core(sw, out_dir, fea_clean=False):
    """Build 1-piece PETG-CF open upper core (Rev 4: X=+-108, Y=353.6..541, Z=+-80; 216 x 160 x 187.4 mm).

    16 mm side load walls with Ø140.5 x 8 mm circular shear pockets (+0.25 mm radial fit) and roof/step-clear
    8x M5 pitch-cup bolts, interlocking 4.5 mm deep bottom shear recess (+0.30 mm radial, +0.50 mm vertical)
    + 8x M5 + 4x Ø5 dowel pins mating printed torso_lower_truss, solid Ø82 neck boss w/ cable tie-downs,
    raised 5 mm rear E-stop (HB2-BS545 / B08ZKDLK9L) + 16 mm Reset console above ROOF_DECK, 2x 40 mm roof
    exhaust fan mounts, BNO085 IMU pad, L/R under-step + rear STEP_DECK wiring slots, Pi 5 NVMe standoffs,
    and outboard-post Jetson Orin Nano mid-shelf (front +Z I/O).
    When fea_clean=True, omits non-structural electronics/shell screw holes for fast FEA meshing.
    """
    import swkit as K
    stem = 'torso_upper_core_fea' if fea_clean else 'torso_upper_core'
    path = out_dir / f'{stem}.SLDPRT'
    d = K.new_part(sw, path)
    x_out = D.X_SIDE          # 108.0 mm
    z_max = D.Z_CORE_HALF     # 80.0 mm
    side_t = 16.0             # 16 mm side walls (X = +-92..+-108; outer 8 mm recessed for Ø140 pitch cup flange)
    x_in = x_out - side_t     # 92.0 mm

    # 1. Left & right 16 mm side load walls
    for sx, tag in ((+1, 'SIDE_L'), (-1, 'SIDE_R')):
        xm = sx * (x_in + side_t / 2.0)
        pl = K.plane(d, 'X', xm, f'PL_{tag}')
        with K.Sk(d, pl, f'{tag}_SK') as s:
            s.rect((xm, D.Y_STEP, -z_max), (xm, D.Y_TOP, z_max))
        K.extrude(d, s.feat, tag, side_t, mode=K.MID)

    # 2. Roof cross-beam deck (Y = 483..495, 12 mm thick, X = +-108, Z = +-80)
    pl_roof = K.plane(d, 'Y', 489.0, 'PL_ROOF')
    with K.Sk(d, pl_roof, 'ROOF_SK') as s:
        s.rect((-x_out, 489.0, -z_max), (x_out, 489.0, z_max))
    K.extrude(d, s.feat, 'ROOF_DECK', 12.0, mode=K.MID)

    # 2b. Roof exhaust openings: 2x Ø38 mm bores for 40 mm fans at (+-66.5, +20) + 2x rear vent windows
    with K.Sk(d, pl_roof, 'ROOF_WIN') as s:
        for (fx, fz) in D.ROOF_FAN_CENTERS_XZ:
            s.circle((fx, 489.0, fz), 19.0)
        s.rect((-83.0, 489.0, -50.0), (-50.0, 489.0, -8.0))
        s.rect((50.0, 489.0, -50.0), (83.0, 489.0, -8.0))
    K.extrude(d, s.feat, 'CUT_ROOF_WIN', 24.0, cut=True, mode=K.MID)

    # 3. Step floor & cross-beam deck (Y = 353.6..367.6, 14 mm thick -> 9.5 mm solid above 4.5 mm shear spigot recess)
    pl_step = K.plane(d, 'Y', 360.6, 'PL_STEP')
    with K.Sk(d, pl_step, 'STEP_SK') as s:
        s.rect((-x_out, 360.6, -z_max), (x_out, 360.6, z_max))
    K.extrude(d, s.feat, 'STEP_DECK', 14.0, mode=K.MID)

    # Open B5 vertical heatsink exhaust chimney (X = +-38, Z = +16..+52) +
    # Rear lower-to-upper wiring pass-through slot (X = +-46, Z = -55..-41) +
    # L/R under-step harness drop slots (X = +-78..+-89, Z = -24..+24) for pitch RS03 drops & arm CAN W22/W23
    with K.Sk(d, pl_step, 'STEP_PASSAGES') as s:
        s.rect((-38.0, 360.6, 16.0), (38.0, 360.6, 52.0))
        s.rect((-46.0, 360.6, -55.0), (46.0, 360.6, -41.0))
        s.rect((-89.0, 360.6, -24.0), (-78.0, 360.6, 24.0))
        s.rect((78.0, 360.6, -24.0), (89.0, 360.6, 24.0))
    K.extrude(d, s.feat, 'CUT_STEP_PASSAGES', 32.0, cut=True, mode=K.MID)

    # Thin center Pi 5 floor pocket (leaves 6.0 mm solid shelf at Y = 353.6..359.6, full 14 mm around bolt/spigot perimeter)
    pl_sthin = K.plane(d, 'Y', 363.6, 'PL_STHIN')
    with K.Sk(d, pl_sthin, 'STHIN_SK') as s:
        s.rect((-54.0, 363.6, -54.0), (54.0, 363.6, 54.0))
    K.extrude(d, s.feat, 'CUT_PI_SHELF_POCKET', 8.0, cut=True, mode=K.MID)

    # Pi 5 3.0 mm raised mounting bosses (Y = 359.6..362.6, 58 x 49 mm M2.5 pattern at X=-49/+9, Z=-37/+12)
    if not fea_clean:
        pl_pib = K.plane(d, 'Y', 361.1, 'PL_PI_BOSS')
        with K.Sk(d, pl_pib, 'PI_BOSS_SK') as s:
            for px in (-49.0, +9.0):
                for pz in (-37.0, +12.0):
                    s.circle((px, 361.1, pz), 3.2)
        K.extrude(d, s.feat, 'PI5_BOSSES', 3.0, mode=K.MID)

    # Interlocking 4.5 mm shear spigot recess on underside of step deck (Y = 353.6..358.1, mates printed torso_lower_truss)
    # +0.30 mm radial clearance (72.1/55.9, 77.1/60.9 vs 71.8/56.2, 76.8/61.2) + 0.50 mm vertical clearance so Y=353.6 seats flush!
    pl_spig = K.plane(d, 'Y', 355.85, 'PL_SPIGOT')
    with K.Sk(d, pl_spig, 'SPIGOT_RECESS_SK') as s:
        s.rect((-72.1, 355.85, -77.1), (72.1, 355.85, 77.1))
        s.rect((-55.9, 355.85, -60.9), (55.9, 355.85, 60.9))
    K.extrude(d, s.feat, 'CUT_SPIGOT_RECESS', 4.5, cut=True, mode=K.MID)

    # 4. Four corner vertical gusset columns (X = +-73..+-96, Z = +-64..+-80, Y = 353.6..495.0)
    #    Inner edge at X=+-73 overlaps lower truss columns (X=+-59..+-75) directly -> eliminates cantilevered step bending!
    pl_my = K.plane(d, 'Y', 424.3, 'PL_MIDY')
    with K.Sk(d, pl_my, 'TOWERS_SK') as s:
        for sx in (-1, +1):
            for sz in (-1, +1):
                x0, x1 = sorted((sx * 73.0, sx * 96.0))
                z0, z1 = sorted((sz * 64.0, sz * z_max))
                s.rect((x0, 424.3, z0), (x1, 424.3, z1))
    K.extrude(d, s.feat, 'CORNER_GUSSETS', 141.4, mode=K.MID)

    # 4b. R3.0 fillet at the 4 re-entrant step-deck / corner-gusset root lines (Y=367.6, X=+-73) ->
    #     relieves local stress riser while stopping at X=+-70 so M5 washers at X=+-64 seat 100% flat!
    e_step_root = K.edges_where(d, lambda p: abs(p[1] - 367.6) < 0.3 and abs(abs(p[0]) - 73.0) < 0.3 and abs(p[2]) > 63.0)
    if e_step_root:
        K.fillet(d, e_step_root, [3.0], 'FIL_STEP_GUSSETS')

    # 5. Cut circular Ø140.5 x 8 mm shear pockets on outboard faces (X = +-100..+-108; +0.25 mm radial fit for Ø140 cup flange)
    for sx, tag in ((+1, 'POCKET_L'), (-1, 'POCKET_R')):
        xm = sx * 104.0
        pl = K.plane(d, 'X', xm, f'PL_{tag}')
        with K.Sk(d, pl, f'{tag}_SK') as s:
            s.circle((xm, D.PITCH_Y, D.PITCH_Z), 70.25)  # Ø140.5 mm circular shear register
        K.extrude(d, s.feat, f'CUT_{tag}', 8.0, cut=True, mode=K.MID)

    # 6. Cut full RS03 lug-cleared bore (r = 55.5 mm, Ø111 mm) through remaining X = +-76..+-100 side walls
    #    Clears ALL 8 cast lugs (r=53.0) AND the 90-deg RS03 housing boss (r=51.0) with >= 2.5 mm radial clearance!
    pl_x0 = K.plane(d, 'X', 0.0, 'PL_X0')
    with K.Sk(d, pl_x0, 'RS03_BORE_SK') as s:
        s.circle((0.0, D.PITCH_Y, D.PITCH_Z), 55.5)
    K.extrude(d, s.feat, 'CUT_RS03_BORE', 230.0, cut=True, mode=K.MID)

    # 7. Solid circular neck mounting boss (Y = 490..505, OD Ø82, Ø26 center harness pass-through, 4x M4 PCD 64)
    pl_neck = K.plane(d, 'Y', 497.5, 'PL_NECK')
    with K.Sk(d, pl_neck, 'NECK_SK') as s:
        s.circle((0.0, 497.5, 0.0), 41.0)
    K.extrude(d, s.feat, 'NECK_BOSS', 15.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_neck, 'NECK_HOLES') as s:
            s.circle((0.0, 497.5, 0.0), 13.0)
            for (nx, nz) in _pts_circle(0.0, 0.0, 32.0, n=4, deg0=45.0):
                s.circle((nx, 497.5, nz), 2.15)
            # 4x neck cable tie-down holes around NECK_BOSS to deflect head cables away from Jetson fan
            for (tx, tz) in _pts_circle(0.0, 0.0, 22.0, n=4, deg0=0.0):
                s.circle((tx, 497.5, tz), 2.0)
        K.extrude(d, s.feat, 'CUT_NECK_HOLES', 40.0, cut=True, mode=K.MID)

        # 7b. Roof electronics holes: 2x 40 mm fan M3 patterns (32x32), BNO085 IMU M2.5 pad (20.32x15.24),
        #     and 2x Ø10 wire drop holes behind the raised E-stop/Reset console
        with K.Sk(d, pl_roof, 'ROOF_ELEC_HOLES') as s:
            for (fx, fz) in D.ROOF_FAN_CENTERS_XZ:
                for dx in (-16.0, +16.0):
                    for dz in (-16.0, +16.0):
                        s.circle((fx + dx, 489.0, fz + dz), 1.65)
            ix, iz = D.BNO085_CENTER_XZ
            for dx in (-10.16, +10.16):
                for dz in (-7.62, +7.62):
                    s.circle((ix + dx, 489.0, iz + dz), 1.35)
            s.circle((D.ESTOP_CENTER_XY[0], 489.0, -52.0), 5.0)
            s.circle((D.RESET_CENTER_XY[0], 489.0, -58.0), 5.0)
        K.extrude(d, s.feat, 'CUT_ROOF_ELEC_HOLES', 24.0, cut=True, mode=K.MID)

    # 8. Open-frame Jetson Orin Nano mid-shelf (Y = 412..417, 5 mm thick, 68x52 mm airflow cutout, front +Z I/O) +
    #    4 outboard support posts at X=+-55..+-60, Z=-44..-36 & +28..+38 -> leaves Pi 5 USB-A/Ethernet (Z=-32..+8) 100% clear!
    pl_jet = K.plane(d, 'Y', 414.5, 'PL_JET')
    with K.Sk(d, pl_jet, 'JET_SHELF_SK') as s:
        s.rect((-60.0, 414.5, -44.0), (60.0, 414.5, 44.0))
        s.rect((-34.0, 414.5, -26.0), (34.0, 414.5, 26.0))
    K.extrude(d, s.feat, 'JETSON_SHELF', 5.0, mode=K.MID)
    pl_jrib = K.plane(d, 'Y', 387.5, 'PL_JRIB')
    with K.Sk(d, pl_jrib, 'JET_RIBS_SK') as s:
        for sx in (-1, +1):
            x0, x1 = sorted((sx * 55.0, sx * 60.0))
            s.rect((x0, 387.5, -44.0), (x1, 387.5, -36.0))
            s.rect((x0, 387.5, +28.0), (x1, 387.5, +38.0))
    K.extrude(d, s.feat, 'JETSON_RIBS', 57.0, mode=K.MID)
    if not fea_clean:
        # Official NVIDIA P3768 Jetson Orin Nano Dev Kit carrier hole pattern: 92 x 58 mm (X=+-46.0, Z=-35.5 / +22.5, I/O +Z)
        with K.Sk(d, pl_jet, 'JET_HOLES_SK') as s:
            for jx in (-46.0, +46.0):
                for jz in (-35.5, +22.5):
                    s.circle((jx, 414.5, jz), 1.65)
        K.extrude(d, s.feat, 'CUT_JET_HOLES', 16.0, cut=True, mode=K.MID)

    # 9. Raised 5.0 mm rear upper E-stop (HB2-BS545 / B08ZKDLK9L) + 16 mm Reset console (Y = 493..545, Z = -80..-75)
    #    5.0 mm panel fits HB2-BS545 6 mm max clamp, sits completely above ROOF_DECK & 4.5 mm above NECK_BOSS (Y=505)
    #    with zero HS50 thermal clash, and prints upright with zero supports!
    pl_es = K.plane(d, 'Z', -77.5, 'PL_ESTOP')
    with K.Sk(d, pl_es, 'ESTOP_BRKT_SK') as s:
        s.rect((-46.0, 493.0, -77.5), (46.0, 545.0, -77.5))
    K.extrude(d, s.feat, 'ESTOP_CONSOLE', 5.0, mode=K.MID)
    # Pair of 5 mm triangular side gussets bracing console into ROOF_DECK
    for sx, gtag in ((-1, 'ES_GUS_R'), (+1, 'ES_GUS_L')):
        gx = sx * 43.5
        pl_g = K.plane(d, 'X', gx, f'PL_{gtag}')
        with K.Sk(d, pl_g, f'{gtag}_SK') as s:
            s.poly([(gx, 493.0, -76.0), (gx, 539.0, -76.0), (gx, 493.0, -56.0)], closed=True)
        K.extrude(d, s.feat, gtag, 5.0, mode=K.MID)
    with K.Sk(d, pl_es, 'ESTOP_HOLES_SK') as s:
        s.circle((D.ESTOP_CENTER_XY[0], D.ESTOP_CENTER_XY[1], -77.5), 11.25)  # Ø22.5 HB2-BS545 (B08ZKDLK9L)
        s.circle((D.RESET_CENTER_XY[0], D.RESET_CENTER_XY[1], -77.5), 8.15)   # Ø16.3 16 mm momentary Reset
    K.extrude(d, s.feat, 'CUT_ESTOP_HOLES', 20.0, cut=True, mode=K.MID)

    # 9b. Four rear HS50 thermal-plate mounting tabs (Z = -68..-60 -> 2 mm thermal standoff gap to Al plate at Z=-74..-70)
    pl_hs = K.plane(d, 'Z', -64.0, 'PL_HS50_TABS')
    with K.Sk(d, pl_hs, 'HS50_TABS_SK') as s:
        for sx in (-41.0, +41.0):
            s.rect((sx - 7.0, 458.0, -64.0), (sx + 7.0, 490.0, -64.0))
            s.rect((sx - 7.0, 358.0, -64.0), (sx + 7.0, 406.0, -64.0))
    K.extrude(d, s.feat, 'HS50_TABS', 8.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_hs, 'HS50_TAB_HOLES') as s:
            for sx in (-41.0, +41.0):
                for sy in (399.0, 465.0):
                    s.circle((sx, sy, -64.0), 2.15)
        K.extrude(d, s.feat, 'CUT_HS50_TAB_HOLES', 24.0, cut=True, mode=K.MID)

        # 9c. Outer R01-D chest shell mounting insert pockets (14 mm blind on front Z=+66..+80 & rear Z=-80..-66;
        #     X=+-86, Y=374/489 -> zero intersection with roof fan M3 bores at X=+-79 or lower M6 tie-rods at Y=364!)
        for sz, stag in ((+1, 'FRONT'), (-1, 'REAR')):
            zm = sz * 73.0
            pl_sh = K.plane(d, 'Z', zm, f'PL_SH_{stag}')
            with K.Sk(d, pl_sh, f'SHELL_MOUNTS_{stag}_SK') as s:
                for sx in (-86.0, +86.0):
                    for sy in (374.0, 489.0):
                        s.circle((sx, sy, zm), 2.15)
            K.extrude(d, s.feat, f'CUT_SHELL_MOUNTS_{stag}', 14.0, cut=True, mode=K.MID)

        # 10. Side wall mounting holes:
        #     - 8x M5 pitch-cup flange bolts on PCD 126 at D.PITCH_CUP_BOLT_ANGLES (>=5.65 mm clear of roof/step/gussets!)
        #     - 4x optional M6 L-R tie-rod channels at CTUBE_YZ
        with K.Sk(d, pl_x0, 'SIDE_MOUNT_HOLES') as s:
            for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
                s.circle((0.0, py, pz), 2.65)
            for (cy, cz) in D.CTUBE_YZ:
                s.circle((0.0, cy, cz), 3.2)
        K.extrude(d, s.feat, 'CUT_SIDE_HOLES', 230.0, cut=True, mode=K.MID)

        # 11. Step mating pattern: 8x M5 bolts + 4x Ø5.0 stainless dowel pin holes matching printed torso_lower_truss +
        #     4x M2.5 Pi 5 through-holes + 4x zip-tie slots on +X floor for USB-CAN adapters & 12->5 V Pi buck
        with K.Sk(d, pl_step, 'STEP_BOLTS_SK') as s:
            for (bx, bz) in ((-64, -69), (+64, -69), (-64, +69), (+64, +69), (-64, 0), (+64, 0), (0, -69), (0, +69)):
                s.circle((float(bx), 360.6, float(bz)), 2.65)
            for (dx, dz) in ((-64, -34), (+64, -34), (-64, +34), (+64, +34)):
                s.circle((float(dx), 360.6, float(dz)), 2.55)
            for px in (-49.0, +9.0):
                for pz in (-37.0, +12.0):
                    s.circle((px, 360.6, pz), 1.35)
            for tz in (-30.0, -14.0, +2.0):
                s.rect((41.0, 360.6, tz - 1.5), (49.0, 360.6, tz + 1.5))
        K.extrude(d, s.feat, 'CUT_STEP_BOLTS', 32.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    if not fea_clean:
        K.export(sw, d, out_dir / 'torso_upper_core.STEP')
        K.export(sw, d, out_dir / 'torso_upper_core.STL')
    info = dict(part=stem, volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.25e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_lower_truss(sw, out_dir, fea_clean=False):
    """Build 1-piece PETG-CF open X-truss lower spine (X=+-75, Y=115..357.6, Z=+-80; 150 x 160 x 242.6 mm).

    4 integral 16x16 corner columns, integral left/right crossing X-truss braces, 4 mm interlocking
    top shear spigot + 8x M5 + 4x Ø5 dowel holes, shifted B5 front standoff rails (Z=+49..+55 -> zero
    B5 PCB clash and +6.5 mm clear of heatsink), clash-free buck12 carrier, skeleton XT90S bracket.
    """
    import swkit as K
    stem = 'torso_lower_truss_fea' if fea_clean else 'torso_lower_truss'
    path = out_dir / f'{stem}.SLDPRT'
    d = K.new_part(sw, path)
    xl, zh = D.X_LOWER, D.Z_CORE_HALF  # 75.0, 80.0

    # 1. Flat 10 mm base flange (Y = 115..125)
    pl_b = K.plane(d, 'Y', 120.0, 'PL_BASE')
    with K.Sk(d, pl_b, 'BASE_SK') as s:
        s.rect((-xl, 120.0, -zh), (xl, 120.0, zh))
    K.extrude(d, s.feat, 'BASE_FLANGE', 10.0, mode=K.MID)

    # 2. Open top mating flange (Y = 343.6..353.6, 10 mm thick, center window X=+-52, Z=-55..+50 open for heatsink chimney
    #    while solidly merging B5_RAILS at Z=49..55 and BUCK12_RAILS at Z=-59.5..-54.5!)
    pl_t = K.plane(d, 'Y', 348.6, 'PL_TOP')
    with K.Sk(d, pl_t, 'TOP_SK') as s:
        s.rect((-xl, 348.6, -zh), (xl, 348.6, zh))
        s.rect((-52.0, 348.6, -55.0), (52.0, 348.6, 50.0))
    K.extrude(d, s.feat, 'TOP_FLANGE', 10.0, mode=K.MID)

    # Interlocking 4 mm top shear spigot lip (Y = 351.6..357.6, 2 mm overlap into top flange -> mates upper core recess!)
    pl_sp = K.plane(d, 'Y', 354.6, 'PL_TOP_SPIGOT')
    with K.Sk(d, pl_sp, 'SPIGOT_LIP_SK') as s:
        s.rect((-71.8, 354.6, -76.8), (71.8, 354.6, 76.8))
        s.rect((-56.2, 354.6, -61.2), (56.2, 354.6, 61.2))
    K.extrude(d, s.feat, 'TOP_SHEAR_SPIGOT', 6.0, mode=K.MID)

    # 3. Four slimmed integral 16 x 16 mm corner vertical columns (X = +-59..+-75, Z = +-64..+-80, Y = 115..353.6)
    pl_m = K.plane(d, 'Y', (D.Y_BASE + D.Y_STEP) / 2.0, 'PL_MID')
    with K.Sk(d, pl_m, 'COLS_SK') as s:
        for sx in (-1, +1):
            for sz in (-1, +1):
                x0, x1 = sorted((sx * 59.0, sx * xl))
                z0, z1 = sorted((sz * 64.0, sz * zh))
                s.rect((x0, 234.3, z0), (x1, 234.3, z1))
    K.extrude(d, s.feat, 'CORNER_COLUMNS', D.Y_STEP - D.Y_BASE, mode=K.MID)

    # 4. Integral left & right side X-truss diagonal braces (X = +-62..+-72, 10 mm thick x 12 mm wide)
    for sx, tag in ((+1, 'XTRUSS_L'), (-1, 'XTRUSS_R')):
        xm = sx * 67.0
        pl_s = K.plane(d, 'X', xm, f'PL_{tag}')
        hw = 6.0
        for sgn, btag in ((+1, 'A'), (-1, 'B')):
            y0, z0 = 123.0, sgn * 68.0
            y1, z1 = 345.0, -sgn * 68.0
            dy, dz = y1 - y0, z1 - z0
            L = math.hypot(dy, dz)
            ny, nz = -dz / L, dy / L
            pts = [
                (xm, y0 + ny * hw, z0 + nz * hw),
                (xm, y1 + ny * hw, z1 + nz * hw),
                (xm, y1 - ny * hw, z1 - nz * hw),
                (xm, y0 - ny * hw, z0 - nz * hw),
            ]
            with K.Sk(d, pl_s, f'{tag}_{btag}_SK') as s:
                s.poly(pts, closed=True)
            K.extrude(d, s.feat, f'{tag}_{btag}', 10.0, mode=K.MID)

    # 5. Lower open B5 tie-bar across front & rear (Y = 170..178; front bar Z = 45.5..51.5 flush with B5 rails -> zero H1/H4 standoff clash!)
    pl_tie = K.plane(d, 'Y', 174.0, 'PL_TIE')
    with K.Sk(d, pl_tie, 'TIE_SK') as s:
        s.rect((-xl, 174.0, 45.5), (xl, 174.0, 51.5))
        s.rect((-xl, 174.0, -76.0), (xl, 174.0, -55.0))
    K.extrude(d, s.feat, 'MID_TIE_BARS', 8.0, mode=K.MID)
    # Side tie tabs linking front B5 tie-bar into front corner columns (X=+-60..+-75 -> 10.5 mm/side clear of B5 PCB!)
    with K.Sk(d, pl_tie, 'TIE_TABS_SK') as s:
        s.rect((-xl, 174.0, 45.5), (-60.0, 174.0, 70.0))
        s.rect((60.0, 174.0, 45.5), (xl, 174.0, 70.0))
    K.extrude(d, s.feat, 'MID_TIE_TABS', 8.0, mode=K.MID)
    # 5b. Mandatory 40x40x10 mm heatsink fan mount ledge below 104 mm heatsink (Y = 194, Z = 7.0..51.5, fan center Z = 30.0)
    #     Fan envelope Z = 10.0..50.0 clears PCB bottom face (Z = 55.0) by 5.0 mm & THT tails (Z = 52.5) by 2.5 mm;
    #     all 4 M3 holes (Z = 14.0 / 46.0) sit >= 5.5 mm inside solid PETG-CF, and Ø38 bore (Z = 11..49) has >= 2.5 mm walls!
    pl_hfan = K.plane(d, 'Y', 194.0, 'PL_HS_FAN')
    with K.Sk(d, pl_hfan, 'HS_FAN_LEDGE_SK') as s:
        s.rect((-41.5, 194.0, 7.0), (41.5, 194.0, 51.5))
    K.extrude(d, s.feat, 'HS_FAN_LEDGE', 4.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_hfan, 'HS_FAN_HOLES_SK') as s:
            s.circle((0.0, 194.0, 30.0), 19.0)
            for dx in (-16.0, +16.0):
                for dz in (-16.0, +16.0):
                    s.circle((dx, 194.0, 30.0 + dz), 1.65)
        K.extrude(d, s.feat, 'CUT_HS_FAN_HOLES', 14.0, cut=True, mode=K.MID)

    # 6. Upper-Body Power Board rev B6 standoff rails BEHIND PCB (X = +-46.0 +- 4.5 -> +-41.5..+-50.5, Z = +45.5..+51.5)
    #    3.5 mm M3 standoffs span Z = 51.5..55.0 so B6_Z_BACK stays 55.0 while clearing 2.5 mm THT leads by >= 1.0 mm!
    #    Exact PCB hole centers: X = +-46.0, Y_torso = 175.0 / 266.0 / 337.0 (Y_fp = 174 / 265 / 336).
    pl_b5 = K.plane(d, 'Z', 48.5, 'PL_B5_RAILS')
    with K.Sk(d, pl_b5, 'B5_RAILS_SK') as s:
        for sx in (-46.0, +46.0):
            s.rect((sx - 4.5, 170.0, 48.5), (sx + 4.5, D.Y_STEP, 48.5))
    K.extrude(d, s.feat, 'B5_RAILS', 6.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_b5, 'B5_HOLES_SK') as s:
            for (sx, by) in D.B6_HOLES_XY:
                s.circle((sx, by, 48.5), 1.65)
        K.extrude(d, s.feat, 'CUT_B5_HOLES', 20.0, cut=True, mode=K.MID)
        # 4 mm front-face relief pockets under J8-J11 limb pigtails & TH zip-tie holes (Y = 216..254 -> 7.5 mm total clearance)
        pl_b5r = K.plane(d, 'Z', 49.5, 'PL_B5_RELIEF')
        with K.Sk(d, pl_b5r, 'B5_RELIEF_SK') as s:
            for sx in (-46.0, +46.0):
                s.rect((sx - 4.8, 216.0, 49.5), (sx + 4.8, 254.0, 49.5))
        K.extrude(d, s.feat, 'CUT_B5_PIGTAIL_RELIEF', 4.0, cut=True, mode=K.MID)

    # 7. Dedicated clash-free buck12 rear-side carrier (X = -51..+13, Y = 200..285, Z = -59.5..-54.5)
    #    Solid backed carrier plate under central 40 x 57 x 3 mm 6061-T6 spreader (X = -41..-1, Y = 213..270, Z = -54.5..-51.5)
    #    plus 0.5 mm TGP 3000 gap pad compressed 20% to 0.4 mm (Z = -51.5..-51.1 -> 3.4 mm M3 standoffs from plate Z=-54.5 to PCB Z=-51.1).
    #    Mount buck12 with J1 UP (top edge Y = 285): all 24 J1-J6 PTH tails clear the spreader by >= 4.1 mm!
    pl_bk = K.plane(d, 'Z', -57.0, 'PL_BUCK')
    with K.Sk(d, pl_bk, 'BUCK_RAILS_SK') as s:
        s.rect((-51.0, 170.0, -57.0), (-43.0, D.Y_STEP, -57.0))
        s.rect((5.0, 170.0, -57.0), (13.0, D.Y_STEP, -57.0))
    K.extrude(d, s.feat, 'BUCK12_RAILS', 5.0, mode=K.MID)
    with K.Sk(d, pl_bk, 'BUCK_PLATE_SK') as s:
        s.rect((-51.0, 200.0, -57.0), (13.0, 285.0, -57.0))
    K.extrude(d, s.feat, 'BUCK12_PLATE', 5.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_bk, 'BUCK_HOLES_SK') as s:
            for (bx, by) in D.BUCK12_HOLES_XY:
                s.circle((bx, by, -57.0), 1.65)
        K.extrude(d, s.feat, 'CUT_BUCK_HOLES', 20.0, cut=True, mode=K.MID)

    # 8. Skeleton-mounted rear 48 V bench PSU XT90S inlet bracket (X = +-22, Y = 120..176, Z = -80..-74)
    pl_xt = K.plane(d, 'Z', -77.0, 'PL_XT90')
    with K.Sk(d, pl_xt, 'XT90_BRKT_SK') as s:
        s.rect((-22.0, 120.0, -77.0), (22.0, 176.0, -77.0))
    K.extrude(d, s.feat, 'XT90_BRACKET', 6.0, mode=K.MID)
    if not fea_clean:
        with K.Sk(d, pl_xt, 'XT90_CUT_SK') as s:
            s.rect((-10.75, 153.25, -77.0), (10.75, 164.75, -77.0))
            s.circle((-15.0, 159.0, -77.0), 1.65)
            s.circle((+15.0, 159.0, -77.0), 1.65)
        K.extrude(d, s.feat, 'CUT_XT90_POCKET', 20.0, cut=True, mode=K.MID)

    # 9. Base mounting holes (4x M6 pedestal +-50, 8x M4 future waist RS03 PCD 98, center Ø54 wire pass)
    with K.Sk(d, pl_b, 'BASE_HOLES_SK') as s:
        s.circle((0.0, 120.0, 0.0), 27.0)
        if not fea_clean:
            for sx in (-50.0, +50.0):
                for sz in (-50.0, +50.0):
                    s.circle((sx, 120.0, sz), 3.2)
            for (wx, wz) in _pts_circle(0.0, 0.0, 49.0, n=8, deg0=22.5):
                s.circle((wx, 120.0, wz), 2.15)
    K.extrude(d, s.feat, 'CUT_BASE_HOLES', 24.0, cut=True, mode=K.MID)

    if not fea_clean:
        # 10. Top mating pattern: 8x M5 bolts + 4x Ø5.0 dowel holes matching torso_upper_core
        with K.Sk(d, pl_t, 'TOP_BOLTS_SK') as s:
            for (bx, bz) in ((-64, -69), (+64, -69), (-64, +69), (+64, +69), (-64, 0), (+64, 0), (0, -69), (0, +69)):
                s.circle((float(bx), 348.6, float(bz)), 2.65)
            for (dx, dz) in ((-64, -34), (+64, -34), (-64, +34), (+64, +34)):
                s.circle((float(dx), 348.6, float(dz)), 2.55)
        K.extrude(d, s.feat, 'CUT_TOP_BOLTS', 28.0, cut=True, mode=K.MID)

        # 10b. Outer R01-D waist panel & rear hatch mounting holes (X=+-64, Y=140/320 on front/rear columns)
        pl_z0 = K.plane(d, 'Z', 0.0, 'PL_Z0')
        with K.Sk(d, pl_z0, 'WAIST_MOUNTS_SK') as s:
            for sx in (-64.0, +64.0):
                for sy in (140.0, 320.0):
                    s.circle((sx, sy, 0.0), 2.15)
        K.extrude(d, s.feat, 'CUT_WAIST_MOUNTS', 180.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    if not fea_clean:
        K.export(sw, d, out_dir / 'torso_lower_truss.STEP')
        K.export(sw, d, out_dir / 'torso_lower_truss.STL')
    info = dict(part=stem, volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.25e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_pitch_cup(sw, side, out_dir):
    """Build 1-piece PETG-CF scalloped 7-rib pitch motor mount cup (X = +-(100.0 .. 131.5), Ø140 x 31.5 mm).

    Replaces cantilevered Ø6 standoffs with a continuous 7-rib scalloped barrel (6.5x area, ~40x local stiffness):
      - Base flange (X=100..108, Ø140 OD): seats flush in torso_upper_core Ø140 shear pocket, 8x M5 on PCD 126
      - Scalloped barrel (X=108..127.5, Ø109.6 OD, Ø94.0 ID): 8 lug pockets (r=55.0 at 22.5+45k) + 90-deg boss relief
      - Front stator flange (X=127.5..131.5, Ø109.6 OD, Ø74.0 ID): 8x M4 on PCD 98 into RS03 + 7x M4 compression tie-bolts
    """
    import swkit as K
    tag = 'left' if side > 0 else 'right'
    path = out_dir / f'torso_pitch_cup_{tag}.SLDPRT'
    d = K.new_part(sw, path)

    # 1. Base mounting flange (X = 100.0 .. 108.0, 8.0 mm thick, Ø140 OD)
    x_bf = side * 104.0
    pl_bf = K.plane(d, 'X', x_bf, 'PL_BASE_FLG')
    with K.Sk(d, pl_bf, 'BASE_FLG_SK') as s:
        s.circle((x_bf, D.PITCH_Y, D.PITCH_Z), 70.0)
    K.extrude(d, s.feat, 'BASE_FLANGE', 8.0, mode=K.MID)

    # 2. Barrel + front flange solid cylinder (X = 104.0 .. 131.5 -> 4 mm overlap into base flange, OD Ø109.6 -> r=54.8 < 55.0 cover!)
    x_bar = side * ((104.0 + D.PITCH_RING_X1) / 2.0)
    L_bar = D.PITCH_RING_X1 - 104.0  # 27.5 mm
    pl_bar = K.plane(d, 'X', x_bar, 'PL_BARREL')
    with K.Sk(d, pl_bar, 'BARREL_SK') as s:
        s.circle((x_bar, D.PITCH_Y, D.PITCH_Z), 54.8)
    K.extrude(d, s.feat, 'BARREL_SOLID', L_bar, mode=K.MID)

    # 2b. R3.5 root fillet where outer barrel (r=54.8) meets base flange (X = +-108.0) -> slashes stress concentration!
    e_root = K.edges_where(d, lambda p: abs(abs(p[0]) - D.X_SIDE) < 0.3 and abs(math.hypot(p[1] - D.PITCH_Y, p[2] - D.PITCH_Z) - 54.8) < 0.8)
    if e_root:
        K.fillet(d, e_root, [3.5], 'FIL_BARREL_ROOT')

    # 3. Cut central Ø74.0 output rotor bore all the way through (X = 100..131.5)
    with K.Sk(d, pl_bar, 'ROTOR_BORE_SK') as s:
        s.circle((x_bar, D.PITCH_Y, D.PITCH_Z), D.PITCH_RING_ID / 2.0)  # r = 37.0 (clears Ø70 rotor by 2 mm)
    K.extrude(d, s.feat, 'CUT_ROTOR_BORE', 60.0, cut=True, mode=K.MID)

    # 4. Cut inboard motor cavity (X = 100.0 .. 127.5, depth 27.5 mm -> leaves 4.0 mm solid front stator flange at 127.5..131.5!):
    #    - Ø94.0 mm main body bore (r = 47.0 mm, clears Ø93.0 RS03 stator body)
    #    - 8x lug pockets (r = 7.4 mm centered at r = 46.5 at 22.5+45k -> reaches r = 53.9 mm > 53.0 lugs, continuous outer wall!)
    #    - 90-deg RS03 housing boss flat relief slot (24 mm wide Y = PITCH_Y+-12, Z = +43.5..+53.5 -> clears 51.0 boss!)
    x_cav = side * ((100.0 + D.PITCH_STATOR_X) / 2.0)
    L_cav = D.PITCH_STATOR_X - 100.0  # 27.5 mm
    pl_cav = K.plane(d, 'X', x_cav, 'PL_CAVITY')
    with K.Sk(d, pl_cav, 'CAV_BODY_SK') as s:
        s.circle((x_cav, D.PITCH_Y, D.PITCH_Z), 47.0)
    K.extrude(d, s.feat, 'CUT_CAV_BODY', L_cav, cut=True, mode=K.MID)

    with K.Sk(d, pl_cav, 'CAV_LUGS_SK') as s:
        for (py, pz) in _pts_circle(D.PITCH_Y, D.PITCH_Z, 46.5, n=8, deg0=22.5):
            s.circle((x_cav, py, pz), 7.4)
    K.extrude(d, s.feat, 'CUT_CAV_LUGS', L_cav, cut=True, mode=K.MID)

    # Smooth single off-center circle relief for RS03 90-deg housing boss (center dZ=+15, R=37.2 -> r_max=52.2 > 51.0 boss,
    # literal 0 RS03 overlaps, 2.60 mm continuous outer wall, 2.36 mm solid wall to 45/135 deg compression bolt holes!)
    with K.Sk(d, pl_cav, 'CAV_BOSS_SK') as s:
        s.circle((x_cav, D.PITCH_Y, D.PITCH_Z + 15.0), 37.2)
    K.extrude(d, s.feat, 'CUT_CAV_BOSS', L_cav, cut=True, mode=K.MID)

    # 5. Cut bolt holes:
    #    - 8x M4 RS03 front stator bolts (PCD 98 at 22.5+45k) through front flange
    #    - 7x M4 axial compression through-bolts in the 7 solid barrel ribs (PCD 102 at VALLEY_ANGLES_7)
    #    - 8x M5 base-flange bolts (PCD 126 at 22.5+45k) matching torso_upper_core
    with K.Sk(d, pl_bar, 'CUP_HOLES_SK') as s:
        for (py, pz) in _pts_circle(D.PITCH_Y, D.PITCH_Z, 49.0, n=8, deg0=22.5):
            s.circle((x_bar, py, pz), 2.15)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.PITCH_STANDOFF_PCD / 2.0, VALLEY_ANGLES_7):
            s.circle((x_bar, py, pz), 2.15)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
            s.circle((x_bar, py, pz), 2.65)
    K.extrude(d, s.feat, 'CUT_CUP_HOLES', 60.0, cut=True, mode=K.MID)

    # 5b. Flush counterbores on outboard faces so zero fastener heads protrude into the fixed pitch cover (|X|=108)
    #     or the 2.0 mm Rev C roll-drum gap (|X|=131.5..133.5):
    #     - 8x M4 RS03 stator + 7x M4 compression bolts: Ø8.4 x 2.2 mm flush counterbore at |X|=129.3..131.5
    #     - 8x M5 base-flange bolts: Ø10.2 x 3.2 mm flush counterbore at |X|=104.8..108.0
    x_cb_f = side * (D.PITCH_RING_X1 - 1.1)
    pl_cbf = K.plane(d, 'X', x_cb_f, 'PL_CB_FRONT')
    with K.Sk(d, pl_cbf, 'CB_FRONT_SK') as s:
        for (py, pz) in _pts_circle(D.PITCH_Y, D.PITCH_Z, 49.0, n=8, deg0=22.5):
            s.circle((x_cb_f, py, pz), 4.2)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.PITCH_STANDOFF_PCD / 2.0, VALLEY_ANGLES_7):
            s.circle((x_cb_f, py, pz), 4.2)
    K.extrude(d, s.feat, 'CUT_CB_FRONT', 2.2, cut=True, mode=K.MID)

    x_cb_b = side * (D.X_SIDE - 1.6)
    pl_cbb = K.plane(d, 'X', x_cb_b, 'PL_CB_BASE')
    with K.Sk(d, pl_cbb, 'CB_BASE_SK') as s:
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
            s.circle((x_cb_b, py, pz), 5.1)
    K.extrude(d, s.feat, 'CUT_CB_BASE', 3.2, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / f'torso_pitch_cup_{tag}.STEP')
    K.export(sw, d, out_dir / f'torso_pitch_cup_{tag}.STL')
    info = dict(part=f'torso_pitch_cup_{tag}', volume_mm3=K.volume(d),
                mass_petg_g=K.volume(d) * 1.25e-3, mass_al_g=K.volume(d) * 2.70e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_rotor_spacer(sw, out_dir):
    """Build 2.50 mm machined 6061-T6 pitch-rotor spacer (Ø44.0 OD x Ø22.0 ID, X = 130.0..132.5).

    Seats between RS03 front output rotor (X=130.0) and Rev C shoulder_roll_drum PAD_X to restore
    the 2.00 mm nominal / >=1.40 mm worst-case rotating gap to torso_pitch_cup (X=127.5..131.5).
      - 6x M4 clearance holes (Ø4.3) on PCD 30.36 at PAD_HOLES [-134 + 60k] deg
      - 3x Ø4.02 close-fit dowel bores on r=15.2 at PAD_PIN_ANGLES [-104, +16, +136] deg (Ø4x16 ISO 2338)
      - Ø22.0 central ID clears RS03 center recess (r<=8) and Rev C PAD Ø21.5 bore
    """
    import swkit as K
    path = out_dir / 'torso_rotor_spacer.SLDPRT'
    d = K.new_part(sw, path)
    x_mid = D.PITCH_OUT_X + D.ROTOR_SPACER_T / 2.0  # 131.25 mm
    pl = K.plane(d, 'X', x_mid, 'PL_SPACER')

    with K.Sk(d, pl, 'SPACER_RING_SK') as s:
        s.circle((x_mid, D.PITCH_Y, D.PITCH_Z), D.ROTOR_SPACER_OD / 2.0)  # r = 22.0
        s.circle((x_mid, D.PITCH_Y, D.PITCH_Z), D.ROTOR_SPACER_ID / 2.0)  # r = 11.0
    K.extrude(d, s.feat, 'SPACER_BODY', D.ROTOR_SPACER_T, mode=K.MID)

    pad_holes = [-134.0 + 60.0 * k for k in range(6)]
    pad_pins = [-104.0 + 120.0 * k for k in range(3)]
    with K.Sk(d, pl, 'SPACER_HOLES_SK') as s:
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.ROTOR_SPACER_BOLT_PCD / 2.0, pad_holes):
            s.circle((x_mid, py, pz), 2.15)  # M4 clearance (Ø4.3)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.ROTOR_SPACER_PIN_R, pad_pins):
            s.circle((x_mid, py, pz), 2.01)  # Ø4.02 close-fit dowel pass-through
    K.extrude(d, s.feat, 'CUT_SPACER_HOLES', 12.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_rotor_spacer.STEP')
    K.export(sw, d, out_dir / 'torso_rotor_spacer.STL')
    info = dict(part='torso_rotor_spacer', material='6061-T6', volume_mm3=K.volume(d),
                mass_al_g=K.volume(d) * 2.70e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_hs50_plate(sw, out_dir):
    """Build 96 x 80 x 4 mm flat Al thermal plate for 2x upright HS50 brake resistors (Y=392..472, Z=-74..-70)."""
    import swkit as K
    path = out_dir / 'torso_hs50_plate.SLDPRT'
    d = K.new_part(sw, path)
    z_mid = -72.0
    pl = K.plane(d, 'Z', z_mid, 'PL_HS50')

    with K.Sk(d, pl, 'HS50_OUTLINE') as s:
        s.rect((-48.0, 392.0, z_mid), (48.0, 472.0, z_mid))
    K.extrude(d, s.feat, 'HS50_BODY', 4.0, mode=K.MID)

    ez = K.edges_along(d, 'Z')
    if ez:
        K.fillet(d, ez, [4.0], 'FIL_HS50')

    with K.Sk(d, pl, 'HS50_HOLES') as s:
        for cx in (-21.0, +21.0):
            for dx in (-10.7, +10.7):
                for dy in (-19.85, +19.85):
                    s.circle((cx + dx, 432.0 + dy, z_mid), 1.7)
        for sx in (-41.0, +41.0):
            for sy in (399.0, 465.0):
                s.circle((sx, sy, z_mid), 2.15)
        # 2x M3 holes for Airpax 67L085 TO-220 brake-resistor thermostats, one directly at the foot of each HS50
        for tx in (-21.0, +21.0):
            s.circle((tx, 400.0, z_mid), 1.65)
    K.extrude(d, s.feat, 'CUT_HS50_HOLES', 16.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_hs50_plate.STEP')
    K.export(sw, d, out_dir / 'torso_hs50_plate.STL')
    info = dict(part='torso_hs50_plate', volume_mm3=K.volume(d), mass_g=K.volume(d) * 2.70e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_bench_pedestal(sw, out_dir):
    """Build 1-piece PETG lightened 180 mm tall Stage 1 bench pedestal (Y=-65..+115, 45-deg self-supporting cutouts)."""
    import swkit as K
    path = out_dir / 'torso_bench_pedestal.SLDPRT'
    d = K.new_part(sw, path)
    y_bot = D.Y_BASE - D.PEDESTAL_H  # -65.0

    # 8 mm base flange (190 x 190)
    pl_bf = K.plane(d, 'Y', y_bot + 4.0, 'PL_BF')
    with K.Sk(d, pl_bf, 'BF_SK') as s:
        s.rect((-95.0, y_bot + 4.0, -95.0), (95.0, y_bot + 4.0, 95.0))
    K.extrude(d, s.feat, 'BASE_FLANGE', 8.0, mode=K.MID)

    # 7 mm wall hollow column (120 x 120 OD -> matches 130 x 130 top flange with only 5 mm overhang!)
    pl_col = K.plane(d, 'Y', 25.0, 'PL_COL')
    with K.Sk(d, pl_col, 'COL_SK') as s:
        s.rect((-60.0, 25.0, -60.0), (60.0, 25.0, 60.0))
        s.rect((-53.0, 25.0, -53.0), (53.0, 25.0, 53.0))
    K.extrude(d, s.feat, 'PED_COLUMN', 170.0, mode=K.MID)

    # 8 mm open top flange (130 x 130 OD, 80 x 80 center window -> tiny 13 mm inner lip, minimal support!)
    pl_tf = K.plane(d, 'Y', D.Y_BASE - 4.0, 'PL_TF')
    with K.Sk(d, pl_tf, 'TF_SK') as s:
        s.rect((-65.0, D.Y_BASE - 4.0, -65.0), (65.0, D.Y_BASE - 4.0, 65.0))
        s.rect((-40.0, D.Y_BASE - 4.0, -40.0), (40.0, D.Y_BASE - 4.0, 40.0))
    K.extrude(d, s.feat, 'TOP_FLANGE', 8.0, mode=K.MID)

    # Central Ø80 vertical wire/vent bore through base flange
    with K.Sk(d, pl_bf, 'CENTER_VENT_SK') as s:
        s.circle((0.0, y_bot + 4.0, 0.0), 40.0)
    K.extrude(d, s.feat, 'CUT_CENTER_VENT', 20.0, cut=True, mode=K.MID)

    # 45-degree peaked self-supporting side lightening windows through all 4 column faces (zero supports!)
    pl_x0 = K.plane(d, 'X', 0.0, 'PL_X0')
    with K.Sk(d, pl_x0, 'WIN_X_SK') as s:
        s.poly([(0.0, -42.0, -34.0), (0.0, 56.0, -34.0), (0.0, 90.0, 0.0), (0.0, 56.0, 34.0), (0.0, -42.0, 34.0)], closed=True)
    K.extrude(d, s.feat, 'CUT_WIN_X', 150.0, cut=True, mode=K.MID)

    pl_z0 = K.plane(d, 'Z', 0.0, 'PL_Z0')
    with K.Sk(d, pl_z0, 'WIN_Z_SK') as s:
        s.poly([(-34.0, -42.0, 0.0), (-34.0, 56.0, 0.0), (0.0, 90.0, 0.0), (34.0, 56.0, 0.0), (34.0, -42.0, 0.0)], closed=True)
    K.extrude(d, s.feat, 'CUT_WIN_Z', 150.0, cut=True, mode=K.MID)

    with K.Sk(d, pl_bf, 'BF_HOLES') as s:
        for sx in (-78.0, +78.0):
            for sz in (-78.0, +78.0):
                s.circle((sx, y_bot + 4.0, sz), 4.3)
    K.extrude(d, s.feat, 'CUT_BF_HOLES', 20.0, cut=True, mode=K.MID)

    with K.Sk(d, pl_tf, 'TF_HOLES') as s:
        for sx in (-50.0, +50.0):
            for sz in (-50.0, +50.0):
                s.circle((sx, D.Y_BASE - 4.0, sz), 3.2)
    K.extrude(d, s.feat, 'CUT_TF_HOLES', 20.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_bench_pedestal.STEP')
    K.export(sw, d, out_dir / 'torso_bench_pedestal.STL')
    info = dict(part='torso_bench_pedestal', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.25e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_fea_assembly(sw, out_dir, part_specs):
    """Combine 4 structural Phase 1A parts (upper core, lower X-truss, L/R pitch cups) into one FEA model."""
    import swkit as K
    path = out_dir / 'torso_frame_fea.SLDPRT'
    d = K.new_part(sw, path)
    for p, n_expect in part_specs:
        n0 = len(K.solid_bodies(d))
        f = d.InsertPart3(str(p), 1, '')
        d.ForceRebuild3(False)
        n1 = len(K.solid_bodies(d))
        if f is None or n1 != n0 + n_expect:
            raise K.Failed(f'{p} inserted {n1 - n0} bodies, expected {n_expect}')
        K.log(f'insert {p.name}: +{n_expect} bodies (total {n1})')
    K.save(d)
    K.export(sw, d, out_dir / 'torso_frame_fea.STEP')
    K.export(sw, d, out_dir / 'torso_frame_fea.STL')
    info = dict(part='torso_frame_fea', bodies=len(K.bodies(d)), volume_mm3=K.volume(d), bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def cleanup_fea_scratch(folder):
    """Delete SolidWorks Simulation sidecar/temp files and lock files from folder."""
    folder = Path(folder)
    if not folder.exists():
        return 0
    exts = {'.cwr', '.ste', '.elf', '.gen', '.lcd', '.eff', '.cnt', '.lds', '.bdf', '.bd2',
            '.ida', '.stg', '.dsp', '.mas', '.out', '.log', '.gsz', '.swb', '.tmp'}
    removed = 0
    for p in list(folder.iterdir()):
        if not p.is_file():
            continue
        name_l = p.name.lower()
        if (
            (p.suffix.lower() in exts and name_l != 'runs.log')
            or name_l.endswith('-benchmark-solver.txt')
            or name_l == 'performancelog.txt'
            or p.name.startswith('~$')
        ):
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def run_fea(j, fea_path, out_dir, sizes=(11.0, 8.0, 6.0)):
    """Run FEA on local VM NVMe (%TEMP%) instead of Parallels host share, and always clean up scratch."""
    import numpy as np
    import swkit as K
    import swfea as F

    stage_dir = Path(tempfile.mkdtemp(prefix='roark_fea_'))
    local_fea = stage_dir / Path(fea_path).name
    shutil.copy2(fea_path, local_fea)
    d = None
    try:
        d = K.open_doc(j.sw, local_fea)

        f_base = K.pick(d, kind='plane', normal=(0, -1, 0),
                        inside=(-80.0, D.Y_BASE - 1.0, -85.0, 80.0, D.Y_BASE + 1.0, 85.0))
        f_cup_L = K.pick(d, kind='plane', normal=(+1, 0, 0),
                         inside=(D.PITCH_RING_X1 - 1.0, 360.0, -65.0, D.PITCH_RING_X1 + 1.0, 490.0, 65.0))
        f_cup_R = K.pick(d, kind='plane', normal=(-1, 0, 0),
                         inside=(-D.PITCH_RING_X1 - 1.0, 360.0, -65.0, -D.PITCH_RING_X1 + 1.0, 490.0, 65.0))
        if not f_base or not f_cup_L or not f_cup_R:
            raise RuntimeError(f'Face pick failed: base={len(f_base)}, L={len(f_cup_L)}, R={len(f_cup_R)}')

        # Worst-case simultaneous loads: 2 x 60 N.m RS03 stall + 170 N vertical + 20 N.m roll cantilever per side
        cases = {
            'SYMM_PEAK': [
                ('remote', f_cup_L, (+D.PITCH_OUT_X, D.PITCH_Y, D.PITCH_Z), (0.0, -85.0, 0.0), (+60.0, 0.0, -20.0)),
                ('remote', f_cup_R, (-D.PITCH_OUT_X, D.PITCH_Y, D.PITCH_Z), (0.0, -85.0, 0.0), (+60.0, 0.0, +20.0)),
            ],
            'ASYMM_TWIST': [
                ('remote', f_cup_L, (+D.PITCH_OUT_X, D.PITCH_Y, D.PITCH_Z), (0.0, -85.0, 0.0), (+60.0, 0.0, -20.0)),
                ('remote', f_cup_R, (-D.PITCH_OUT_X, D.PITCH_Y, D.PITCH_Z), (0.0, -85.0, 0.0), (-60.0, 0.0, +20.0)),
            ],
        }

        results = {}

        for cname, loads in cases.items():
            rows = []
            for el in sizes:
                sname = f'p1a_{cname[:4]}_{int(el * 10)}'
                r = F.static(
                    j, d, sname,
                    material=D.PETG_CF,
                    fixtures=[('fixed', f_base)],
                    loads=loads,
                    el=el,
                    solver=F.SOLVER_DIRECT,
                    keep_study=False,
                )
                pos = r.pos
                ax = np.abs(pos[:, 0])
                away = r.away(dist=12.0)  # fixed 12 mm mask away from fixture & remote-load faces across all meshes
                # Torso body (printed +Y up): |X| <= 108.0 and away
                mask_body = (ax <= D.X_SIDE + 0.1) & away
                # Pitch cup barrel (printed flat +X up): 108.0 < |X| < 127.5 (away from loaded X=+-131.5 face)
                mask_cup = (ax > D.X_SIDE + 0.1) & away

                def _petg_stats(m, normal):
                    if not np.any(m):
                        return dict(vm=0.0, vm_at=[], layer_t=0.0, lt_at=[], layer_s=0.0, ls_at=[])
                    vm, vm_at = r.peak(m)
                    lt, lt_at = r.layer_stress(normal, m)
                    ls, ls_at = r.layer_shear(normal, m)
                    return dict(vm=round(vm, 3), vm_at=vm_at,
                                layer_t=round(max(0.0, lt), 3), lt_at=lt_at,
                                layer_s=round(ls, 3), ls_at=ls_at)

                st_body = _petg_stats(mask_body, (0, 1, 0))
                st_cup = _petg_stats(mask_cup, (1, 0, 0))
                mdisp = float(r.max_disp())
                rxn = [round(float(v), 2) for v in r.reaction]

                def _sf(st):
                    return round(min(
                        D.PETG_CF_ALLOW['vm'] / max(st['vm'], 1e-6),
                        D.PETG_CF_ALLOW['layer_t'] / max(st['layer_t'], 1e-6),
                        D.PETG_CF_ALLOW['layer_s'] / max(st['layer_s'], 1e-6),
                    ), 2)

                row = dict(
                    el=el, nodes=int(r.nodes), disp_mm=round(mdisp, 4), reaction_N=rxn,
                    body=st_body, body_sf=_sf(st_body),
                    cup=st_cup, cup_sf=_sf(st_cup),
                )
                rows.append(row)
                print(f'[100% PETG-CF {cname} el={el}] nodes={r.nodes} disp={mdisp:.3f}mm rxnY={rxn[1]:.1f}N | '
                      f'Body vm={st_body["vm"]:.2f}@{st_body["vm_at"]} lt={st_body["layer_t"]:.2f} ls={st_body["layer_s"]:.2f} SF={row["body_sf"]} | '
                      f'Cup vm={st_cup["vm"]:.2f}@{st_cup["vm_at"]} lt={st_cup["layer_t"]:.2f} ls={st_cup["layer_s"]:.2f} SF={row["cup_sf"]}')

            if len(rows) >= 2:
                f0, f1 = rows[-2], rows[-1]
                def _drift(a, b):
                    return round(abs(b - a) / max(abs(b), 1e-6), 4)
                drifts = dict(
                    disp=_drift(f0['disp_mm'], f1['disp_mm']),
                    body_vm=_drift(f0['body']['vm'], f1['body']['vm']),
                    body_lt=_drift(f0['body']['layer_t'], f1['body']['layer_t']),
                    body_ls=_drift(f0['body']['layer_s'], f1['body']['layer_s']),
                    cup_vm=_drift(f0['cup']['vm'], f1['cup']['vm']),
                    cup_lt=_drift(f0['cup']['layer_t'], f1['cup']['layer_t']),
                    cup_ls=_drift(f0['cup']['layer_s'], f1['cup']['layer_s']),
                )
            else:
                drifts = {}
            results[cname] = dict(rows=rows, drifts=drifts)

        (out_dir / 'fea_results.json').write_text(json.dumps(results, indent=2))
        return results
    finally:
        if d is not None:
            try:
                K.close(j.sw, d)
            except Exception:
                pass
        shutil.rmtree(stage_dir, ignore_errors=True)
        cleanup_fea_scratch(out_dir)


def make_sheets(out_dir):
    """Generate 8-view orthographic + iso PNG sheets & Bambu P2S printability reports."""
    import sheet as S
    stls = sorted(out_dir.glob('torso_*.STL'))
    print_report = {}
    for stl in stls:
        tris = S.read_stl(stl)
        if any(k in stl.name for k in ('upper_core', 'lower_truss', 'pitch_cup', 'bench_pedestal')):
            up = '+x' if 'pitch_cup' in stl.name else '+y'
            print_report[stl.stem] = S.printability(tris, up=up, bed=D.P2S_BED)
        S.sheet([stl], out_dir / f'{stl.stem}_sheet.png', px=360)

    asm_parts = [
        out_dir / 'torso_upper_core.STL',
        out_dir / 'torso_lower_truss.STL',
        out_dir / 'torso_pitch_cup_left.STL',
        out_dir / 'torso_pitch_cup_right.STL',
        out_dir / 'torso_hs50_plate.STL',
        out_dir / 'torso_bench_pedestal.STL',
    ]
    asm_parts = [p for p in asm_parts if p.exists()]
    if asm_parts:
        S.sheet(asm_parts, out_dir / 'torso_frame_complete_sheet.png', px=460, together=True)

    (out_dir / 'printability.json').write_text(json.dumps(print_report, indent=2, default=str))
    return print_report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('build', 'spacer', 'upper_fix', 'cups_only', 'cup_fix', 'fea', 'fea_fast', 'quick_fea', 'sheets', 'all'), default='all')
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    D.verify()

    if args.mode in ('build', 'spacer', 'upper_fix', 'cups_only', 'cup_fix', 'fea', 'fea_fast', 'quick_fea', 'all'):
        import swkit as K
        with K.job(visible=True, log_to=OUT_DIR) as j:
            sw = j.sw
            summary = []
            if args.mode in ('build', 'quick_fea', 'all'):
                p_uc, i_uc = build_upper_core(sw, OUT_DIR); summary.append(i_uc)
                p_lt, i_lt = build_lower_truss(sw, OUT_DIR); summary.append(i_lt)
                p_cl, i_cl = build_pitch_cup(sw, +1, OUT_DIR); summary.append(i_cl)
                p_cr, i_cr = build_pitch_cup(sw, -1, OUT_DIR); summary.append(i_cr)
                p_sp, i_sp = build_rotor_spacer(sw, OUT_DIR); summary.append(i_sp)
                p_hs, i_hs = build_hs50_plate(sw, OUT_DIR); summary.append(i_hs)
                p_pd, i_pd = build_bench_pedestal(sw, OUT_DIR); summary.append(i_pd)

                fea_tmp = Path(tempfile.mkdtemp(prefix='roark_feabld_'))
                try:
                    p_uc_f, _ = build_upper_core(sw, fea_tmp, fea_clean=True)
                    p_lt_f, _ = build_lower_truss(sw, fea_tmp, fea_clean=True)
                    p_fea, i_fea = build_fea_assembly(sw, OUT_DIR, [
                        (p_uc_f, 1), (p_lt_f, 1), (p_cl, 1), (p_cr, 1),
                    ])
                finally:
                    shutil.rmtree(fea_tmp, ignore_errors=True)
                summary.append(i_fea)
                (OUT_DIR / 'build_summary.json').write_text(json.dumps(summary, indent=2))
                print('BUILD COMPLETE:', len(summary), 'models saved to', OUT_DIR)

            elif args.mode == 'spacer':
                _, i_sp = build_rotor_spacer(sw, OUT_DIR)
                print('SPACER COMPLETE:', json.dumps(i_sp))

            elif args.mode == 'upper_fix':
                build_upper_core(sw, OUT_DIR)
                fea_tmp = Path(tempfile.mkdtemp(prefix='roark_feabld_'))
                try:
                    p_uc_f, _ = build_upper_core(sw, fea_tmp, fea_clean=True)
                    p_lt_f, _ = build_lower_truss(sw, fea_tmp, fea_clean=True)
                    build_fea_assembly(sw, OUT_DIR, [
                        (p_uc_f, 1), (p_lt_f, 1),
                        (OUT_DIR / 'torso_pitch_cup_left.SLDPRT', 1),
                        (OUT_DIR / 'torso_pitch_cup_right.SLDPRT', 1),
                    ])
                finally:
                    shutil.rmtree(fea_tmp, ignore_errors=True)
                run_fea(j, OUT_DIR / 'torso_frame_fea.SLDPRT', OUT_DIR, sizes=(10.0,))

            elif args.mode in ('cups_only', 'cup_fix'):
                p_cl, _ = build_pitch_cup(sw, +1, OUT_DIR)
                p_cr, _ = build_pitch_cup(sw, -1, OUT_DIR)
                build_fea_assembly(sw, OUT_DIR, [
                    (OUT_DIR / 'torso_upper_core.SLDPRT', 1),
                    (OUT_DIR / 'torso_lower_truss.SLDPRT', 1),
                    (p_cl, 1), (p_cr, 1),
                ])
                if args.mode == 'cup_fix':
                    run_fea(j, OUT_DIR / 'torso_frame_fea.SLDPRT', OUT_DIR, sizes=(10.0,))

            if args.mode in ('fea', 'all'):
                run_fea(j, OUT_DIR / 'torso_frame_fea.SLDPRT', OUT_DIR)
            elif args.mode == 'fea_fast':
                run_fea(j, OUT_DIR / 'torso_frame_fea.SLDPRT', OUT_DIR, sizes=(10.0,))
            elif args.mode == 'quick_fea':
                run_fea(j, OUT_DIR / 'torso_frame_fea.SLDPRT', OUT_DIR, sizes=(8.0,))

    if args.mode in ('sheets', 'spacer', 'upper_fix', 'cups_only', 'cup_fix', 'fea_fast', 'quick_fea', 'all'):
        make_sheets(OUT_DIR)
        print('SHEETS COMPLETE')

    n_clean = cleanup_fea_scratch(OUT_DIR)
    if n_clean:
        print(f'CLEANED {n_clean} scratch files from {OUT_DIR}')


if __name__ == '__main__':
    main()

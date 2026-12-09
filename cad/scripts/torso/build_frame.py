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
_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
_CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(_CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(_CAD_DADDY_SW))

import dims as D

OUT_DIR = REPO / 'cad' / '_wip' / 'torso_frame'

# 7 clear valleys around RS03 (omitting 90 deg where RS03 housing boss reaches r=51.0 mm)
VALLEY_ANGLES_7 = [0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0]


def _pts_circle(cx, cy, r, n=8, deg0=0.0):
    return [(cx + r * math.cos(math.radians(deg0 + 360.0 * k / n)),
             cy + r * math.sin(math.radians(deg0 + 360.0 * k / n))) for k in range(n)]


def _pts_angles(cx, cy, r, angles_deg):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in angles_deg]


def _loft_cut_frame(d, sketches, name):
    """Lofted cut through closed section sketches (clean 2-station ruled bevels with zero stair-steps)."""
    import pythoncom
    from win32com.client import VARIANT
    import swkit as K
    nul = VARIANT(pythoncom.VT_DISPATCH, None)
    v0 = K.volume(d)
    d.ClearSelection2(True)
    for k in sketches:
        k.Select2(True, 1)
    f = d.FeatureManager.InsertCutBlend(False, True, False, 1.0, 0, 0, False, 0, 0, 0, True, True)
    if f is None:
        raise RuntimeError(f'{name}: InsertCutBlend failed')
    d.ForceRebuild3(False)
    f.Name = name
    dv = v0 - K.volume(d)
    if dv <= 1.0:
        raise RuntimeError(f'{name}: loft cut removed {dv:.2f} mm3')
    K.log(f'{name}: cut {dv:.2f} mm3')
    return f


def _rrect_pts(x0, z0, x1, z1, y, r=4.0, steps=4):
    """Rounded rectangle on horizontal plane Y=y (eliminates stress risers and wire-chafing sharp corners)."""
    pts = []
    corners = [
        (x1 - r, z1 - r, 0.0, math.pi / 2.0),
        (x0 + r, z1 - r, math.pi / 2.0, math.pi),
        (x0 + r, z0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, z0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cz, a0, a1 in corners:
        for k in range(steps + 1):
            a = a0 + (a1 - a0) * (k / steps)
            pts.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    return pts


def _rstadium_yz(y0, z0, y1, z1, x, r=3.5, steps=4):
    """Rounded rectangle on vertical plane X=x (for smooth umbilical pass-through tunnels)."""
    pts = []
    corners = [
        (y1 - r, z1 - r, 0.0, math.pi / 2.0),
        (y0 + r, z1 - r, math.pi / 2.0, math.pi),
        (y0 + r, z0 + r, math.pi, 1.5 * math.pi),
        (y1 - r, z0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cy, cz, a0, a1 in corners:
        for k in range(steps + 1):
            a = a0 + (a1 - a0) * (k / steps)
            pts.append((x, cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def _rrect_xy(x0, y0, x1, y1, z, r=4.0, steps=4):
    """Rounded rectangle on vertical plane Z=z."""
    pts = []
    corners = [
        (x1 - r, y1 - r, 0.0, math.pi / 2.0),
        (x0 + r, y1 - r, math.pi / 2.0, math.pi),
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(steps + 1):
            a = a0 + (a1 - a0) * (k / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def _crown_arch_yz(x, cy, cz, r=72.5, y_base=486.0, z_half=24.0, steps=28):
    """Smooth upper circular arch on vertical plane X=x (reinforces Ø140.5 pitch pocket crown above Y=495)."""
    pts = [(x, y_base, -z_half)]
    for k in range(steps + 1):
        z = -z_half + (2.0 * z_half) * (k / steps)
        y = cy + math.sqrt(max(1.0, r * r - (z - cz) ** 2))
        pts.append((x, y, z))
    pts.append((x, y_base, z_half))
    return pts


def build_upper_core(sw, out_dir, fea_clean=False):
    """Build 1-piece monolithic modular PET-GF15 upper torso core (North Star v10.1: X=+-108, Y=353.6..503, Z=+-80).

    Aerospace-clean single rigid chassis with fully modular internal compute/sensor bays:
      - 16 mm side load walls with unbroken 360-deg Ø140.5 x 8 mm shear pockets (2.25 mm arched shoulder crown),
        8x M5 pitch-cup bolts per side fully enclosed in |Z|=52 corner gussets (2.45 mm wall, 100% flat washer seat)
      - Interlocking 4.5 mm bottom shear recess + 8x M5 + 4x Ø5 dowel pins mating already-printed torso_lower_truss
      - Flat 12 mm ROOF_DECK (Z=-58..+58, rear thermal baffle to Z=-65 across |X|<=48 sealing fan recirculation) with
        2x Ø37.2 roof fans (8x top-down RX-M3), direct 19.3 mm 2-hole GY-BNO085 RX-M2.5 + 44 mm modular RX-M3 roof bay,
        and Ø64 NECK_BOSS (4x RX-M4 on PCD 50, Ø26 center bore, open +Z cable tie hole)
      - Modular upper compute bay: 4x support-free 45-deg corbelled RX-M3 ledges at (+-66.5, +-71.0, Y=411.0) carrying
        slide-out torso_jetson_tray (eliminates 6,826 mm^2 of internal print supports & 4 fixed posts)
      - Modular lower compute/CAN bay: clean flat Y=359.6 floor with universal 96x68 mm RX-M3 grid at (+-48, -46/+22)
        carrying removable torso_pi_tray, plus -X microSD extraction channel & under-step fuse/XT30 zip-tie slots
      - Rear HS50 thermal rails recessed 5 mm forward (Z=-65..-55, |X|=36..48, 4x RX-M4) for 5 mm thermal standoffs
        and +1.12 mm resistor M3 nut clearance, tied monolithically from STEP_DECK straight into ROOF_DECK
      - Exact Ø4.0 Ruthex RX-M3 front/rear chest shell pilots at (+-86, 374) & aligned 10.5x22 mm rear umbilical tunnels
    """
    import swkit as K
    stem = 'torso_upper_core_fea' if fea_clean else 'torso_upper_core'
    path = out_dir / f'{stem}.SLDPRT'
    d = K.new_part(sw, path)
    x_out = D.X_SIDE          # 108.0 mm
    z_max = D.Z_CORE_HALF     # 80.0 mm
    side_t = 16.0             # 16 mm side walls (X = +-92..+-108; outer 8 mm recessed for Ø140 pitch cup flange)
    x_in = x_out - side_t     # 92.0 mm

    # 1. Left & right 16 mm side load walls + smooth r=72.5 arched shoulder crown cap over Ø140.5 shear pockets
    for sx, tag in ((+1, 'SIDE_L'), (-1, 'SIDE_R')):
        xm = sx * (x_in + side_t / 2.0)
        pl = K.plane(d, 'X', xm, f'PL_{tag}')
        with K.Sk(d, pl, f'{tag}_SK') as s:
            s.rect((xm, D.Y_STEP, -z_max), (xm, D.Y_TOP, z_max))
        K.extrude(d, s.feat, tag, side_t, mode=K.MID)
        with K.Sk(d, pl, f'{tag}_CROWN_SK') as s:
            s.poly(_crown_arch_yz(xm, D.PITCH_Y, D.PITCH_Z, r=72.5, y_base=486.0, z_half=24.0), closed=True)
        K.extrude(d, s.feat, f'{tag}_CROWN', side_t, mode=K.MID)

    # 2. Roof cross-beam deck (Y = 483..495, 12 mm thick, X = +-108, Z = +-58) + rear recirculation baffle (|X|<=48, Z=-65..-58)
    pl_roof = K.plane(d, 'Y', 489.0, 'PL_ROOF')
    with K.Sk(d, pl_roof, 'ROOF_SK') as s:
        s.rect((-x_out, 489.0, -58.0), (x_out, 489.0, 58.0))
    K.extrude(d, s.feat, 'ROOF_DECK', 12.0, mode=K.MID)
    with K.Sk(d, pl_roof, 'ROOF_BAFFLE_SK') as s:
        s.rect((-48.0, 489.0, -65.0), (48.0, 489.0, -55.0))
    K.extrude(d, s.feat, 'ROOF_REAR_BAFFLE', 12.0, mode=K.MID)

    # 2b. Roof exhaust openings: 2x Ø37.2 mm bores (r=18.6 -> 2.03 mm solid ligament to RX-M3 fan inserts!)
    with K.Sk(d, pl_roof, 'ROOF_WIN') as s:
        for (fx, fz) in D.ROOF_FAN_CENTERS_XZ:
            s.circle((fx, 489.0, fz), 18.6)
    K.extrude(d, s.feat, 'CUT_ROOF_WIN', 24.0, cut=True, mode=K.MID)

    # 3. Step floor & cross-beam deck (Y = 353.6..367.6, 14 mm thick -> 9.5 mm solid above 4.5 mm shear spigot recess)
    pl_step = K.plane(d, 'Y', 360.6, 'PL_STEP')
    with K.Sk(d, pl_step, 'STEP_SK') as s:
        s.rect((-x_out, 360.6, -z_max), (x_out, 360.6, z_max))
    K.extrude(d, s.feat, 'STEP_DECK', 14.0, mode=K.MID)

    # Rounded stadium wire passages, B5 chimney (aligned Z=18..50 with lower truss), & under-step fuse/XT30 zip-tie slots
    with K.Sk(d, pl_step, 'STEP_PASSAGES') as s:
        s.poly(_rrect_pts(-38.0, 18.0, 38.0, 50.0, 360.6, r=5.0), closed=True)
        s.poly(_rrect_pts(-40.0, -55.0, 40.0, -41.0, 360.6, r=4.0), closed=True)
        s.poly(_rrect_pts(-89.0, -24.0, -78.0, 24.0, 360.6, r=4.0), closed=True)
        s.poly(_rrect_pts(78.0, -24.0, 89.0, 24.0, 360.6, r=4.0), closed=True)
        if not fea_clean:
            for sx in (-1.0, +1.0):
                x0, x1 = sorted((sx * 80.0, sx * 87.0))
                for zc in (-44.5, -32.5, +32.5, +44.5):
                    s.poly(_rrect_pts(x0, zc - 1.5, x1, zc + 1.5, 360.6, r=1.0), closed=True)
    K.extrude(d, s.feat, 'CUT_STEP_PASSAGES', 32.0, cut=True, mode=K.MID)

    # Modular lower-bay compute tray pocket (flat Y=359.6 floor, 6.0 mm solid slab for universal 96x68 mm RX-M3 grid)
    pl_sthin = K.plane(d, 'Y', 363.6, 'PL_STHIN')
    with K.Sk(d, pl_sthin, 'STHIN_SK') as s:
        s.poly(_rrect_pts(-54.5, -52.5, 54.5, 28.5, 363.6, r=5.0), closed=True)
    K.extrude(d, s.feat, 'CUT_LOWER_BAY_POCKET', 8.0, cut=True, mode=K.MID)

    # -X microSD extraction channel (Y=361.6..367.6, Z=-20..-7 -> clears Pi microSD & leaves 3.5 mm over spigot, 2 mm to (-64,0) washer)
    if not fea_clean:
        pl_sd = K.plane(d, 'Y', 364.6, 'PL_SD_NOTCH')
        with K.Sk(d, pl_sd, 'SD_NOTCH_SK') as s:
            s.poly(_rrect_pts(-69.0, -20.0, -52.0, -7.0, 364.6, r=2.0), closed=True)
        K.extrude(d, s.feat, 'CUT_MICROSD_NOTCH', 6.0, cut=True, mode=K.MID)

    # Interlocking 4.5 mm shear spigot recess on underside of step deck (Y = 353.6..358.1, mates printed torso_lower_truss)
    pl_spig = K.plane(d, 'Y', 355.85, 'PL_SPIGOT')
    with K.Sk(d, pl_spig, 'SPIGOT_RECESS_SK') as s:
        s.rect((-72.1, 355.85, -77.1), (72.1, 355.85, 77.1))
        s.rect((-55.9, 355.85, -60.9), (55.9, 355.85, 60.9))
    K.extrude(d, s.feat, 'CUT_SPIGOT_RECESS', 4.5, cut=True, mode=K.MID)

    # 4. Four corner vertical gusset columns (X = +-73..+-96, Z = +-52..+-80, Y = 353.6..495.0)
    #    Fully encloses all 16 pitch-cup M5 bores (|Z|=57.1 -> 2.45 mm wall, 100% flat washer seat at X=+-73)!
    pl_my = K.plane(d, 'Y', 424.3, 'PL_MIDY')
    with K.Sk(d, pl_my, 'TOWERS_SK') as s:
        for sx in (-1, +1):
            for sz in (-1, +1):
                x0, x1 = sorted((sx * 73.0, sx * 96.0))
                z0, z1 = sorted((sz * 52.0, sz * z_max))
                s.rect((x0, 424.3, z0), (x1, 424.3, z1))
    K.extrude(d, s.feat, 'CORNER_GUSSETS', 141.4, mode=K.MID)

    # 4b. R3.0 fillet at the 4 re-entrant step-deck / corner-gusset root lines (Y=367.6, X=+-73)
    e_step_root = K.edges_where(d, lambda p: abs(p[1] - 367.6) < 0.3 and abs(abs(p[0]) - 73.0) < 0.3 and abs(p[2]) > 52.0)
    if e_step_root:
        K.fillet(d, e_step_root, [3.0], 'FIL_STEP_GUSSETS')

    # 4c. 4x support-free 45-deg corbelled RX-M3 ledges on CORNER_GUSSETS (|X|=60..73, |Z|=65..77, Y=395..411)
    #     Mounts modular slide-out torso_jetson_tray at Y=411.0 with zero internal print supports!
    for sz, ztag in ((+1.0, 'F'), (-1.0, 'R')):
        zm = sz * 71.0
        pl_jl = K.plane(d, 'Z', zm, f'PL_JET_LEDGE_{ztag}')
        with K.Sk(d, pl_jl, f'JET_LEDGE_{ztag}_SK') as s:
            for sx in (-1.0, +1.0):
                s.poly([
                    (sx * 73.5, 395.0, zm),
                    (sx * 73.5, 411.0, zm),
                    (sx * 60.0, 411.0, zm),
                    (sx * 60.0, 408.0, zm),
                    (sx * 73.0, 395.0, zm),
                ], closed=True)
        K.extrude(d, s.feat, f'JETSON_LEDGES_{ztag}', 12.0, mode=K.MID)
    if not fea_clean:
        pl_jlm = K.plane(d, 'Y', 407.5, 'PL_JET_LEDGE_HOLES')
        with K.Sk(d, pl_jlm, 'JET_LEDGE_HOLES_SK') as s:
            for sx in (-66.5, +66.5):
                for sz in (-71.0, +71.0):
                    s.circle((sx, 407.5, sz), 2.00)  # Ø4.00 mm exact Ruthex RX-M3x5.7 blind 7.0 mm (Y=404..411)
        K.extrude(d, s.feat, 'CUT_JET_LEDGE_HOLES', 7.0, cut=True, mode=K.MID)

    # 5. Cut circular Ø140.5 x 8 mm shear pockets on outboard faces (X = +-100..+-108; unbroken inside r=72.5 crown!)
    for sx, tag in ((+1, 'POCKET_L'), (-1, 'POCKET_R')):
        xm = sx * 104.0
        pl = K.plane(d, 'X', xm, f'PL_{tag}')
        with K.Sk(d, pl, f'{tag}_SK') as s:
            s.circle((xm, D.PITCH_Y, D.PITCH_Z), 70.25)  # Ø140.5 mm circular shear register
        K.extrude(d, s.feat, f'CUT_{tag}', 8.0, cut=True, mode=K.MID)

    # 6. Cut full RS03 lug-cleared bore (r = 55.5 mm, Ø111 mm) through remaining X = +-76..+-100 side walls
    pl_x0 = K.plane(d, 'X', 0.0, 'PL_X0')
    with K.Sk(d, pl_x0, 'RS03_BORE_SK') as s:
        s.circle((0.0, D.PITCH_Y, D.PITCH_Z), 55.5)
    K.extrude(d, s.feat, 'CUT_RS03_BORE', 230.0, cut=True, mode=K.MID)

    # 6b. Clean rounded L/R rear umbilical pass-through tunnels (Y = 414..436, Z = -66.5..-56.0, |X| = 72..110)
    #     10.5 x 22 mm stadium: 0.00 mm step to torso_pitch_cup, 0.5 mm clear of Ø111 bore (zero cusp sliver)!
    for sx, stag in ((+1.0, 'L'), (-1.0, 'R')):
        xm = sx * 91.0
        pl_u = K.plane(d, 'X', xm, f'PL_UMB_{stag}')
        with K.Sk(d, pl_u, f'UMBILICAL_{stag}_SK') as s:
            s.poly(_rstadium_yz(414.0, -66.5, 436.0, -56.0, xm, r=4.0), closed=True)
        K.extrude(d, s.feat, f'CUT_UMBILICAL_{stag}', 38.0, cut=True, mode=K.MID)

    # 7. Solid circular neck mounting boss (Y = 490..503, OD Ø64, Ø26 center harness pass-through, 4x Ø5.6 Ruthex RX-M4 on PCD 50)
    pl_neck = K.plane(d, 'Y', 496.5, 'PL_NECK')
    with K.Sk(d, pl_neck, 'NECK_SK') as s:
        s.circle((0.0, 496.5, 0.0), 32.0)
    K.extrude(d, s.feat, 'NECK_BOSS', 13.0, mode=K.MID)
    e_neck_root = K.edges_where(d, lambda p: abs(p[1] - 495.0) < 0.3 and abs(math.hypot(p[0], p[2]) - 32.0) < 1.0)
    if e_neck_root:
        K.fillet(d, e_neck_root, [2.0], 'FIL_NECK_ROOT')
    if not fea_clean:
        with K.Sk(d, pl_neck, 'NECK_HOLES') as s:
            s.circle((0.0, 496.5, 0.0), 13.0)
            for (nx, nz) in _pts_circle(0.0, 0.0, 25.0, n=4, deg0=45.0):
                s.circle((nx, 496.5, nz), 2.80)  # Ø5.60 mm exact Ruthex RX-M4x8.1 heat-set insert bore!
            # Open +Z neck cable tie-down hole aligned with yoke front cable slot
            s.circle((0.0, 496.5, 19.0), 1.8)
        K.extrude(d, s.feat, 'CUT_NECK_HOLES', 40.0, cut=True, mode=K.MID)

        # 7b. Roof electronics top-down heat-set inserts (8.0 mm blind from Y=495 down to Y=487 -> 4 mm solid roof floor!):
        #     - 2x 40 mm roof fans: 8x Ø4.00 mm RX-M3x5.7 (bolt/swap fans from top without removing Jetson!)
        #     - Direct 2-hole GY-BNO085 IMU: 2x Ø4.00 mm RX-M2.5x5.7 at (+-9.65, 41.5) (19.3 mm C-C)
        #     - Modular roof-sensor accessory bay: 2x Ø4.00 mm RX-M3x5.7 at (+-22.0, 41.5) (44.0 mm C-C)
        pl_re = K.plane(d, 'Y', 491.0, 'PL_ROOF_ELEC')
        with K.Sk(d, pl_re, 'ROOF_ELEC_HOLES') as s:
            for (fx, fz) in D.ROOF_FAN_CENTERS_XZ:
                for dx in (-16.0, +16.0):
                    for dz in (-16.0, +16.0):
                        s.circle((fx + dx, 491.0, fz + dz), 2.00)
            ix, iz = D.BNO085_CENTER_XZ
            for dx in (-9.65, +9.65):
                s.circle((ix + dx, 491.0, iz), 2.00)
            for dx in (-22.0, +22.0):
                s.circle((ix + dx, 491.0, iz), 2.00)
        K.extrude(d, s.feat, 'CUT_ROOF_ELEC_HOLES', 8.0, cut=True, mode=K.MID)

    # 8. (Modular compute trays torso_jetson_tray & torso_pi_tray are separate flat zero-support printed parts!)

    # 9. Smooth aerospace shoulder sculpting (ZERO jagged stair-steps, ZERO roof knife-edges!):
    #    a) Outer side/gusset front & rear top slopes ONLY outboard of center roof deck (|X| = 72..109, |Z| = 54..82)
    for sx, stag in ((+1.0, 'L'), (-1.0, 'R')):
        xm = sx * 90.5
        pl_s = K.plane(d, 'X', xm, f'PL_TOP_SLOPE_{stag}')
        with K.Sk(d, pl_s, f'TOP_SLOPE_{stag}_SK') as s:
            s.poly([(xm, 495.5, 54.0), (xm, 495.5, 82.0), (xm, 458.0, 82.0)], closed=True)
            s.poly([(xm, 495.5, -54.0), (xm, 495.5, -82.0), (xm, 458.0, -82.0)], closed=True)
        K.extrude(d, s.feat, f'CUT_TOP_SLOPE_{stag}', 38.0, cut=True, mode=K.MID)

    #    b) 4 vertical outer corner chamfers above Y=368 (Y=368..498, preserving lower-truss step flange & Ø140.5 pocket)
    pl_ch1 = K.plane(d, 'Y', 433.0, 'PL_CH_MID')
    with K.Sk(d, pl_ch1, 'CH_MID_SK') as s:
        for sx in (-1.0, +1.0):
            for sz in (-1.0, +1.0):
                s.poly([
                    (sx * 94.0, 433.0, sz * 81.0),
                    (sx * 109.0, 433.0, sz * 81.0),
                    (sx * 109.0, 433.0, sz * 70.5),
                ], closed=True)
    K.extrude(d, s.feat, 'CUT_CORNER_CHAMFERS', 130.0, cut=True, mode=K.MID)

    #    c) 4 silky-smooth single-facet 2-station ruled corner bevels (Y=460..496 -> strictly clear of r=72.5 crown |Z|<=24!)
    pl_cb_lo = K.plane(d, 'Y', 460.0, 'PL_CBL_LO')
    pl_cb_hi = K.plane(d, 'Y', 496.0, 'PL_CBL_HI')
    for sx, tx in ((+1.0, 'L'), (-1.0, 'R')):
        for sz, tz in ((+1.0, 'F'), (-1.0, 'B')):
            tag = f'{tx}{tz}'
            with K.Sk(d, pl_cb_lo, f'SK_CB_{tag}_0') as s0:
                s0.poly([
                    (sx * 94.0, 460.0, sz * 82.0),
                    (sx * 110.0, 460.0, sz * 82.0),
                    (sx * 110.0, 460.0, sz * 70.5),
                ], closed=True)
            with K.Sk(d, pl_cb_hi, f'SK_CB_{tag}_1') as s1:
                s1.poly([
                    (sx * 76.0, 496.0, sz * 58.0),
                    (sx * 110.0, 496.0, sz * 58.0),
                    (sx * 110.0, 496.0, sz * 27.5),
                ], closed=True)
            _loft_cut_frame(d, [s0.feat, s1.feat], f'CUT_SMOOTH_BEVEL_{tag}')

    #    d) Crisp 3.0 mm 45-deg edge chamfers along front ROOF_DECK edge (Z=+55..+58) and rear baffle edge (Z=-62..-65)
    pl_rc = K.plane(d, 'X', 0.0, 'PL_ROOF_CHAM')
    with K.Sk(d, pl_rc, 'ROOF_CHAM_F_SK') as s:
        s.poly([(0.0, 495.5, 55.0), (0.0, 495.5, 58.5), (0.0, 492.0, 58.5)], closed=True)
    K.extrude(d, s.feat, 'CUT_ROOF_CHAMFER_F', 160.0, cut=True, mode=K.MID)
    with K.Sk(d, pl_rc, 'ROOF_CHAM_RB_SK') as s:
        s.poly([(0.0, 495.5, -62.0), (0.0, 495.5, -65.5), (0.0, 492.0, -65.5)], closed=True)
    K.extrude(d, s.feat, 'CUT_ROOF_CHAMFER_RB', 96.0, cut=True, mode=K.MID)
    for sx, stag in ((+1.0, 'L'), (-1.0, 'R')):
        xm = sx * 64.0
        pl_ro = K.plane(d, 'X', xm, f'PL_ROOF_CHAM_R_{stag}')
        with K.Sk(d, pl_ro, f'ROOF_CHAM_R_{stag}_SK') as s:
            s.poly([(xm, 495.5, -55.0), (xm, 495.5, -58.5), (xm, 492.0, -58.5)], closed=True)
        K.extrude(d, s.feat, f'CUT_ROOF_CHAMFER_R_{stag}', 32.0, cut=True, mode=K.MID)

    # 9b. Recessed rear HS50 thermal-isolation mounting rails (Y=367.6..485.0, Z=-65..-55, |X|=36..48):
    #     - 5.0 mm recessed forward of torso_hs50_plate (Z=-74..-70) for 4x ceramic/G10/SS thermal standoffs!
    #     - Inner edge |X|=36.0 gives +1.12 mm X clearance (+ 2.5 mm Z air gap) to all HS50 resistor M3 nuts!
    #     - Runs straight up from STEP_DECK into ROOF_REAR_BAFFLE with zero overhangs!
    pl_hs = K.plane(d, 'Z', -60.0, 'PL_HS50_TABS')
    with K.Sk(d, pl_hs, 'HS50_TABS_SK') as s:
        for sx in (-1.0, +1.0):
            x0, x1 = sorted((sx * 36.0, sx * 48.0))
            s.rect((x0, 367.6, -60.0), (x1, 485.0, -60.0))
    K.extrude(d, s.feat, 'HS50_TABS', 10.0, mode=K.MID)
    if not fea_clean:
        pl_hsh = K.plane(d, 'Z', -60.4, 'PL_HS50_HOLES')
        with K.Sk(d, pl_hsh, 'HS50_TAB_HOLES') as s:
            for sx in (-41.0, +41.0):
                for sy in (399.0, 465.0):
                    s.circle((sx, sy, -60.4), 2.80)  # Ø5.60 mm exact Ruthex RX-M4x8.1, 9.2 mm blind (Z=-65..-55.8)
        K.extrude(d, s.feat, 'CUT_HS50_TAB_HOLES', 9.2, cut=True, mode=K.MID)

        # 9c. Outer R01-D chest shell mounting insert pockets (14 mm blind on front Z=+66..+80 & rear Z=-80..-66;
        #     X=+-86, Y=374 -> exact Ø4.00 mm Ruthex RX-M3x5.7 heat-set insert bore!)
        for sz, stag in ((+1, 'FRONT'), (-1, 'REAR')):
            zm = sz * 73.0
            pl_sh = K.plane(d, 'Z', zm, f'PL_SH_{stag}')
            with K.Sk(d, pl_sh, f'SHELL_MOUNTS_{stag}_SK') as s:
                for sx in (-86.0, +86.0):
                    s.circle((sx, 374.0, zm), 2.00)  # Ø4.00 mm exact Ruthex RX-M3x5.7 pilot!
            K.extrude(d, s.feat, f'CUT_SHELL_MOUNTS_{stag}', 14.0, cut=True, mode=K.MID)

        # 10. Scoped side-wall mounting holes: 8x M5 pitch-cup flange bolts per side on PCD 126 (|X|=69..111 only!)
        for sx, stag in ((+1.0, 'L'), (-1.0, 'R')):
            xm = sx * 90.0
            pl_sh2 = K.plane(d, 'X', xm, f'PL_SIDE_HOLES_{stag}')
            with K.Sk(d, pl_sh2, f'SIDE_MOUNT_HOLES_{stag}') as s:
                for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
                    s.circle((xm, py, pz), 2.65)
            K.extrude(d, s.feat, f'CUT_SIDE_HOLES_{stag}', 42.0, cut=True, mode=K.MID)

        # 11. Step mating pattern: 8x M5 bolts + 4x Ø5.0 stainless dowel pin holes matching printed torso_lower_truss +
        #     4x universal RX-M3 lower-bay tray grid holes at (+-48, -46/+22) (96 x 68 mm)
        with K.Sk(d, pl_step, 'STEP_BOLTS_SK') as s:
            for (bx, bz) in ((-64, -69), (+64, -69), (-64, +69), (+64, +69), (-64, 0), (+64, 0), (0, -69), (0, +69)):
                s.circle((float(bx), 360.6, float(bz)), 2.65)
            for (dx, dz) in ((-64, -34), (+64, -34), (-64, +34), (+64, +34)):
                s.circle((float(dx), 360.6, float(dz)), 2.55)
            for mx in (-48.0, +48.0):
                for mz in (-46.0, +22.0):
                    s.circle((mx, 360.6, mz), 2.00)  # Ø4.00 mm exact Ruthex RX-M3x5.7 through 6.0 mm floor!
        K.extrude(d, s.feat, 'CUT_STEP_BOLTS', 32.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    if not fea_clean:
        K.export(sw, d, out_dir / 'torso_upper_core.STEP')
        K.export(sw, d, out_dir / 'torso_upper_core.STL')
    info = dict(part=stem, volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.43e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_jetson_tray(sw, out_dir):
    """Build modular flat zero-support PET-GF15 slide-out Jetson Orin Nano tray (Y=411..421, 144.4x153x10 mm).

    Bolts onto the 4 support-free RX-M3 corbelled ledges at (+-66.5, +-71.0, Y=411.0) inside torso_upper_core:
      - Slides straight out the front (+Z) like a server blade for rapid Pi 5 / Jetson servicing
      - 4x 6.0 mm raised Ø8.0 bosses with Ø3.20 M2.5xL4 brass insert pilots on verified NVIDIA P3768 A04 92x58 mm pattern
      - Large central M.2/airflow cutout + 6.0 mm standoffs clear BOTH the 4.90 mm factory plastic base & bare M.2 slots
      - Rear side-rail umbilical relief scallops (|X|=64..72.5, Z=-67..-55) give extra bend room at the rear tunnels
    """
    import swkit as K
    path = out_dir / 'torso_jetson_tray.SLDPRT'
    d = K.new_part(sw, path)

    # 1. Flat 4.0 mm main bed + continuous left/right mounting rails (Y = 411.0..415.0, prints 100% flat!)
    pl_base = K.plane(d, 'Y', 413.0, 'PL_JBASE')
    with K.Sk(d, pl_base, 'JBASE_CENTER_SK') as s:
        s.poly(_rrect_pts(-56.0, -43.0, 56.0, 39.0, 413.0, r=4.0), closed=True)
    K.extrude(d, s.feat, 'JET_TRAY_BED', 4.0, mode=K.MID)
    with K.Sk(d, pl_base, 'JBASE_RAILS_SK') as s:
        for sx in (-1.0, +1.0):
            x0, x1 = sorted((sx * 54.0, sx * 72.2))
            s.poly(_rrect_pts(x0, -76.5, x1, 76.5, 413.0, r=3.0), closed=True)
    K.extrude(d, s.feat, 'JET_TRAY_RAILS', 4.0, mode=K.MID)

    # 2. Central M.2 / factory-base / airflow cutout + rear umbilical tunnel relief scallops
    with K.Sk(d, pl_base, 'JBASE_CUTS_SK') as s:
        s.poly(_rrect_pts(-37.0, -27.0, 37.0, 14.0, 413.0, r=5.0), closed=True)
        for sx in (-1.0, +1.0):
            x0, x1 = sorted((sx * 64.0, sx * 73.5))
            s.poly(_rrect_pts(x0, -67.0, x1, -55.0, 413.0, r=3.0), closed=True)
    K.extrude(d, s.feat, 'CUT_JET_TRAY_WINDOWS', 12.0, cut=True, mode=K.MID)

    # 3. 4x 6.0 mm raised Ø8.0 Jetson mounting bosses (Y = 415.0..421.0) on verified NVIDIA 92x58 mm pattern
    pl_boss = K.plane(d, 'Y', 418.0, 'PL_JBOSS')
    with K.Sk(d, pl_boss, 'JBOSS_SK') as s:
        for jx in (-46.0, +46.0):
            for jz in (-35.5, +22.5):
                s.circle((jx, 418.0, jz), 4.0)
    K.extrude(d, s.feat, 'JET_TRAY_BOSSES', 6.0, mode=K.MID)

    # 4. Holes: 4x Ø3.40 M3 tray-mount clearances at (+-66.5, +-71.0) + 4x Ø3.20 M2.5xL4 brass insert pilots at (+-46, -35.5/+22.5)
    pl_jh = K.plane(d, 'Y', 417.0, 'PL_JHOLES')
    with K.Sk(d, pl_jh, 'JHOLES_M3_SK') as s:
        for mx in (-66.5, +66.5):
            for mz in (-71.0, +71.0):
                s.circle((mx, 417.0, mz), 1.70)
    K.extrude(d, s.feat, 'CUT_JET_TRAY_M3', 16.0, cut=True, mode=K.MID)
    pl_jm25 = K.plane(d, 'Y', 418.0, 'PL_JHOLES_M25')
    with K.Sk(d, pl_jm25, 'JHOLES_M25_SK') as s:
        for jx in (-46.0, +46.0):
            for jz in (-35.5, +22.5):
                s.circle((jx, 418.0, jz), 1.60)  # Ø3.20 mm pilot for M2.5xL4 (d1=3.5, d2=3.1), 6.0 mm blind Y=415..421
    K.extrude(d, s.feat, 'CUT_JET_TRAY_M25', 6.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_jetson_tray.STEP')
    K.export(sw, d, out_dir / 'torso_jetson_tray.STL')
    info = dict(part='torso_jetson_tray', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.43e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_pi_tray(sw, out_dir):
    """Build modular PET-GF15 Pi 5 + raised USB-CAN lower compute tray (Y=359.6..371.0, 127.5x79x11.4 mm).

    Bolts onto the universal 96x68 mm RX-M3 lower-bay floor grid at (+-48, -46/+22) inside torso_upper_core:
      - 4x 3.0 mm raised Ø7.6 Pi 5 bosses (total 6.0 mm stack) with Ø3.20 M2.5xL4 top-down brass heat-set pilots
      - Open chimney & rear wire-slot cutouts matching STEP_PASSAGES with zero airflow restriction
      - Raised +X USB-CAN cradle wing (X=50.5..74.0, Y=368.0..371.0, Z=-24..+24) leaving 23.0 mm straight USB-A
        plug clearance in front of Pi 5 (X=35.0) while clearing torso_upper_core step ledge and torso_jetson_tray!
    """
    import swkit as K
    path = out_dir / 'torso_pi_tray.SLDPRT'
    d = K.new_part(sw, path)

    # 1. Flat 3.0 mm base plate (Y = 359.6..362.6)
    pl_base = K.plane(d, 'Y', 361.1, 'PL_PBASE')
    with K.Sk(d, pl_base, 'PBASE_SK') as s:
        s.poly(_rrect_pts(-53.5, -51.5, 53.5, 27.5, 361.1, r=4.0), closed=True)
    K.extrude(d, s.feat, 'PI_TRAY_BASE', 3.0, mode=K.MID)

    # 1b. Vertical riser (X=50.5..53.5, Y=362.6..371.0) + raised +X USB-CAN wing (X=50.5..74.0, Y=368.0..371.0, Z=-24..+24)
    #     Leaves 23.0 mm straight USB-A plug room in front of Pi 5 (X=35.0) and clears torso_upper_core cleanly!
    pl_riser = K.plane(d, 'Y', 366.8, 'PL_PRISER')
    with K.Sk(d, pl_riser, 'PRISER_SK') as s:
        s.rect((50.5, 366.8, -24.0), (53.5, 366.8, 24.0))
    K.extrude(d, s.feat, 'PI_TRAY_USB_RISER', 8.4, mode=K.MID)

    pl_wing = K.plane(d, 'Y', 369.5, 'PL_PWING')
    with K.Sk(d, pl_wing, 'PWING_SK') as s:
        s.poly(_rrect_pts(50.5, -24.0, 74.0, 24.0, 369.5, r=3.0), closed=True)
    K.extrude(d, s.feat, 'PI_TRAY_USB_WING', 3.0, mode=K.MID)

    # 2. Cut chimney & rear wire-slot clearances on base + paired USB-CAN zip-tie slots on raised +X wing
    with K.Sk(d, pl_base, 'PBASE_CUTS_SK') as s:
        s.poly(_rrect_pts(-38.0, 17.5, 38.0, 29.0, 361.1, r=3.0), closed=True)
        s.poly(_rrect_pts(-40.0, -53.0, 40.0, -40.5, 361.1, r=3.0), closed=True)
    K.extrude(d, s.feat, 'CUT_PI_TRAY_SLOTS', 10.0, cut=True, mode=K.MID)

    with K.Sk(d, pl_wing, 'PWING_SLOTS_SK') as s:
        for zx in (56.8, 72.2):
            for zz in (-12.0, +12.0):
                s.poly(_rrect_pts(zx - 1.25, zz - 3.0, zx + 1.25, zz + 3.0, 369.5, r=0.8), closed=True)
    K.extrude(d, s.feat, 'CUT_PI_WING_SLOTS', 10.0, cut=True, mode=K.MID)

    # 3. 4x 3.0 mm raised Ø7.6 Pi 5 bosses (Y = 362.6..365.6 -> 6.0 mm total depth for flush RX-M2.5x5.7 inserts!)
    pl_pb = K.plane(d, 'Y', 364.1, 'PL_PBOSS')
    with K.Sk(d, pl_pb, 'PBOSS_SK') as s:
        for px in (-49.0, +9.0):
            for pz in (-37.0, +12.0):
                s.circle((px, 364.1, pz), 3.8)
    K.extrude(d, s.feat, 'PI_TRAY_BOSSES', 3.0, mode=K.MID)

    # 4. Holes: 4x Ø3.40 M3 tray mounts at (+-48, -46/+22) + 4x Ø3.20 M2.5xL4 Pi 5 brass insert pilots
    with K.Sk(d, pl_base, 'PHOLES_SK') as s:
        for mx in (-48.0, +48.0):
            for mz in (-46.0, +22.0):
                s.circle((mx, 361.1, mz), 1.70)
        for px in (-49.0, +9.0):
            for pz in (-37.0, +12.0):
                s.circle((px, 361.1, pz), 1.60)  # Ø3.20 mm pilot for M2.5xL4 (d1=3.5, d2=3.1) through 6.0 mm boss+base!
    K.extrude(d, s.feat, 'CUT_PI_TRAY_HOLES', 16.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_pi_tray.STEP')
    K.export(sw, d, out_dir / 'torso_pi_tray.STL')
    info = dict(part='torso_pi_tray', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.43e-3, bbox=K.bbox(d))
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

    # 6. Upper-Body Power Board rev B6.1 standoff rails BEHIND PCB (X = +-46.0 +- 4.5 -> +-41.5..+-50.5, Z = +45.5..+51.5)
    #    3.5 mm M3 standoffs span Z = 51.5..55.0 so B6_Z_BACK stays 55.0 while clearing 2.5 mm THT leads by >= 1.0 mm!
    #    Exact PCB hole centers: X = +-46.0, Y_torso = 175.0 / 266.0 / 337.0 (Y_fp = 174 / 265 / 336).
    #    (Already-printed Rev 4 torso_lower_truss at Z=49..55 uses torso_b5_adapter to mount the same 6 holes.)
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
    """Build 1-piece PET-GF15 scalloped 7-rib pitch motor mount cup (X = +-(100.0 .. 131.5), Ø140 x 31.5 mm).

    North Star v10 aerospace polish:
      - Base flange (|X|=100..108, Ø140 OD): seats flush in torso_upper_core Ø140.5 shear pocket, 8x M5 on PCD 126,
        plus rounded rear umbilical pass-through slot (Y=416..434, Z=-64.5..-55.0) in the 53 mm bolt-free gap
      - Reinforced barrel (|X|=108..127.5, Ø111.6 OD -> r=55.8 mm, 1.90 mm min wall over all 8 RS03 lugs, R2.0 root fillet)
      - Twin top/bottom precision indexing keys (|X|=115..124, r=57.3 mm at 0/180 deg solid ribs) locking the 2-piece split
        pitch collar both rotationally and axially with zero play
      - Strengthened front stator flange (|X|=127.5..131.5, Ø111.6 OD, Ø74.0 ID): 1.1 mm shallow counterbores for
        flush wafer-head M4x10 bolts (<=1.10 mm head -> 7.10 mm engagement in 7.92 mm RS03 threads, 1.00 mm nom / 0.40 mm worst-case drum gap)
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

    # 2. Reinforced barrel + front flange solid cylinder (|X| = 104.0..131.5, r = 55.8 mm -> 1.90 mm min wall over lugs!)
    barrel_r = 55.8
    x_bar = side * ((104.0 + D.PITCH_RING_X1) / 2.0)
    L_bar = D.PITCH_RING_X1 - 104.0  # 27.5 mm
    pl_bar = K.plane(d, 'X', x_bar, 'PL_BARREL')
    with K.Sk(d, pl_bar, 'BARREL_SK') as s:
        s.circle((x_bar, D.PITCH_Y, D.PITCH_Z), barrel_r)
    K.extrude(d, s.feat, 'BARREL_SOLID', L_bar, mode=K.MID)

    # 2b. R1.5 root fillet where outer barrel (r=55.8) meets base flange (|X|=108.0 -> 0.60 mm clean land to Ø10.2 M5 cbore!)
    e_root = K.edges_where(d, lambda p: abs(abs(p[0]) - D.X_SIDE) < 0.3 and abs(math.hypot(p[1] - D.PITCH_Y, p[2] - D.PITCH_Z) - barrel_r) < 0.8)
    if e_root:
        K.fillet(d, e_root, [1.5], 'FIL_BARREL_ROOT')

    # 2c. Twin precision top/bottom indexing keys (|X|=115..124, 5 mm wide in Z, proud to r=57.3 on thick 0/180 deg ribs)
    #     Locks the 2-piece split shell_pitch_collar axially and rotationally with zero play or drum rub!
    x_key = side * 119.5
    pl_key = K.plane(d, 'X', x_key, 'PL_COLLAR_KEYS')
    with K.Sk(d, pl_key, 'COLLAR_KEYS_SK') as s:
        s.rect((x_key, D.PITCH_Y + 53.0, -2.5), (x_key, D.PITCH_Y + 57.3, 2.5))
        s.rect((x_key, D.PITCH_Y - 57.3, -2.5), (x_key, D.PITCH_Y - 53.0, 2.5))
    K.extrude(d, s.feat, 'COLLAR_INDEX_KEYS', 9.0, mode=K.MID)

    # 3. Cut central Ø74.0 output rotor bore all the way through (|X| = 100..131.5)
    with K.Sk(d, pl_bar, 'ROTOR_BORE_SK') as s:
        s.circle((x_bar, D.PITCH_Y, D.PITCH_Z), D.PITCH_RING_ID / 2.0)  # r = 37.0 (clears Ø70 rotor by 2 mm)
    K.extrude(d, s.feat, 'CUT_ROTOR_BORE', 60.0, cut=True, mode=K.MID)

    # 4. Cut inboard motor cavity (|X| = 100.0 .. 127.5, depth 27.5 mm -> leaves 4.0 mm solid front stator flange at 127.5..131.5!)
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

    with K.Sk(d, pl_cav, 'CAV_BOSS_SK') as s:
        s.circle((x_cav, D.PITCH_Y, D.PITCH_Z + 15.0), 37.2)
    K.extrude(d, s.feat, 'CUT_CAV_BOSS', L_cav, cut=True, mode=K.MID)

    # 4b. Matching rounded rear umbilical pass-through slot through BASE_FLANGE (Y=414..436, Z=-66.5..-56.0, |X|=99.8..108.2)
    #     Aligns 0.00 mm flush with torso_upper_core CUT_UMBILICAL_L/R, strictly inside BASE_FLANGE (zero barrel nick)!
    with K.Sk(d, pl_bf, 'CUP_UMBILICAL_SK') as s:
        s.poly(_rstadium_yz(414.0, -66.5, 436.0, -56.0, x_bf, r=4.0), closed=True)
    K.extrude(d, s.feat, 'CUT_CUP_UMBILICAL', 8.4, cut=True, mode=K.MID)

    # 5. Cut bolt holes:
    #    - 8x M4 RS03 front stator bolts (PCD 98 at 22.5+45k) through front flange
    #    - 7x M4 axial compression through-bolts in the 7 solid barrel ribs (PCD 102 at VALLEY_ANGLES_7)
    #    - 8x M5 base-flange bolts (PCD 126 at D.PITCH_CUP_BOLT_ANGLES) matching torso_upper_core
    with K.Sk(d, pl_bar, 'CUP_HOLES_SK') as s:
        for (py, pz) in _pts_circle(D.PITCH_Y, D.PITCH_Z, 49.0, n=8, deg0=22.5):
            s.circle((x_bar, py, pz), 2.15)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.PITCH_STANDOFF_PCD / 2.0, VALLEY_ANGLES_7):
            s.circle((x_bar, py, pz), 2.15)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
            s.circle((x_bar, py, pz), 2.65)
    K.extrude(d, s.feat, 'CUT_CUP_HOLES', 60.0, cut=True, mode=K.MID)

    # 5b. Flush counterbores:
    #     - 8x M4 RS03 stator + 7x M4 compression bolts: Ø8.4 x 1.1 mm shallow counterbore (|X|=130.4..131.5)
    #       for ultra-low-head M4x10 wafer-head bolts (<=1.1 mm head, e.g. NBK SSTS-M4-10 -> 7.1 mm engagement in 7.92 mm RS03 threads)
    #     - 8x M5 base-flange bolts: Ø10.2 x 3.2 mm flush counterbore at |X|=104.8..108.0
    x_cb_f = side * (D.PITCH_RING_X1 - 0.55)
    pl_cbf = K.plane(d, 'X', x_cb_f, 'PL_CB_FRONT')
    with K.Sk(d, pl_cbf, 'CB_FRONT_SK') as s:
        for (py, pz) in _pts_circle(D.PITCH_Y, D.PITCH_Z, 49.0, n=8, deg0=22.5):
            s.circle((x_cb_f, py, pz), 4.2)
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, D.PITCH_STANDOFF_PCD / 2.0, VALLEY_ANGLES_7):
            s.circle((x_cb_f, py, pz), 4.2)
    K.extrude(d, s.feat, 'CUT_CB_FRONT', 1.1, cut=True, mode=K.MID)

    x_cb_b = side * (D.X_SIDE - 1.6)
    pl_cbb = K.plane(d, 'X', x_cb_b, 'PL_CB_BASE')
    with K.Sk(d, pl_cbb, 'CB_BASE_SK') as s:
        for (py, pz) in _pts_angles(D.PITCH_Y, D.PITCH_Z, 63.0, D.PITCH_CUP_BOLT_ANGLES):
            s.circle((x_cb_b, py, pz), 5.1)
    K.extrude(d, s.feat, 'CUT_CB_BASE', 3.2, cut=True, mode=K.MID)

    # 5c. Crisp 1.0 mm outer edge fillet on outboard barrel rim (|X|=131.5, r=55.8) for aerospace finish
    e_tip = K.edges_where(d, lambda p: abs(abs(p[0]) - D.PITCH_RING_X1) < 0.3 and abs(math.hypot(p[1] - D.PITCH_Y, p[2] - D.PITCH_Z) - barrel_r) < 0.8)
    if e_tip:
        K.fillet(d, e_tip, [1.0], 'FIL_BARREL_TIP')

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

    Seats between RS03 front output rotor (X=130.0) and PR #109 shoulder_roll_drum PAD_X (X=132.5) to maintain
    the 1.00 mm nominal / 0.40 mm worst-case stall gap to torso_pitch_cup (X=127.5..131.5).
      - 6x M4 clearance holes (Ø4.3) on PCD 30.36 at PAD_HOLES [-134 + 60k] deg
      - 3x Ø4.02 close-fit dowel bores on r=15.18 at PAD_PIN_ANGLES [-104, +16, +136] deg (Ø4x16 ISO 2338)
      - Ø22.0 central ID clears RS03 center recess (r<=8) and PR #109 PAD Ø21.5 bore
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
    """Build 1-piece PET-GF15 180 mm tall Stage 1 bench pedestal (North Star v10: Y=-65..+115, zero flat overhangs).

    Aerospace & DFM upgrades:
      - 45-deg self-supporting outer top-flange flare (120 -> 130 mm, Y=100..105) + 45-deg inner corbel
        (106 -> 80 mm window, Y=92..105): prints completely support-free AND provides 16+ mm solid PET-GF15
        at all 4 (+-50, +-50) truss-mount corners!
      - 4x Ø7.30 x 12.1 mm blind M6xL10 brass heat-set insert bores at (+-50, +-50) (Y=102.9..115.0):
        drop 4x M6x20 SHCS straight down through already-printed torso_lower_truss with zero nut interference!
      - Rounded baseplate (190x190 R10 corners, 4x Ø8.6 M8 bench anchors at +-78), rounded column corners (R5),
        45-deg peaked side/rear windows, solid front E-stop/Reset wall (5.0 mm clamp thickness) with IEC 22 mm
        anti-rotation keyway notch + internal safety-harness zip-tie strain-relief slots.
    """
    import swkit as K
    path = out_dir / 'torso_bench_pedestal.SLDPRT'
    d = K.new_part(sw, path)
    y_bot = D.Y_BASE - D.PEDESTAL_H  # -65.0

    # 1. 8 mm rounded base flange (190 x 190, R10 corners, Y=-65..-57)
    pl_bf = K.plane(d, 'Y', y_bot + 4.0, 'PL_BF')
    with K.Sk(d, pl_bf, 'BF_SK') as s:
        s.poly(_rrect_pts(-95.0, -95.0, 95.0, 95.0, y_bot + 4.0, r=10.0), closed=True)
    K.extrude(d, s.feat, 'BASE_FLANGE', 8.0, mode=K.MID)

    # 2. Outer column + 45-deg self-supporting outer top flare (Y=-58..101: 120x120 R5; Y=100..105: 120->130; Y=104.5..115: 130x130 R6)
    pl_col = K.plane(d, 'Y', 21.5, 'PL_COL')
    with K.Sk(d, pl_col, 'COL_OUT_SK') as s:
        s.poly(_rrect_pts(-60.0, -60.0, 60.0, 60.0, 21.5, r=5.0), closed=True)
    K.extrude(d, s.feat, 'PED_COLUMN_SOLID', 159.0, mode=K.MID)

    # 2-station ruled 45-deg outer flare (Y=100..105: 120->130 mm)
    pl_fl0 = K.plane(d, 'Y', 100.0, 'PL_FLARE_0')
    pl_fl1 = K.plane(d, 'Y', 105.0, 'PL_FLARE_1')
    with K.Sk(d, pl_fl0, 'SK_FLARE_0') as s0:
        s0.poly(_rrect_pts(-60.0, -60.0, 60.0, 60.0, 100.0, r=5.0), closed=True)
    with K.Sk(d, pl_fl1, 'SK_FLARE_1') as s1:
        s1.poly(_rrect_pts(-65.0, -65.0, 65.0, 65.0, 105.0, r=6.0), closed=True)
    K.loft(d, [s0.feat, s1.feat], 'TOP_FLANGE_FLARE', at=[(60.0, 100.0, 0.0), (65.0, 105.0, 0.0)])

    # 10 mm solid top flange cap (Y=104.5..115.0, 130x130 R6)
    pl_tf = K.plane(d, 'Y', 109.75, 'PL_TF')
    with K.Sk(d, pl_tf, 'TF_OUT_SK') as s:
        s.poly(_rrect_pts(-65.0, -65.0, 65.0, 65.0, 109.75, r=6.0), closed=True)
    K.extrude(d, s.feat, 'TOP_FLANGE', 10.5, mode=K.MID)

    # 3. Hollow inner cavity with 45-deg self-supporting corbel (Y=-58..93: +-53; Y=92..105: +-53 -> +-40; Y=104..117: +-40!)
    #    Eliminates 13 mm flat overhang AND creates 16.0 mm solid corner thickness under all 4 (+-50, +-50) M6 inserts!
    pl_cav = K.plane(d, 'Y', 17.5, 'PL_CAV_LO')
    with K.Sk(d, pl_cav, 'CAV_LO_SK') as s:
        s.poly(_rrect_pts(-53.0, -53.0, 53.0, 53.0, 17.5, r=4.0), closed=True)
    K.extrude(d, s.feat, 'CUT_PED_CAVITY_LO', 151.0, cut=True, mode=K.MID)

    pl_cb0 = K.plane(d, 'Y', 92.0, 'PL_CORB_0')
    pl_cb1 = K.plane(d, 'Y', 105.0, 'PL_CORB_1')
    with K.Sk(d, pl_cb0, 'SK_CORB_0') as c0:
        c0.poly(_rrect_pts(-53.0, -53.0, 53.0, 53.0, 92.0, r=4.0), closed=True)
    with K.Sk(d, pl_cb1, 'SK_CORB_1') as c1:
        c1.poly(_rrect_pts(-40.0, -40.0, 40.0, 40.0, 105.0, r=5.0), closed=True)
    _loft_cut_frame(d, [c0.feat, c1.feat], 'CUT_PED_CORBEL_45')

    pl_tw = K.plane(d, 'Y', 110.5, 'PL_TOP_WIN')
    with K.Sk(d, pl_tw, 'TOP_WIN_SK') as s:
        s.poly(_rrect_pts(-40.0, -40.0, 40.0, 40.0, 110.5, r=5.0), closed=True)
    K.extrude(d, s.feat, 'CUT_TOP_WINDOW', 13.0, cut=True, mode=K.MID)

    # Central Ø80 vertical wire/vent bore through base flange
    with K.Sk(d, pl_bf, 'CENTER_VENT_SK') as s:
        s.circle((0.0, y_bot + 4.0, 0.0), 40.0)
    K.extrude(d, s.feat, 'CUT_CENTER_VENT', 20.0, cut=True, mode=K.MID)

    # 4. 45-degree peaked self-supporting side lightening windows (+-X) and Rear (-Z) access window (front +Z stays SOLID!)
    pl_x0 = K.plane(d, 'X', 0.0, 'PL_X0')
    with K.Sk(d, pl_x0, 'WIN_X_SK') as s:
        s.poly([(0.0, -42.0, -34.0), (0.0, 56.0, -34.0), (0.0, 90.0, 0.0), (0.0, 56.0, 34.0), (0.0, -42.0, 34.0)], closed=True)
    K.extrude(d, s.feat, 'CUT_WIN_X', 150.0, cut=True, mode=K.MID)

    pl_zr = K.plane(d, 'Z', -55.0, 'PL_Z_REAR_WIN')
    with K.Sk(d, pl_zr, 'WIN_Z_REAR_SK') as s:
        s.poly([(-34.0, -42.0, -55.0), (-34.0, 56.0, -55.0), (0.0, 90.0, -55.0), (34.0, 56.0, -55.0), (34.0, -42.0, -55.0)], closed=True)
    K.extrude(d, s.feat, 'CUT_WIN_Z_REAR', 20.0, cut=True, mode=K.MID)

    # 5. Front (+Z) E-stop & Reset control wall: 5.0 mm clamp recess (Z=52..55), Ø22.5 E-stop w/ IEC 3.2x1.8 anti-rotation notch,
    #    Ø16.3 Reset bore, and 2x lower internal harness strain-relief zip-tie slots
    pl_frec = K.plane(d, 'Z', 53.5, 'PL_PED_ESTOP_REC')
    with K.Sk(d, pl_frec, 'PED_ESTOP_REC_SK') as s:
        s.poly(_rrect_xy(-46.0, -14.0, 46.0, 58.0, 53.5, r=4.0), closed=True)
    K.extrude(d, s.feat, 'CUT_PED_ESTOP_RECESS', 3.2, cut=True, mode=K.MID)

    pl_f = K.plane(d, 'Z', 57.5, 'PL_PED_ESTOP')
    ex, ey = D.ESTOP_CENTER_XY
    rx, ry = D.RESET_CENTER_XY
    with K.Sk(d, pl_f, 'PED_ESTOP_HOLES_SK') as s:
        s.circle((ex, ey, 57.5), 11.25)  # Ø22.5 HB2-BS545 E-stop
        s.circle((rx, ry, 57.5), 8.15)   # Ø16.3 16 mm Reset
    K.extrude(d, s.feat, 'CUT_PED_ESTOP_HOLES', 14.0, cut=True, mode=K.MID)

    # Standard IEC 60947-5-1 22 mm anti-rotation keyway notch at 12 o'clock (3.2 mm wide x 1.8 mm proud above r=11.25)
    with K.Sk(d, pl_f, 'PED_ESTOP_KEY_SK') as s:
        s.rect((ex - 1.6, ey + 9.5, 57.5), (ex + 1.6, ey + 13.05, 57.5))
    K.extrude(d, s.feat, 'CUT_PED_ESTOP_KEY', 14.0, cut=True, mode=K.MID)

    # 6. 4x Ø8.6 mm M8 bench anchor holes at (+-78, +-78) (mandatory bench bolt-down for powered testing!)
    with K.Sk(d, pl_bf, 'BF_HOLES') as s:
        for sx in (-78.0, +78.0):
            for sz in (-78.0, +78.0):
                s.circle((sx, y_bot + 4.0, sz), 4.3)
    K.extrude(d, s.feat, 'CUT_BF_HOLES', 20.0, cut=True, mode=K.MID)

    # 7. 4x Ø7.30 x 12.1 mm blind M6xL10 brass heat-set insert bores at (+-50, +-50) (Y=102.9..115.0)
    #    Drop 4x M6x20 SHCS straight down through already-printed torso_lower_truss -> 10 mm engagement, zero nut clash!
    pl_m6 = K.plane(d, 'Y', 109.0, 'PL_TF_M6_INS')
    with K.Sk(d, pl_m6, 'TF_M6_INS_SK') as s:
        for sx in (-50.0, +50.0):
            for sz in (-50.0, +50.0):
                s.circle((sx, 109.0, sz), 3.65)  # Ø7.30 mm pilot for M6xL10 (d1=8.0, d2=7.1), 12.1 mm blind!
    K.extrude(d, s.feat, 'CUT_TF_M6_INSERTS', 12.2, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_bench_pedestal.STEP')
    K.export(sw, d, out_dir / 'torso_bench_pedestal.STL')
    info = dict(part='torso_bench_pedestal', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.25e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_b5_adapter(sw, out_dir):
    """Build 1-piece PET-GF15 Power Board rev B5 mounting adapter frame (102 x 172 x 8.0 mm, Z = +55.0..+63.0).

    Bridges already-printed torso_lower_truss B5 rails (X=+-45.5, Y=180/260/336, Z=+55.0) to the exact
    KiCad power_board_revb.kicad_pcb hole pattern (X=+-46.0, Y=175/266/337) with zero reprint of torso_lower_truss:
      - 4.5 mm flat base window frame (Z=55.0..59.5, X=+-51, Y=170..342, widened heatsink window X=+-38.5, Y=178..334
        giving full 20 mm clear air keep-out at both ends of the 120 mm B5 fins!)
      - 4x 5.5 mm local rear mounting pads (Z=55.0..60.5) with 5.0 mm blind Ø2.80 M3 bores at (+-45.5, 180/260) ->
        +1.0 mm tip clearance for M3x10 bolts entered from behind Z=49 truss rails (+2.5 mm behind PCB Z=63.0!)
      - 6x Ø8.2 x 3.5 mm raised standoff bosses (Z=59.5..63.0 -> +1.0 mm margin over 2.5 mm max rear THT pins!)
        at exact KiCad coordinates (+-46.0, 175/266/337) with Ø4.20 mm M3xL6 brass heat-set insert bores!
    """
    import swkit as K
    path = out_dir / 'torso_b5_adapter.SLDPRT'
    d = K.new_part(sw, path)

    # 1. 4.5 mm flat open window frame (Z = 55.0..59.5, widened Y=178..334 for full 20 mm B5 fin keep-out!)
    pl_fr = K.plane(d, 'Z', 57.25, 'PL_B5_ADP_FR')
    with K.Sk(d, pl_fr, 'B5_ADP_FR_SK') as s:
        s.poly(_rrect_xy(-51.0, 170.0, 51.0, 342.0, 57.25, r=4.0), closed=True)
        s.poly(_rrect_xy(-38.5, 178.0, 38.5, 334.0, 57.25, r=5.0), closed=True)
    K.extrude(d, s.feat, 'B5_ADAPTER_FRAME', 4.5, mode=K.MID)

    # 1b. 4x local 1.0 mm rear M3 pad bosses (Z = 59.5..60.5 -> 5.5 mm solid depth for 5.0 mm blind M3x10 holes!)
    pl_rp = K.plane(d, 'Z', 60.0, 'PL_B5_REAR_PADS')
    with K.Sk(d, pl_rp, 'B5_REAR_PADS_SK') as s:
        for tx in (-45.5, 45.5):
            for ty in (180.0, 260.0):
                s.circle((tx, ty, 60.0), 3.0)
    K.extrude(d, s.feat, 'B5_REAR_M3_PADS', 1.0, mode=K.MID)

    # 2. 6x Ø8.2 x 3.5 mm raised PCB standoff bosses at exact KiCad coordinates (+-46.0, 175/266/337, Z=59.5..63.0)
    #    Provides 3.5 mm rear THT pin air gap (+1.0 mm over 2.5 mm max THT) + 1.60 mm radial wall around M3xL6 (d1=5.0)!
    kicad_pts = [(-46.0, 175.0), (46.0, 175.0), (-46.0, 266.0), (46.0, 266.0), (-46.0, 337.0), (46.0, 337.0)]
    pl_bs = K.plane(d, 'Z', 61.0, 'PL_B5_BOSSES')
    with K.Sk(d, pl_bs, 'B5_BOSSES_SK') as s:
        for bx, by in kicad_pts:
            s.circle((bx, by, 61.0), 4.1)  # Ø8.2 mm boss (1.60 mm radial wall = 4 perimeters around d1=5.0 mm M3xL6!)
    K.extrude(d, s.feat, 'B5_KICAD_BOSSES', 4.0, mode=K.MID)

    # 3. 6x Ø4.20 mm M3xL6 brass heat-set insert bores through Z=55.0..63.0 at exact KiCad holes
    pl_ki = K.plane(d, 'Z', 59.0, 'PL_B5_KICAD_INS')
    with K.Sk(d, pl_ki, 'B5_KICAD_INS_SK') as s:
        for bx, by in kicad_pts:
            s.circle((bx, by, 59.0), 2.10)  # Ø4.20 mm pilot for M3xL6 (d1=5.0, d2=4.2)!
    K.extrude(d, s.feat, 'CUT_B5_KICAD_INSERTS', 18.0, cut=True, mode=K.MID)

    # 4. 4x Ø2.80 mm rear-bolted M3x10 blind mounting holes (Z=55.0..60.0 -> 5.0 mm deep, +1.0 mm tip clearance!)
    pl_tr = K.plane(d, 'Z', 57.5, 'PL_B5_TRUSS_M3')
    with K.Sk(d, pl_tr, 'B5_TRUSS_M3_SK') as s:
        for tx in (-45.5, 45.5):
            for ty in (180.0, 260.0):
                s.circle((tx, ty, 57.5), 1.40)  # Ø2.80 mm self-threading / M3 tap pilot
    K.extrude(d, s.feat, 'CUT_B5_TRUSS_HOLES', 5.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_b5_adapter.STEP')
    K.export(sw, d, out_dir / 'torso_b5_adapter.STL')
    info = dict(part='torso_b5_adapter', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.43e-3, bbox=K.bbox(d))
    K.close(sw, d)
    return path, info


def build_imu_adapter(sw, out_dir):
    """Build flat 54 x 14 x 2.6 mm PET-GF15 roof IMU adapter (X=+-27, Y=495.0..497.6, Z=34.5..48.5).

    Bolts into the 2x M3 roof accessory inserts at (+-22.0, 41.5) on already-printing torso_upper_core
    (completely outboard of the 25.4 mm wide GY-BNO085 PCB and +0.5 mm clear of NECK_BOSS R2.0 root fillet),
    providing 2x Ø3.20 mm bores at (+-9.65, 41.5) (19.3 mm C-C) for flush M2.5xL2.5 brass heat-set inserts!
    """
    import swkit as K
    path = out_dir / 'torso_imu_adapter.SLDPRT'
    d = K.new_part(sw, path)
    ix, iz = D.BNO085_CENTER_XZ  # (0.0, 41.5)
    ym = 496.3  # Y = 495.0..497.6 (2.6 mm thick -> fits M2.5xL2.5 flush, +7.95 mm clear under yoke!)

    pl = K.plane(d, 'Y', ym, 'PL_IMU_ADP')
    with K.Sk(d, pl, 'IMU_ADP_SK') as s:
        s.poly(_rrect_pts(ix - 27.0, iz - 7.0, ix + 27.0, iz + 7.0, ym, r=3.0), closed=True)
    K.extrude(d, s.feat, 'IMU_ADAPTER_PLATE', 2.6, mode=K.MID)

    with K.Sk(d, pl, 'IMU_ADP_HOLES_SK') as s:
        for dx in (-22.0, +22.0):
            s.circle((ix + dx, ym, iz), 1.70)  # Ø3.40 mm M3 clearance into roof accessory inserts
        for dx in (-9.65, +9.65):
            s.circle((ix + dx, ym, iz), 1.60)  # Ø3.20 mm pilot for M2.5xL2.5 brass inserts (19.3 mm C-C)
    K.extrude(d, s.feat, 'CUT_IMU_ADP_HOLES', 10.0, cut=True, mode=K.MID)

    K.single_body(d)
    K.save(d)
    K.export(sw, d, out_dir / 'torso_imu_adapter.STEP')
    K.export(sw, d, out_dir / 'torso_imu_adapter.STL')
    info = dict(part='torso_imu_adapter', volume_mm3=K.volume(d), mass_g=K.volume(d) * 1.43e-3, bbox=K.bbox(d))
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
    ap.add_argument('--mode', choices=('build', 'spacer', 'upper_only', 'pi_tray_only', 'inserts_update', 'p1_release', 'p2_parts', 'core_and_cups', 'ped_and_b5', 'upper_fix', 'cups_only', 'cup_fix', 'fea', 'fea_fast', 'quick_fea', 'sheets', 'all'), default='all')
    ap.add_argument('--include-truss', action='store_true', help='Also rebuild already-printed torso_lower_truss (omitted by default to avoid overwriting printed geometry)')
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    D.verify()

    if args.mode in ('build', 'spacer', 'upper_only', 'pi_tray_only', 'inserts_update', 'p1_release', 'p2_parts', 'core_and_cups', 'ped_and_b5', 'upper_fix', 'cups_only', 'cup_fix', 'fea', 'fea_fast', 'quick_fea', 'all'):
        import swkit as K
        with K.job(visible=True, log_to=OUT_DIR) as j:
            sw = j.sw
            summary = []
            if args.mode in ('build', 'quick_fea', 'all'):
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                p_uc, i_uc = build_upper_core(sw, OUT_DIR); summary.append(i_uc)
                p_jt, i_jt = build_jetson_tray(sw, OUT_DIR); summary.append(i_jt)
                p_pt, i_pt = build_pi_tray(sw, OUT_DIR); summary.append(i_pt)
                stems = [
                    'torso_upper_core', 'torso_jetson_tray', 'torso_pi_tray',
                    'torso_pitch_cup_left', 'torso_pitch_cup_right', 'torso_rotor_spacer',
                    'torso_hs50_plate', 'torso_bench_pedestal', 'torso_b5_adapter', 'torso_imu_adapter',
                ]
                if args.include_truss:
                    p_lt, i_lt = build_lower_truss(sw, OUT_DIR); summary.append(i_lt)
                    stems.append('torso_lower_truss')
                p_cl, i_cl = build_pitch_cup(sw, +1, OUT_DIR); summary.append(i_cl)
                p_cr, i_cr = build_pitch_cup(sw, -1, OUT_DIR); summary.append(i_cr)
                p_sp, i_sp = build_rotor_spacer(sw, OUT_DIR); summary.append(i_sp)
                p_hs, i_hs = build_hs50_plate(sw, OUT_DIR); summary.append(i_hs)
                p_pd, i_pd = build_bench_pedestal(sw, OUT_DIR); summary.append(i_pd)
                p_b5, i_b5 = build_b5_adapter(sw, OUT_DIR); summary.append(i_b5)
                p_im, i_im = build_imu_adapter(sw, OUT_DIR); summary.append(i_im)
                for stem in stems:
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')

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

            elif args.mode == 'ped_and_b5':
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                p_pd, i_pd = build_bench_pedestal(sw, OUT_DIR)
                p_b5, i_b5 = build_b5_adapter(sw, OUT_DIR)
                for stem in ('torso_bench_pedestal', 'torso_b5_adapter'):
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')
                print('PEDESTAL + B5 ADAPTER COMPLETE:', json.dumps([i_pd, i_b5]))

            elif args.mode == 'p1_release':
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                p_uc, i_uc = build_upper_core(sw, OUT_DIR)
                p_jt, i_jt = build_jetson_tray(sw, OUT_DIR)
                p_pt, i_pt = build_pi_tray(sw, OUT_DIR)
                p_cl, i_cl = build_pitch_cup(sw, +1, OUT_DIR)
                p_cr, i_cr = build_pitch_cup(sw, -1, OUT_DIR)
                for stem in ('torso_upper_core', 'torso_jetson_tray', 'torso_pi_tray', 'torso_pitch_cup_left', 'torso_pitch_cup_right'):
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')
                fea_tmp = Path(tempfile.mkdtemp(prefix='roark_feabld_'))
                try:
                    p_uc_f, _ = build_upper_core(sw, fea_tmp, fea_clean=True)
                    p_lt_f, _ = build_lower_truss(sw, fea_tmp, fea_clean=True)
                    p_fea, i_fea = build_fea_assembly(sw, OUT_DIR, [
                        (p_uc_f, 1), (p_lt_f, 1), (p_cl, 1), (p_cr, 1),
                    ])
                finally:
                    shutil.rmtree(fea_tmp, ignore_errors=True)
                fea_res = run_fea(j, p_fea, OUT_DIR, sizes=(10.0, 7.0))
                print('P1 RELEASE COMPLETE:', json.dumps([i_uc, i_jt, i_pt, i_cl, i_cr, i_fea]))
                print('P1 FEA SUMMARY:', json.dumps(fea_res))

            elif args.mode == 'p2_parts':
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                p_b5, i_b5 = build_b5_adapter(sw, OUT_DIR)
                p_sp, i_sp = build_rotor_spacer(sw, OUT_DIR)
                for stem in ('torso_b5_adapter', 'torso_rotor_spacer'):
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')
                print('P2 TORSO PARTS COMPLETE:', json.dumps([i_b5, i_sp]))

            elif args.mode == 'core_and_cups':
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                p_uc, i_uc = build_upper_core(sw, OUT_DIR)
                p_cl, i_cl = build_pitch_cup(sw, +1, OUT_DIR)
                p_cr, i_cr = build_pitch_cup(sw, -1, OUT_DIR)
                for stem in ('torso_upper_core', 'torso_pitch_cup_left', 'torso_pitch_cup_right'):
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')
                print('CORE + CUPS POLISH COMPLETE:', json.dumps([i_uc, i_cl, i_cr]))

            elif args.mode == 'inserts_update':
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                built = [
                    build_jetson_tray(sw, OUT_DIR),
                    build_pi_tray(sw, OUT_DIR),
                    build_bench_pedestal(sw, OUT_DIR),
                    build_b5_adapter(sw, OUT_DIR),
                    build_imu_adapter(sw, OUT_DIR),
                ]
                for stem in ('torso_jetson_tray', 'torso_pi_tray', 'torso_bench_pedestal', 'torso_b5_adapter', 'torso_imu_adapter'):
                    shutil.copy2(OUT_DIR / f'{stem}.SLDPRT', torso_dir / f'{stem}.SLDPRT')
                    shutil.copy2(OUT_DIR / f'{stem}.STEP', exp_dir / f'{stem}.STEP')
                    shutil.copy2(OUT_DIR / f'{stem}.STL', exp_dir / f'{stem}.STL')
                print('INSERTS STANDARDIZATION UPDATE COMPLETE:', json.dumps([info for _, info in built]))

            elif args.mode == 'pi_tray_only':
                p_pt, i_pt = build_pi_tray(sw, OUT_DIR)
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                shutil.copy2(p_pt, torso_dir / 'torso_pi_tray.SLDPRT')
                shutil.copy2(OUT_DIR / 'torso_pi_tray.STEP', exp_dir / 'torso_pi_tray.STEP')
                shutil.copy2(OUT_DIR / 'torso_pi_tray.STL', exp_dir / 'torso_pi_tray.STL')
                print('PI TRAY UPDATE COMPLETE:', json.dumps(i_pt))

            elif args.mode == 'upper_only':
                p_uc, i_uc = build_upper_core(sw, OUT_DIR)
                torso_dir = REPO / 'cad' / 'torso'
                exp_dir = REPO / 'cad' / 'exports' / 'torso'
                shutil.copy2(p_uc, torso_dir / 'torso_upper_core.SLDPRT')
                shutil.copy2(OUT_DIR / 'torso_upper_core.STEP', exp_dir / 'torso_upper_core.STEP')
                shutil.copy2(OUT_DIR / 'torso_upper_core.STL', exp_dir / 'torso_upper_core.STL')
                print('UPPER CORE POLISH COMPLETE:', json.dumps(i_uc))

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

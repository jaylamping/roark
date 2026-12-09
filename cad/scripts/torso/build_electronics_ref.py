"""Build true-to-mm SolidWorks reference CAD models (.SLDPRT / .STEP / .STL) for all Stage 1 torso
electronics, sensors, fans, and safety switches in the global torso coordinate frame (mm, +X left, +Y up, +Z forward),
plus run an automated 3D interference/clearance audit and render a populated full-torso 8-view sheet.

Outputs (cad/_wip/torso_frame/electronics/):
  - ref_pi5_nvme          Raspberry Pi 5 + Active Cooler + M.2 HAT+ NVMe (85 x 56 x 34 mm)
  - ref_jetson_orin_nano  Jetson Orin Nano 8 GB Dev Kit (103 x 90.5 x 45 mm, front +Z I/O)
  - ref_estop_hb2_bs545   HB2-BS545 (Amazon B08ZKDLK9L) 22 mm E-stop (Ø40 mushroom + 39x29x48 behind-panel body)
  - ref_reset_btn_16mm    16 mm momentary Reset pushbutton
  - ref_bno085_imu        GY-BNO085 IMU breakout (25.5 x 20.4 x 5 mm)
  - ref_fans_40mm         2x 40 x 40 x 10 mm roof exhaust fans
  - ref_hs50_pair         2x Arcol HS50 20R brake resistors + 2x Airpax 67L085 thermostats
  - ref_usb_can_buck5v    2x isolated USB-CAN adapters (30x60x12) + 12->5 V 6 A Pi buck (45x30x18)
  - ref_b5_pdu_buck12     Power Board rev B5 (100x170x1.6) + Option D heatsink + buck12 (60x85x20)

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/torso/build_electronics_ref.py
"""
import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks')))

import dims as D

FRAME_DIR = REPO / 'cad' / '_wip' / 'torso_frame'
ELEC_DIR = FRAME_DIR / 'electronics'


def _save_part(sw, d, stem):
    import swkit as K
    K.save(d)
    K.export(sw, d, ELEC_DIR / f'{stem}.STEP')
    K.export(sw, d, ELEC_DIR / f'{stem}.STL')
    info = dict(part=stem, bbox=K.bbox(d), bodies=len(K.solid_bodies(d)))
    K.close(sw, d)
    return info


def build_pi5(sw):
    """Raspberry Pi 5 + Active Cooler + M.2 HAT+ NVMe on 3 mm bosses (Y=362.6..396.6, X=-52.5..+32.5, Z=-40.5..+15.5)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_pi5_nvme.SLDPRT')
    pl = K.plane(d, 'Y', 363.4, 'PL_PCB')
    with K.Sk(d, pl, 'PCB_SK') as s:
        s.rect((-52.5, 363.4, -40.5), (32.5, 363.4, 15.5))
    K.extrude(d, s.feat, 'PI5_PCB', 1.6, mode=K.MID)
    # Active cooler + M.2 HAT+ NVMe stack (Y = 364.2 .. 396.6)
    pl_h = K.plane(d, 'Y', 380.4, 'PL_HAT')
    with K.Sk(d, pl_h, 'HAT_SK') as s:
        s.rect((-51.0, 380.4, -39.0), (20.0, 380.4, 14.0))
    K.extrude(d, s.feat, 'PI5_COOLER_NVME', 32.4, mode=K.MID)
    # USB/Ethernet connector block on +X edge (X = 16..35, Y = 364.2..380.2)
    pl_io = K.plane(d, 'Y', 372.2, 'PL_IO')
    with K.Sk(d, pl_io, 'IO_SK') as s:
        s.rect((16.0, 372.2, -32.0), (35.0, 372.2, 8.0))
    K.extrude(d, s.feat, 'PI5_USB_ETH', 16.0, mode=K.MID)
    return _save_part(sw, d, 'ref_pi5_nvme')


def build_jetson(sw):
    """Jetson Orin Nano 8 GB Dev Kit (103 x 90.5 x 45 mm, Y=417..462, X=-51.5..+51.5, Z=-45.25..+45.25, front +Z I/O)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_jetson_orin_nano.SLDPRT')
    pl = K.plane(d, 'Y', 439.5, 'PL_JET')
    with K.Sk(d, pl, 'JET_BODY_SK') as s:
        s.rect((-51.5, 439.5, -45.25), (51.5, 439.5, 45.25))
    K.extrude(d, s.feat, 'JETSON_BODY', 45.0, mode=K.MID)
    return _save_part(sw, d, 'ref_jetson_orin_nano')


def build_estop(sw):
    """HB2-BS545 (Amazon B08ZKDLK9L): Ø40 mushroom (Z=-105..-80), Ø22 barrel, 39x29x48 behind-panel body (Z=-75..-27)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_estop_hb2_bs545.SLDPRT')
    ex, ey = D.ESTOP_CENTER_XY
    # Mushroom cap (Z = -105..-80)
    pl_m = K.plane(d, 'Z', -92.5, 'PL_MUSH')
    with K.Sk(d, pl_m, 'MUSH_SK') as s:
        s.circle((ex, ey, -92.5), 20.0)
    K.extrude(d, s.feat, 'MUSHROOM', 25.0, mode=K.MID)
    # 22 mm threaded barrel through 5 mm console (Z = -80..-75)
    pl_b = K.plane(d, 'Z', -77.5, 'PL_BARREL')
    with K.Sk(d, pl_b, 'BARREL_SK') as s:
        s.circle((ex, ey, -77.5), 11.0)
    K.extrude(d, s.feat, 'BARREL', 5.0, mode=K.MID)
    # Behind-panel contact block + terminals (39 mm W x 29 mm H x 48 mm D -> Z = -75..-27)
    pl_c = K.plane(d, 'Z', -51.0, 'PL_BODY')
    with K.Sk(d, pl_c, 'BODY_SK') as s:
        s.rect((ex - 19.5, ey - 14.5, -51.0), (ex + 19.5, ey + 14.5, -51.0))
    K.extrude(d, s.feat, 'CONTACT_BLOCK', 48.0, mode=K.MID)
    return _save_part(sw, d, 'ref_estop_hb2_bs545')


def build_reset(sw):
    """16 mm momentary Reset pushbutton at RESET_CENTER_XY (Z=-88..-80 bezel, Z=-75..-43 body)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_reset_btn_16mm.SLDPRT')
    rx, ry = D.RESET_CENTER_XY
    pl_f = K.plane(d, 'Z', -84.0, 'PL_BEZEL')
    with K.Sk(d, pl_f, 'BEZEL_SK') as s:
        s.circle((rx, ry, -84.0), 9.5)
    K.extrude(d, s.feat, 'BEZEL', 8.0, mode=K.MID)
    pl_b = K.plane(d, 'Z', -61.5, 'PL_BODY')
    with K.Sk(d, pl_b, 'BODY_SK') as s:
        s.circle((rx, ry, -61.5), 8.0)
    K.extrude(d, s.feat, 'BODY', 37.0, mode=K.MID)
    return _save_part(sw, d, 'ref_reset_btn_16mm')


def build_bno085(sw):
    """GY-BNO085 IMU breakout on ROOF_DECK top (25.5 x 20.4 x 5 mm at X=0, Z=+62, Y=495..500)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_bno085_imu.SLDPRT')
    ix, iz = D.BNO085_CENTER_XZ
    pl = K.plane(d, 'Y', 497.5, 'PL_IMU')
    with K.Sk(d, pl, 'IMU_SK') as s:
        s.rect((ix - 12.75, 497.5, iz - 10.2), (ix + 12.75, 497.5, iz + 10.2))
    K.extrude(d, s.feat, 'BNO085', 5.0, mode=K.MID)
    return _save_part(sw, d, 'ref_bno085_imu')


def build_fans(sw):
    """2x 40 x 40 x 10 mm roof exhaust fans mounted on ROOF_DECK top (Y=495..505)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_fans_40mm.SLDPRT')
    pl = K.plane(d, 'Y', 500.0, 'PL_FANS')
    for i, (fx, fz) in enumerate(D.ROOF_FAN_CENTERS_XZ):
        with K.Sk(d, pl, f'FAN_{i}_SK') as s:
            s.rect((fx - 20.0, 500.0, fz - 20.0), (fx + 20.0, 500.0, fz + 20.0))
            s.circle((fx, 500.0, fz), 18.0)
        K.extrude(d, s.feat, f'FAN_{i}', 10.0, mode=K.MID)
    return _save_part(sw, d, 'ref_fans_40mm')


def build_hs50_pair(sw):
    """2x Arcol HS50 10R brake resistors (49.1 x 29.7 x 14.8 mm, 72.5 mm over tabs; 5 Ohm parallel) + 2x Airpax 67L085 (85 C NC) on -Z face of plate."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_hs50_pair.SLDPRT')
    pl = K.plane(d, 'Z', -81.4, 'PL_HS50')
    for i, cx in enumerate((-21.0, +21.0)):
        with K.Sk(d, pl, f'HS50_{i}_SK') as s:
            s.rect((cx - 14.85, 432.0 - 24.55, -81.4), (cx + 14.85, 432.0 + 24.55, -81.4))
        K.extrude(d, s.feat, f'HS50_{i}', 14.8, mode=K.MID)
    # 2x Airpax 67L085 (85 C NC, protects PETG-CF) TO-220 thermostats, one directly at the foot of each HS50 (X=+-21, Y=400, Z=-79..-74)
    pl_t = K.plane(d, 'Z', -76.5, 'PL_THERM')
    for i, tx in enumerate((-21.0, +21.0)):
        with K.Sk(d, pl_t, f'THERM_{i}_SK') as s:
            s.rect((tx - 5.0, 392.5, -76.5), (tx + 5.0, 407.5, -76.5))
        K.extrude(d, s.feat, f'THERM_{i}', 5.0, mode=K.MID)
    return _save_part(sw, d, 'ref_hs50_pair')


def build_usb_can_buck5v(sw):
    """2x isolated USB-CAN adapters stacked at X=61..76, Z=-24..+24 (26 mm clear of Pi 5 USB-A/Ethernet face at X=35)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_usb_can_buck5v.SLDPRT')
    pl_c = K.plane(d, 'Y', 380.6, 'PL_CAN')
    with K.Sk(d, pl_c, 'CAN_STACK_SK') as s:
        s.rect((61.0, 380.6, -24.0), (76.0, 380.6, 24.0))
    K.extrude(d, s.feat, 'USB_CAN_PAIR', 26.0, mode=K.MID)
    return _save_part(sw, d, 'ref_usb_can_buck5v')


def build_b5_and_buck12(sw):
    """Upper-Body Power Board rev B6 (100x170x1.6 at Z=55..56.6) + compact Option D heatsink (69x104x36.5 at Y=208..312, Z=18.5..55) + buck12 (60x85x20) + 3 mm Al spreader."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'ref_b5_pdu_buck12.SLDPRT')
    # B6 PCB (Y = 171..341, X = -50..+50, Z = 55.0..56.6)
    pl_b5 = K.plane(d, 'Z', 55.8, 'PL_B5')
    with K.Sk(d, pl_b5, 'B5_PCB_SK') as s:
        s.rect((-50.0, 171.0, 55.8), (50.0, 341.0, 55.8))
    K.extrude(d, s.feat, 'B5_PCB', 1.6, mode=K.MID)
    # Compact rev B6 Option D heatsink (X = -34.5..+34.5, Y = 208.0..312.0, Z = 18.5..55.0; clears F2 pins by 8 mm)
    pl_hs = K.plane(d, 'Z', 36.75, 'PL_HS')
    with K.Sk(d, pl_hs, 'B5_HS_SK') as s:
        s.rect((-34.5, 208.0, 36.75), (34.5, 312.0, 36.75))
    K.extrude(d, s.feat, 'B5_HEATSINK', 36.5, mode=K.MID)
    # Central 40 x 57 x 3 mm 6061-T6 aluminum heat spreader seated flush on backed carrier (Z = -54.5..-51.5, X = -41..-1, Y = 213..270)
    # Clears all 24 J1-J6 Micro-Fit PTH pin tails by >= 4.1 mm; 0.5 mm TGP 3000 gap pad compresses 20% to 0.4 mm (Z = -51.5..-51.1)
    pl_sp = K.plane(d, 'Z', -53.0, 'PL_BK_AL')
    with K.Sk(d, pl_sp, 'BUCK12_AL_SK') as s:
        s.rect((-41.0, 213.0, -53.0), (-1.0, 270.0, -53.0))
    K.extrude(d, s.feat, 'BUCK12_AL_SPREADER', 3.0, mode=K.MID)
    # buck12 board on rear carrier (J1 UP at Y=285; X = -49..+11, Y = 200..285, Z = -51.1..-31.1 over 0.4 mm compressed pad)
    pl_bk = K.plane(d, 'Z', -41.1, 'PL_BK')
    with K.Sk(d, pl_bk, 'BUCK12_SK') as s:
        s.rect((-49.0, 200.0, -41.1), (11.0, 285.0, -41.1))
    K.extrude(d, s.feat, 'BUCK12', 20.0, mode=K.MID)
    return _save_part(sw, d, 'ref_b5_pdu_buck12')


def make_populated_sheet():
    import sheet as S
    parts = [
        FRAME_DIR / 'torso_upper_core.STL',
        FRAME_DIR / 'torso_lower_truss.STL',
        FRAME_DIR / 'torso_pitch_cup_left.STL',
        FRAME_DIR / 'torso_pitch_cup_right.STL',
        FRAME_DIR / 'torso_hs50_plate.STL',
        FRAME_DIR / 'torso_bench_pedestal.STL',
    ] + sorted(ELEC_DIR.glob('ref_*.STL'))
    parts = [p for p in parts if p.exists()]
    S.sheet(parts, FRAME_DIR / 'torso_populated_sheet.png', px=480, together=True)
    # Also render upper-core + upper electronics zoom-in sheet!
    upper_parts = [
        FRAME_DIR / 'torso_upper_core.STL',
        FRAME_DIR / 'torso_pitch_cup_left.STL',
        FRAME_DIR / 'torso_pitch_cup_right.STL',
        FRAME_DIR / 'torso_hs50_plate.STL',
        ELEC_DIR / 'ref_pi5_nvme.STL',
        ELEC_DIR / 'ref_jetson_orin_nano.STL',
        ELEC_DIR / 'ref_estop_hb2_bs545.STL',
        ELEC_DIR / 'ref_reset_btn_16mm.STL',
        ELEC_DIR / 'ref_bno085_imu.STL',
        ELEC_DIR / 'ref_fans_40mm.STL',
        ELEC_DIR / 'ref_hs50_pair.STL',
        ELEC_DIR / 'ref_usb_can_buck5v.STL',
    ]
    upper_parts = [p for p in upper_parts if p.exists()]
    S.sheet(upper_parts, FRAME_DIR / 'torso_upper_populated_sheet.png', px=480, together=True)


def check_overlaps(summary):
    """Verify zero 3D AABB overlaps across all generated electronics/sensor reference parts."""
    overlaps = []
    for i, a in enumerate(summary):
        b1 = a['bbox']
        for b in summary[i + 1:]:
            b2 = b['bbox']
            gap = max(max(b1[k] - b2[k + 3], b2[k] - b1[k + 3]) for k in range(3))
            if gap < -0.1:
                overlaps.append((a['part'], b['part'], round(gap, 2)))
    if overlaps:
        raise RuntimeError(f'Electronics reference AABB overlaps detected: {overlaps}')
    print(f'ELECTRONICS CLASH CHECK PASSED: 0 overlaps across {len(summary)} parts')


def main():
    ELEC_DIR.mkdir(parents=True, exist_ok=True)
    import swkit as K
    with K.job(visible=True, log_to=ELEC_DIR) as j:
        sw = j.sw
        summary = [
            build_pi5(sw),
            build_jetson(sw),
            build_estop(sw),
            build_reset(sw),
            build_bno085(sw),
            build_fans(sw),
            build_hs50_pair(sw),
            build_usb_can_buck5v(sw),
            build_b5_and_buck12(sw),
        ]
    check_overlaps(summary)
    (ELEC_DIR / 'electronics_summary.json').write_text(json.dumps(summary, indent=2))
    make_populated_sheet()
    print('ELECTRONICS REF BUILD COMPLETE:', len(summary), 'parts')


if __name__ == '__main__':
    main()

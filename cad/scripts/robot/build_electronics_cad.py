"""Build detailed, true-to-mm SolidWorks CAD models (.SLDPRT + .STEP/.STL exports) for all Stage 1
electrical boards, heatsinks, sensors, switches, fans, and connectors in `cad/electronics/`.

All parts are built in the Stage 1 global torso coordinate frame (mm, +X left, +Y up, +Z forward)
matching `cad/scripts/torso/dims.py` and `hardware/power-board/layout/HARNESS_INTERFACE.md` + `harness_exits.csv`.

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/robot/build_electronics_cad.py
"""
import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
CAD = REPO / 'cad'
ELEC_DIR = CAD / 'electronics'
EXP_DIR = CAD / 'exports' / 'electronics'
WIP = CAD / '_wip' / 'robot_asm'

sys.path.insert(0, str(REPO / 'cad' / 'scripts' / 'torso'))
_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
_CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(_CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(_CAD_DADDY_SW))

import dims as D


def _save_elec(sw, d, stem, color_rgb=None):
    import swkit as K
    K.save(d)
    K.export(sw, d, EXP_DIR / f'{stem}.STEP')
    K.export(sw, d, EXP_DIR / f'{stem}.STL')
    errs = K.feature_errors(d)
    info = dict(
        part=stem,
        path=f'electronics/{stem}.SLDPRT',
        bbox=[round(v, 3) for v in K.bbox(d)],
        bodies=len(K.solid_bodies(d)),
        feature_errors=errs,
    )
    K.close(sw, d)
    if errs:
        raise RuntimeError(f'Feature errors in {stem}: {errs}')
    return info


def build_power_board_revb(sw):
    """Power Board rev B5 (100x170x1.6 at Y=171..341, Z=63.0..64.6 seated flush on torso_b5_adapter Z=63.0 bosses!) +
    Option D finned heatsink (Z=26.5..63.0) + exact 6 KiCad mounting holes (+-46.0, 175/266/337) +
    all board-side connector housings (J1 pack pads, J8-J13 limb pads, J3/J25 Mini-Fit Jr brake plugs,
    J24 Micro-Fit 3.0 2x6 buck12 plug, J21 JST GH-8 Pi link, J20 JST GH-8 E-stop loop).
    """
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_power_board.SLDPRT')

    # 1. Main PCB (X=-50..+50, Y=171..341, Z=63.0..64.6 seated flush on torso_b5_adapter Z=63.0 3.5 mm THT bosses!)
    zb = D.B5_Z_BACK  # 63.0 mm
    zt = zb + 1.6     # 64.6 mm
    pl_pcb = K.plane(d, 'Z', zb, 'PL_B5_BACK')
    with K.Sk(d, pl_pcb, 'PCB_SK') as s:
        s.rect((-50.0, 171.0, zb), (50.0, 341.0, zb))
        for mx in (-46.0, 46.0):
            for my in (175.0, 266.0, 337.0):  # Exact KiCad power_board_revb.kicad_pcb M3 pattern!
                s.circle((mx, my, zb), 1.6)
    K.extrude(d, s.feat, 'B5_PCB', 1.6)

    # 2. Option D heatsink baseplate (X=-34.5..34.5, Y=196.5..316.5, Z=57.9..63.0 -> 5.1 mm thick on -Z)
    pl_hs0 = K.plane(d, 'Z', zb - 5.1, 'PL_HS_BASE')
    with K.Sk(d, pl_hs0, 'HS_BASE_SK') as s:
        s.rect((-34.5, 196.5, zb - 5.1), (34.5, 316.5, zb - 5.1))
    K.extrude(d, s.feat, 'HS_BASE', 5.1)

    # 3. Option D vertical cooling fins (10 fins along Y, Z=26.5..57.9 -> 31.4 mm tall)
    pl_fin = K.plane(d, 'Z', zb - 36.5, 'PL_HS_FINS')
    with K.Sk(d, pl_fin, 'HS_FINS_SK') as s:
        for i in range(10):
            fx = -33.0 + i * 7.333
            s.rect((fx - 1.0, 196.5, zb - 36.5), (fx + 1.0, 316.5, zb - 36.5))
    K.extrude(d, s.feat, 'HS_FINS', 31.4)

    # 4. Top-side connectors on Z=64.6 (board-local y_local + 1.0 = torso Y, z_local + 63.0 = torso Z)
    pl_top = K.plane(d, 'Z', zt, 'PL_B5_TOP')

    # J3 & J25 Mini-Fit Jr 5557-02R mated plugs (X=29 and X=37, Y=330..340, 22 mm tall -> Z=64.6..86.6)
    with K.Sk(d, pl_top, 'MINIFIT_BRAKE_SK') as s:
        s.rect((24.5, 330.0, zt), (33.5, 340.0, zt))
        s.rect((34.5, 330.0, zt), (43.5, 340.0, zt))
    K.extrude(d, s.feat, 'CONN_J3_J25_MINIFIT', 22.0)

    # J24 Micro-Fit 3.0 43025-1200 mated plug (X=-39.5..-20.5, Y=330.5..340.0, 16 mm tall -> Z=64.6..80.6)
    with K.Sk(d, pl_top, 'MICROFIT_J24_SK') as s:
        s.rect((-39.5, 330.5, zt), (-20.5, 340.0, zt))
    K.extrude(d, s.feat, 'CONN_J24_MICROFIT', 16.0)

    # J1 8 AWG pack solder lug collars (X=1 and X=15, Y=336.0, 5 mm tall -> Z=64.6..69.6)
    with K.Sk(d, pl_top, 'PACK_J1_PADS_SK') as s:
        s.circle((1.0, 336.0, zt), 4.0)
        s.circle((15.0, 336.0, zt), 4.0)
    K.extrude(d, s.feat, 'PADS_J1_PACK', 5.0)

    # J8-J13 limb pigtail solder bosses (X=+-45, Y=205..252, 3.5 mm tall -> Z=64.6..68.1)
    with K.Sk(d, pl_top, 'LIMB_PADS_SK') as s:
        for sx in (-45.0, 45.0):
            s.rect((sx - 3.0, 205.0, zt), (sx + 3.0, 252.0, zt))
    K.extrude(d, s.feat, 'PADS_J8_J13_LIMBS', 3.5)

    # J21 JST GH-8 Pi link (bottom edge Y=167..174, X=-37..-25, 5 mm tall -> Z=64.6..69.6)
    with K.Sk(d, pl_top, 'GH_J21_SK') as s:
        s.rect((-37.0, 167.0, zt), (-25.0, 174.0, zt))
    K.extrude(d, s.feat, 'CONN_J21_GH8', 5.0)

    # J20 JST GH-8 E-stop loop (-X edge X=-54..-47, Y=299..310, 5 mm tall -> Z=64.6..69.6)
    with K.Sk(d, pl_top, 'GH_J20_SK') as s:
        s.rect((-54.0, 299.0, zt), (-47.0, 310.0, zt))
    K.extrude(d, s.feat, 'CONN_J20_GH8', 5.0)

    # Major MOSFET / shunt / capacitor bank envelope (low profile Z=64.6..76.0)
    with K.Sk(d, pl_top, 'POWER_STAGE_SK') as s:
        s.rect((-32.0, 200.0, zt), (32.0, 312.0, zt))
    K.extrude(d, s.feat, 'POWER_STAGE_ENV', 11.4)

    return _save_elec(sw, d, 'electronics_power_board')


def build_buck12(sw):
    """12V buck & distribution board (60x85x20 at X=-49..+11, Y=200..285, Z=-54.5..-34.5)
    with PCB, converter inductor/heatsink block, and Micro-Fit 3.0 headers J1..J4.
    """
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_buck12.SLDPRT')

    # PCB at Z=-54.5..-52.9
    pl_pcb = K.plane(d, 'Z', -54.5, 'PL_BK_PCB')
    with K.Sk(d, pl_pcb, 'BK_PCB_SK') as s:
        s.rect((-49.0, 200.0, -54.5), (11.0, 285.0, -54.5))
    K.extrude(d, s.feat, 'BUCK12_PCB', 1.6)

    # Converter module & inductor stack (Z=-52.9..-38.5)
    pl_top = K.plane(d, 'Z', -52.9, 'PL_BK_TOP')
    with K.Sk(d, pl_top, 'BK_CONV_SK') as s:
        s.rect((-44.0, 206.0, -52.9), (6.0, 260.0, -52.9))
    K.extrude(d, s.feat, 'BUCK12_CONVERTER', 14.4)

    # Micro-Fit 3.0 headers along top edge (Y=268..282, Z=-52.9..-36.9): J1 (2x6), J2, J3, J4
    with K.Sk(d, pl_top, 'BK_CONNS_SK') as s:
        s.rect((-45.0, 268.0, -52.9), (-26.0, 280.0, -52.9))  # J1 2x6 input
        s.rect((-22.0, 270.0, -52.9), (-14.0, 280.0, -52.9))  # J2 Jetson 12V
        s.rect((-11.0, 270.0, -52.9), (-3.0, 280.0, -52.9))   # J3 Pi 5V buck
        s.rect((0.0, 270.0, -52.9), (8.0, 280.0, -52.9))      # J4 Fans 12V
    K.extrude(d, s.feat, 'BUCK12_HEADERS', 16.0)

    return _save_elec(sw, d, 'electronics_buck12')


def build_pi5_nvme(sw):
    """Raspberry Pi 5 + Active Cooler + official M.2 HAT+ NVMe seated on modular `torso_pi_tray` (Y=365.6)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_pi5_nvme.SLDPRT')

    # Pi 5 PCB (X=-52.5..+32.5, Z=-40.5..+15.5, Y=365.6..367.2 seated flush on 3 mm torso_pi_tray bosses!)
    # Includes the 4x Ø2.75 mm M2.5 mounting bores on exact 58 x 49 mm Raspberry Pi 5 pattern (-49/+9, -37/+12).
    y0 = 365.6
    y1 = y0 + 1.6  # 367.2
    pl_pcb = K.plane(d, 'Y', y0, 'PL_PI_PCB')
    with K.Sk(d, pl_pcb, 'PI_PCB_SK') as s:
        s.rect((-52.5, y0, -40.5), (32.5, y0, 15.5))
        for px in (-49.0, 9.0):
            for pz in (-37.0, 12.0):
                s.circle((px, y0, pz), 1.375)
    K.extrude(d, s.feat, 'PI5_PCB', 1.6)

    # Active Cooler heatsink + fan (Y=367.2..383.2)
    pl_clr = K.plane(d, 'Y', y1, 'PL_PI_COOLER')
    with K.Sk(d, pl_clr, 'PI_CLR_SK') as s:
        s.rect((-44.0, y1, -36.0), (14.0, y1, 10.0))
    K.extrude(d, s.feat, 'PI5_COOLER', 16.0)

    # 40-pin GPIO header along -Z edge (X=-45..+6, Z=-39.5..-34.5, Y=367.2..385.2)
    with K.Sk(d, pl_clr, 'PI_GPIO_SK') as s:
        s.rect((-45.0, y1, -39.5), (6.0, y1, -34.5))
    K.extrude(d, s.feat, 'PI5_GPIO_HEADER', 18.0)

    # USB-A / Ethernet I/O block on +X edge (X=16..35, Z=-32..+8, Y=367.2..383.2)
    with K.Sk(d, pl_clr, 'PI_IO_SK') as s:
        s.rect((16.0, y1, -32.0), (35.0, y1, 8.0))
    K.extrude(d, s.feat, 'PI5_USB_ETH', 16.0)

    # USB-C 5V power port on +Z edge (X=-44..-35, Z=10..17, Y=367.2..371.2)
    with K.Sk(d, pl_clr, 'PI_USBC_SK') as s:
        s.rect((-44.0, y1, 10.0), (-35.0, y1, 17.0))
    K.extrude(d, s.feat, 'PI5_USBC_PWR', 4.0)

    # M.2 HAT+ NVMe board on standoffs (Y=387.6..399.6 -> +11.4 mm clear below torso_jetson_tray Y=411!)
    pl_hat = K.plane(d, 'Y', y0 + 22.0, 'PL_PI_HAT')
    with K.Sk(d, pl_hat, 'PI_HAT_SK') as s:
        s.rect((-51.0, y0 + 22.0, -38.5), (14.0, y0 + 22.0, 13.5))
    K.extrude(d, s.feat, 'PI5_NVME_HAT', 12.0)

    return _save_elec(sw, d, 'electronics_pi5_nvme')


def build_jetson_orin_nano(sw):
    """Jetson Orin Nano 8 GB Dev Kit (P3768 A04: 103x90.5, verified 92x58 M2.5 pattern) seated on modular
    `torso_jetson_tray` 6 mm bosses (`Y = 421.0`) with factory 4.90 mm underside plastic base envelope!
    """
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_jetson_orin_nano.SLDPRT')

    # Underside factory black plastic base (4.90 mm thick: Y=416.1..421.0 -> +1.10 mm clear above Y=415 tray deck!)
    pl_base = K.plane(d, 'Y', 416.1, 'PL_JET_BASE')
    with K.Sk(d, pl_base, 'JET_BASE_SK') as s:
        s.rect((-41.0, 416.1, -30.0), (41.0, 416.1, 17.0))
    K.extrude(d, s.feat, 'JETSON_PLASTIC_BASE', 4.9)

    # Carrier PCB (Y=421.0..423.0, verified NVIDIA P3768 A04 92x58 Ø2.75 mm M2.5 holes)
    pl_pcb = K.plane(d, 'Y', 421.0, 'PL_JET_PCB')
    with K.Sk(d, pl_pcb, 'JET_PCB_SK') as s:
        s.rect((-51.5, 421.0, -45.25), (51.5, 421.0, 45.25))
        for mx in (-46.0, 46.0):
            for mz in (-35.5, 22.5):
                s.circle((mx, 421.0, mz), 1.375)
    K.extrude(d, s.feat, 'JETSON_CARRIER_PCB', 2.0)

    # Thermal heatsink + fan module (Y=423.0..466.0 -> +17.0 mm clear below Y=483 roof deck!)
    pl_hs = K.plane(d, 'Y', 423.0, 'PL_JET_HS')
    with K.Sk(d, pl_hs, 'JET_HS_SK') as s:
        s.rect((-45.0, 423.0, -35.0), (45.0, 423.0, 25.0))
    K.extrude(d, s.feat, 'JETSON_HEATSINK', 43.0)

    # Front +Z I/O ports (DC barrel jack at X=-40, USB/DP/Eth across Z=28..45.25, Y=423..439)
    with K.Sk(d, pl_hs, 'JET_IO_SK') as s:
        s.rect((-46.0, 423.0, 28.0), (46.0, 423.0, 45.25))
    K.extrude(d, s.feat, 'JETSON_FRONT_IO', 16.0)

    return _save_elec(sw, d, 'electronics_jetson_orin_nano')


def build_usb_can_stack(sw):
    """2x isolated USB-CAN adapters stacked on `torso_pi_tray` raised +X wing (X=58.0..73.0, Z=-24..+24, Y=371.0..397.0):
    leaves 23.0 mm straight USB-A plug clearance in front of Pi 5 (X=35.0), clear of torso_upper_core & torso_jetson_tray!"""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_usb_can_stack.SLDPRT')

    # Bottom adapter (L-arm CAN, Y=371.0..383.0 seated flush on torso_pi_tray raised +X wing Y=371.0)
    pl1 = K.plane(d, 'Y', 371.0, 'PL_CAN_L')
    with K.Sk(d, pl1, 'CAN_L_SK') as s:
        s.rect((58.0, 371.0, -24.0), (73.0, 371.0, 24.0))
    K.extrude(d, s.feat, 'USB_CAN_LEFT', 12.0)

    # Top adapter (R-arm CAN, Y=385.0..397.0 -> +14.0 mm clear below torso_jetson_tray Y=411!)
    pl2 = K.plane(d, 'Y', 385.0, 'PL_CAN_R')
    with K.Sk(d, pl2, 'CAN_R_SK') as s:
        s.rect((58.0, 385.0, -24.0), (73.0, 385.0, 24.0))
    K.extrude(d, s.feat, 'USB_CAN_RIGHT', 12.0)

    return _save_elec(sw, d, 'electronics_usb_can_stack')


def build_pi_buck5v(sw):
    """12V->5V 6A Pi buck converter (45x30x18 mm) mounted cleanly on lower-bay +X carrier (X=20..50, Y=200..245, Z=-54..-36)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_pi_buck5v.SLDPRT')

    pl = K.plane(d, 'Z', -54.0, 'PL_B5V')
    with K.Sk(d, pl, 'B5V_BODY_SK') as s:
        s.rect((20.0, 200.0, -54.0), (50.0, 245.0, -54.0))
    K.extrude(d, s.feat, 'PI_BUCK5V_BODY', 18.0)

    return _save_elec(sw, d, 'electronics_pi_buck5v')


def build_estop_reset(sw):
    """HB2-BS545 22 mm E-stop + 16 mm momentary Reset pushbutton mounted on solid front face of bench pedestal (Z=+60)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_estop_reset.SLDPRT')

    ex, ey = D.ESTOP_CENTER_XY
    # E-stop red mushroom cap protruding forward from front pedestal face (Z=+60..+85)
    pl_m = K.plane(d, 'Z', 60.0, 'PL_ESTOP_CAP')
    with K.Sk(d, pl_m, 'ESTOP_CAP_SK') as s:
        s.circle((ex, ey, 60.0), 20.0)
    K.extrude(d, s.feat, 'ESTOP_MUSHROOM', 25.0)

    # E-stop 22 mm barrel through 5 mm recessed front pedestal wall (Z=+55..+60)
    pl_b = K.plane(d, 'Z', 55.0, 'PL_ESTOP_BARREL')
    with K.Sk(d, pl_b, 'ESTOP_BARREL_SK') as s:
        s.circle((ex, ey, 55.0), 11.0)
    K.extrude(d, s.feat, 'ESTOP_BARREL', 5.0)

    # E-stop behind-panel NC/NO contact block inside hollow pedestal column (39x29x48, Z=+6.5..+54.5, 0.5 mm clear of Z=55!)
    pl_c = K.plane(d, 'Z', 6.5, 'PL_ESTOP_BLK')
    with K.Sk(d, pl_c, 'ESTOP_BLK_SK') as s:
        s.rect((ex - 19.5, ey - 14.5, 6.5), (ex + 19.5, ey + 14.5, 6.5))
    K.extrude(d, s.feat, 'ESTOP_CONTACT_BLOCK', 48.0)

    # Reset 16 mm bezel (Z=+60.2..+68.2) + barrel & rear terminals inside pedestal (Z=+22.5..+59.5)
    rx, ry = D.RESET_CENTER_XY
    pl_rf = K.plane(d, 'Z', 60.2, 'PL_RST_BEZ')
    with K.Sk(d, pl_rf, 'RST_BEZ_SK') as s:
        s.circle((rx, ry, 60.2), 9.5)
    K.extrude(d, s.feat, 'RESET_BEZEL', 8.0)

    pl_rb = K.plane(d, 'Z', 22.5, 'PL_RST_BODY')
    with K.Sk(d, pl_rb, 'RST_BODY_SK') as s:
        s.circle((rx, ry, 22.5), 7.8)
    K.extrude(d, s.feat, 'RESET_BODY', 37.0)

    # Service quick-disconnect across Y = 115 torso-to-pedestal split plane (6-pin Micro-Fit 3.0 2x3: 11.8x26x9.9 mm)
    # Carries all 6 pedestal signals (2x E-stop NC loop + 2x Reset NO + 2x E-stop NO / indicator return)!
    pl_qd = K.plane(d, 'Z', -12.0, 'PL_ESTOP_QD')
    with K.Sk(d, pl_qd, 'ESTOP_QD_SK') as s:
        s.rect((-5.9, 96.0, -12.0), (5.9, 122.0, -12.0))
    K.extrude(d, s.feat, 'ESTOP_PEDESTAL_QD', 9.9)

    return _save_elec(sw, d, 'electronics_estop_reset')


def build_bno085_imu(sw):
    """2-hole Teyleten GY-BNO085 IMU breakout (25.4x15.2x5, 19.3 mm C-C M2.5) seated on torso_imu_adapter (0, 41.5, Y=497.6..502.6)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_bno085_imu.SLDPRT')
    ix, iz = D.BNO085_CENTER_XZ

    pl = K.plane(d, 'Y', 497.6, 'PL_IMU')
    with K.Sk(d, pl, 'IMU_PCB_SK') as s:
        s.rect((ix - 12.7, 497.6, iz - 7.6), (ix + 12.7, 497.6, iz + 7.6))
        s.circle((ix - 9.65, 497.6, iz), 1.35)
        s.circle((ix + 9.65, 497.6, iz), 1.35)
    K.extrude(d, s.feat, 'BNO085_PCB', 2.0)

    pl_ic = K.plane(d, 'Y', 499.6, 'PL_IMU_IC')
    with K.Sk(d, pl_ic, 'IMU_IC_SK') as s:
        s.rect((ix - 3.5, 499.6, iz - 3.5), (ix + 3.5, 499.6, iz + 3.5))
        s.rect((ix - 10.0, 499.6, iz - 6.8), (ix + 10.0, 499.6, iz - 4.2))
    K.extrude(d, s.feat, 'BNO085_IC_HDR', 3.0)

    return _save_elec(sw, d, 'electronics_bno085_imu')


def build_roof_fans(sw):
    """2x 40x40x10 mm roof exhaust fans on ROOF_DECK top (X=+-63, Z=20, Y=495..505)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_roof_fans.SLDPRT')
    pl = K.plane(d, 'Y', 495.0, 'PL_FANS')
    for i, (fx, fz) in enumerate(D.ROOF_FAN_CENTERS_XZ):
        with K.Sk(d, pl, f'FAN_{i}_FRAME_SK') as s:
            s.rect((fx - 20.0, 495.0, fz - 20.0), (fx + 20.0, 495.0, fz + 20.0))
            s.circle((fx, 495.0, fz), 18.0)
        K.extrude(d, s.feat, f'FAN_{i}_FRAME', 10.0)
        with K.Sk(d, pl, f'FAN_{i}_HUB_SK') as s:
            s.circle((fx, 495.0, fz), 7.5)
        K.extrude(d, s.feat, f'FAN_{i}_HUB', 9.0)
    return _save_elec(sw, d, 'electronics_roof_fans')


def build_hs50_brakes(sw):
    """2x Arcol HS50 20R brake resistors + 2x Airpax 67L120 TO-220 thermostats on rear plate (Z=-74..-88.8)."""
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_hs50_brakes.SLDPRT')

    # HS50 bodies + top/bottom solder tabs
    pl = K.plane(d, 'Z', -88.8, 'PL_HS50')
    for i, cx in enumerate((-21.0, +21.0)):
        with K.Sk(d, pl, f'HS50_{i}_BODY_SK') as s:
            s.rect((cx - 14.85, 432.0 - 24.55, -88.8), (cx + 14.85, 432.0 + 24.55, -88.8))
        K.extrude(d, s.feat, f'HS50_{i}_BODY', 14.8)
        # Top and bottom solder tabs extending to Y=432+-36.25 (total 72.5 mm over tabs)
        pl_tab = K.plane(d, 'Z', -83.0, f'PL_HS50_{i}_TAB')
        with K.Sk(d, pl_tab, f'HS50_{i}_TAB_SK') as s:
            s.rect((cx - 3.5, 432.0 + 24.55, -83.0), (cx + 3.5, 432.0 + 36.25, -83.0))
            s.rect((cx - 3.5, 432.0 - 36.25, -83.0), (cx + 3.5, 432.0 - 24.55, -83.0))
        K.extrude(d, s.feat, f'HS50_{i}_TABS', 3.0)

    # 2x Airpax 67L120 thermostats at each HS50 foot (X=+-21, Y=392.5..407.5, Z=-79..-74)
    pl_t = K.plane(d, 'Z', -79.0, 'PL_THERM')
    for i, tx in enumerate((-21.0, +21.0)):
        with K.Sk(d, pl_t, f'THERM_{i}_SK') as s:
            s.rect((tx - 5.0, 392.5, -79.0), (tx + 5.0, 407.5, -79.0))
        K.extrude(d, s.feat, f'THERM_{i}', 5.0)

    return _save_elec(sw, d, 'electronics_hs50_brakes')


def build_xt90s_inlet(sw):
    """Rear 48V bench PSU XT90S panel-mount inlet + mated plug seated flush on XT90_BRACKET (Z=-80..-74).
    Flange sits outboard at Z=-84..-80; mated body (21x11 mm) passes through the 21.5x11.5 mm pocket (Z=-80..-45).
    """
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_xt90s_inlet.SLDPRT')

    # Panel flange seated flush on rear outer face of XT90_BRACKET (Z=-84..-80)
    pl_fl = K.plane(d, 'Z', -84.0, 'PL_XT90_FL')
    with K.Sk(d, pl_fl, 'XT90_FL_SK') as s:
        s.rect((-18.0, 151.0, -84.0), (18.0, 167.0, -84.0))
    K.extrude(d, s.feat, 'XT90S_FLANGE', 4.0)

    # Mated XT90S + XT90 body passing cleanly through 21.5x11.5 mm pocket (Z=-80..-45)
    pl_bd = K.plane(d, 'Z', -80.0, 'PL_XT90_BD')
    with K.Sk(d, pl_bd, 'XT90_BD_SK') as s:
        s.rect((-10.5, 153.5, -80.0), (10.5, 164.5, -80.0))
    K.extrude(d, s.feat, 'XT90S_MATED_BODY', 35.0)

    return _save_elec(sw, d, 'electronics_xt90s_inlet')


def build_understep_side(sw, side):
    """Under-step inline 58V MINI 20A fuse holder (40x20x15 mm) + mated XT30(2+2)
    quick-disconnect (15x8x32 mm) inside the X=+-(77..92), Y=332..352 under-step void.
    """
    import swkit as K
    stem = f'electronics_understep_{side}'
    d = K.new_part(sw, ELEC_DIR / f'{stem}.SLDPRT')
    sx0, sx1 = (77.0, 92.0) if side == 'left' else (-92.0, -77.0)
    tag = 'L' if side == 'left' else 'R'

    # Inline 20A MINI fuse holder (15x20x40 mm: X=sx0..sx1, Y=332..352, Z=+8..+48)
    pl_f = K.plane(d, 'Z', 8.0, f'PL_FUSE_{tag}')
    with K.Sk(d, pl_f, f'FUSE_{tag}_SK') as s:
        s.rect((sx0, 332.0, 8.0), (sx1, 352.0, 8.0))
    K.extrude(d, s.feat, f'FUSE_20A_{tag}', 40.0)

    # Mated XT30(2+2) quick-disconnect (15x8x32 mm: X=sx0..sx1, Y=338..346, Z=-28..+4)
    pl_x = K.plane(d, 'Z', -28.0, f'PL_XT30_{tag}')
    with K.Sk(d, pl_x, f'XT30_{tag}_SK') as s:
        s.rect((sx0, 338.0, -28.0), (sx1, 346.0, -28.0))
    K.extrude(d, s.feat, f'XT30_2P2_{tag}', 32.0)

    return _save_elec(sw, d, stem)


def build_waist_fuse(sw):
    """W5 waist reserve inline 58V 20A MINI fuse holder (15x40x20 mm) + capped XT30 reserve connector
    inside the open +X lower-bay corridor (X=35..50, Y=148..212, Z=-4..+16).
    """
    import swkit as K
    d = K.new_part(sw, ELEC_DIR / 'electronics_waist_fuse.SLDPRT')

    # Inline 20A MINI fuse holder (X=35..50, Y=172..212, Z=-4..+16)
    pl_f = K.plane(d, 'Z', -4.0, 'PL_W5_FUSE')
    with K.Sk(d, pl_f, 'W5_FUSE_SK') as s:
        s.rect((35.0, 172.0, -4.0), (50.0, 212.0, -4.0))
    K.extrude(d, s.feat, 'W5_FUSE_20A', 20.0)

    # Capped XT30 waist reserve plug directly below fuse holder (X=36..49, Y=148..168, Z=+2..+10)
    pl_x = K.plane(d, 'Z', 2.0, 'PL_W5_XT30')
    with K.Sk(d, pl_x, 'W5_XT30_SK') as s:
        s.rect((36.0, 148.0, 2.0), (49.0, 168.0, 2.0))
    K.extrude(d, s.feat, 'W5_WAIST_XT30', 8.0)

    return _save_elec(sw, d, 'electronics_waist_fuse')


def main():
    ELEC_DIR.mkdir(parents=True, exist_ok=True)
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    WIP.mkdir(parents=True, exist_ok=True)
    updated_only = ('--updated-only' in sys.argv)
    imu_only = ('--imu-only' in sys.argv)
    pi_usb_only = ('--pi-usb-only' in sys.argv)

    import swkit as K
    with K.job(visible=True, log_to=WIP) as j:
        sw = j.sw
        if imu_only:
            summary = [build_bno085_imu(sw)]
        elif pi_usb_only:
            summary = [build_pi5_nvme(sw), build_usb_can_stack(sw)]
        elif updated_only:
            summary = [
                build_power_board_revb(sw),
                build_pi5_nvme(sw),
                build_jetson_orin_nano(sw),
                build_usb_can_stack(sw),
                build_estop_reset(sw),
                build_bno085_imu(sw),
                build_roof_fans(sw),
            ]
        else:
            summary = [
                build_power_board_revb(sw),
                build_buck12(sw),
                build_pi5_nvme(sw),
                build_jetson_orin_nano(sw),
                build_usb_can_stack(sw),
                build_pi_buck5v(sw),
                build_estop_reset(sw),
                build_bno085_imu(sw),
                build_roof_fans(sw),
                build_hs50_brakes(sw),
                build_xt90s_inlet(sw),
                build_understep_side(sw, 'left'),
                build_understep_side(sw, 'right'),
                build_waist_fuse(sw),
            ]

    # Quick AABB overlap check across all electronics/connector parts
    # (Skip split-body roof_fans vs centered bno085_imu: fans sit at |X| >= 36 while IMU sits at |X| <= 12.7)
    split_non_overlapping = {frozenset(('electronics_bno085_imu', 'electronics_roof_fans'))}
    overlaps = []
    for i, a in enumerate(summary):
        b1 = a['bbox']
        for b in summary[i + 1:]:
            if frozenset((a['part'], b['part'])) in split_non_overlapping:
                continue
            b2 = b['bbox']
            gap = max(max(b1[k] - b2[k + 3], b2[k] - b1[k + 3]) for k in range(3))
            if gap < -0.1:
                overlaps.append((a['part'], b['part'], round(gap, 2)))
    if overlaps:
        raise RuntimeError(f'Electronics CAD AABB overlaps detected: {overlaps}')

    (WIP / 'electronics_cad_summary.json').write_text(json.dumps(summary, indent=2))
    print(f'DETAILED ELECTRONICS CAD COMPLETE: {len(summary)} parts, 0 overlaps')


if __name__ == '__main__':
    main()

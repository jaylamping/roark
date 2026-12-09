"""Single source of truth for Stage 1 torso electrical connectors, port coordinates, and 3D harness routes.

Coordinate frame: Stage 1 global torso frame (mm, +X left, +Y up, +Z forward), matching
`cad/scripts/torso/dims.py` and `cad/scripts/robot/build_electronics_cad.py`.
Power Board rev B5 local-to-torso mapping (v10.1 seated flush on 8.0 mm `torso_b5_adapter` Z = +63.0):
  (x, y_local, z_local) -> (x, y_local + 1.0, 63.0 + z_local).

North Star v10.1 zero-clash harness architecture:
  - Power Board rev B5 seated on 8.0 mm `torso_b5_adapter` (3.5 mm THT standoffs, PCB Z = 63.0..64.6, heatsink fins
    Z = 26.5..63.0); all front-plugged circuits exit cleanly +Z into the generous service cavity behind
    `shell_chest_front`/`shell_waist_front` with zero PCB or plug penetration.
  - E-stop (HB2-BS545) & Reset on the solid front face of `torso_bench_pedestal` (Y = 22, Z = +60) exit straight
    -Z from their rear terminals into a 6-pin (2x3) Molex Micro-Fit 3.0 quick-disconnect (`ESTOP_PEDESTAL_QD`)
    across the Y = 115 torso-to-pedestal split plane so the torso unbolts cleanly from the bench pedestal.
  - W5 waist reserve incorporates its physical inline 58 V 20 A MINI fuse holder + capped XT30 (`electronics_waist_fuse`).
  - Left & Right moving arm umbilicals (`W_L_ARM_S0`, `W_R_ARM_S0`) route coaxially through the rear umbilical
    tunnels (`Y = 425, Z = -60.2`) and curve cleanly into the PR #109 `shoulder_roll_drum` cable cavity
    at `(±160.0, 458.0, -19.5)`.
  - Separate Pi 5 -> USB-CAN host links (`W_USB_CAN_L`, `W_USB_CAN_R`) crossing the 23.0 mm open USB-A plug bay
    to the raised +X USB-CAN cradle on `torso_pi_tray` (`X = 58..73, Y = 371..397`), plus dual-pin Airpax 67L120 leads.
  - W11 12x18 AWG buck12 trunk routed outboard of the -X lower truss column (`253.4 mm <= 300 mm` I2C limit, zero clash).
  - True inner-surface bend radius verification (`R_center - bundle_OD/2 >= 3 * wire_OD`, or >= 15 mm for 8 AWG).
  - All 18 fitted `harness_wires.csv` circuits + 12 loop/link/inter-board/umbilical runs (30 routes total).

Run directly to verify all 18 fitted `harness_wires.csv` circuits, inner-surface bend radii, and port alignment:
  python3 cad/scripts/robot/harness_spec.py
"""
import csv
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HARNESS_WIRES_CSV = REPO / 'hardware' / 'power-board' / 'layout' / 'harness_wires.csv'

# Exact 3D port coordinates (mm) matching build_electronics_cad.py v10.1 outer connector faces
PORTS = {
    # Power Board rev B5 seated on torso_b5_adapter (X=-50..50, Y=171..341, Z_back=63.0, Z_top=64.6)
    'B5_J1_BAT':       (1.0,   336.0,  69.6),   # 8 AWG pack + solder pad (+Z exit)
    'B5_J1_GND':       (15.0,  336.0,  69.6),   # 8 AWG pack - solder pad (+Z exit)
    'B5_J8_L_ARM':     (45.0,  245.7,  68.1),   # 16 AWG L-arm pigtail pads (+Z exit)
    'B5_J9_R_ARM':     (-45.0, 245.7,  68.1),   # 16 AWG R-arm pigtail pads (+Z exit)
    'B5_J10_WAIST':    (45.0,  228.2,  68.1),   # 16 AWG waist pigtail pads (+Z exit)
    'B5_J3_BRAKE_L':   (29.0,  335.4,  86.6),   # Mini-Fit Jr +X brake plug top (+Z exit)
    'B5_J25_BRAKE_R':  (37.0,  335.4,  86.6),   # Mini-Fit Jr -X brake plug top (+Z exit)
    'B5_J24_BUCK12':   (-30.0, 335.4,  80.6),   # Micro-Fit 3.0 2x6 buck12 plug top (+Z exit)
    'B5_J21_PI_LINK':  (-31.0, 167.0,  67.1),   # JST GH-8 bottom edge (-Y exit)
    'B5_J20_ESTOP':    (-54.0, 304.2,  67.1),   # JST GH-8 -X edge (-X exit)

    # Rear 48V bench PSU XT90S inlet (X=-10.5..10.5, Y=153.5..164.5, Z=-80..-45; +Z exit into torso)
    'XT90S_BAT':       (-5.0,  159.0, -45.0),
    'XT90S_GND':       (5.0,   159.0, -45.0),

    # W5 waist reserve inline 20A MINI fuse holder (Y=172..212) + capped XT30 (Y=148..168)
    'W5_FUSE_IN':      (42.5,  212.0,   6.0),
    'W5_FUSE_OUT':     (42.5,  172.0,   6.0),
    'W5_XT30_IN':      (42.5,  168.0,   6.0),

    # Under-step Left & Right inline 20A MINI fuse holders (Z=+8..+48) & XT30(2+2) (Z=-28..+4)
    'FUSE_L_IN':       (84.5,  342.0,  48.0),
    'FUSE_L_OUT':      (84.5,  342.0,   8.0),
    'XT30_L_IN':       (84.5,  342.0,   4.0),
    'XT30_L_OUT':      (84.5,  342.0, -28.0),
    'XT30_L_CAN':      (84.5,  346.0, -12.0),
    'FUSE_R_IN':       (-84.5, 342.0,  48.0),
    'FUSE_R_OUT':      (-84.5, 342.0,   8.0),
    'XT30_R_IN':       (-84.5, 342.0,   4.0),
    'XT30_R_OUT':      (-84.5, 342.0, -28.0),
    'XT30_R_CAN':      (-84.5, 346.0, -12.0),

    # Left & Right shoulder umbilical entry cleanly into PR #109 shoulder_roll_drum 10x14 mm cable port!
    'L_ARM_UMBILICAL': (160.0,  458.0, -19.5),
    'R_ARM_UMBILICAL': (-160.0, 458.0, -19.5),

    # buck12 board (X=-49..+11, Y=200..285, Z=-54.5..-34.5; headers at Y=275, Z=-36.9, +Z mating)
    'BUCK12_J1_IN':    (-35.5, 274.0, -36.9),
    'BUCK12_J2_JET':   (-18.0, 275.0, -36.9),
    'BUCK12_J3_PI5V':  (-7.0,  275.0, -36.9),
    'BUCK12_J4_FANS':  (4.0,   275.0, -36.9),

    # Pi 5V 6A buck converter (X=20..50, Y=200..245, Z=-54..-36)
    'BUCK5V_IN_12V':   (26.0,  235.0, -36.0),
    'BUCK5V_OUT_5V':   (35.0,  245.0, -45.0),

    # Raspberry Pi 5 + NVMe HAT on modular torso_pi_tray (PCB Y=365.6..367.2, Z=-40.5..+15.5)
    'PI5_GPIO_LINK':   (-30.0, 385.2, -42.5),
    'PI5_GPIO_IMU':    (-10.0, 385.2, -42.5),
    'PI5_USBC_5V':     (-39.5, 369.2,  19.2),
    'PI5_USB_HOST_L':  (35.0,  376.6,   2.0),
    'PI5_USB_HOST_R':  (35.0,  376.6,  -8.0),

    # Jetson Orin Nano on modular torso_jetson_tray (PCB Y=421.0, DC barrel at Z=47.5, Y=431.0)
    'JETSON_DC_12V':   (-40.0, 431.0,  47.5),

    # USB-CAN adapters stacked on torso_pi_tray raised +X wing (X=58..73, Z=-24..+24, L Y=377, R Y=391; +23 mm Pi USB room!)
    'CAN_ADAPT_L':     (65.5,  377.0, -24.0),
    'CAN_ADAPT_R':     (65.5,  391.0, -24.0),
    'CAN_USB_L':       (65.5,  377.0,  24.0),
    'CAN_USB_R':       (65.5,  391.0,  24.0),

    # Inboard roof fans (X=+-56, Z=14, frame Z=-6..+34, Y=495..505) & 2-hole BNO085 IMU at (0, 41.5)
    'FAN_L_PWR':       (48.0,  498.0,  -6.0),
    'FAN_L_TAP':       (40.0,  498.0,  -6.0),
    'FAN_R_PWR':       (-46.0, 498.0,  -6.0),
    'BNO085_I2C':      (0.0,   500.6,  41.5),

    # HS50 brake resistors (X=+-21, Y=468.25 top tabs) & dual-pin Airpax 67L120 thermostats (pins +-2.5 mm about +-21)
    'HS50_L_TAB':      (21.0,  468.25, -81.5),
    'HS50_R_TAB':      (-21.0, 468.25, -81.5),
    'THERM_L_IN':      (23.5,  400.0,  -79.0),
    'THERM_L_OUT':     (18.5,  400.0,  -79.0),
    'THERM_R_IN':      (-18.5, 400.0,  -79.0),
    'THERM_R_OUT':     (-23.5, 400.0,  -79.0),

    # Y=115 6-pin (2x3) Micro-Fit 3.0 pedestal E-stop/Reset quick-disconnect (X=-5.9..+5.9, Y=96..122, Z=-12..-2.1)
    'ESTOP_QD_TOP_L':  (-3.0,  122.0,  -7.0),
    'ESTOP_QD_TOP_R':  (3.0,   122.0,  -7.0),
    'ESTOP_QD_BOT_L':  (-3.0,   96.0,  -7.0),
    'ESTOP_QD_BOT_R':  (3.0,    96.0,  -7.0),

    # Front-pedestal E-stop (X=-20, Y=22, Z=+6.5 rear terminal) & Reset (X=+22, Y=22, Z=+22.5 rear terminal)
    'ESTOP_TERM':      (-20.0,  22.0,   6.5),
    'RESET_TERM':      (22.0,   22.0,  22.5),
}

SUBSYSTEM_COLORS = {
    'power_48v':    (0.86, 0.14, 0.14),
    'arm_power':    (0.92, 0.42, 0.10),
    'brake':        (0.85, 0.65, 0.10),
    'power_12v_5v': (0.18, 0.58, 0.88),
    'safety':       (0.76, 0.18, 0.76),
    'compute_can':  (0.18, 0.72, 0.36),
}

# All 18 fitted Stage 1 circuits from harness_wires.csv + 12 loop/link/inter-board/umbilical runs (30 routes total)
ROUTES = [
    # --- Subsystem 1: 48V Main Pack (8 AWG paired in front service bay) & Waist Reserve + Inline Fuse (power_48v) ---
    dict(
        id='W1', name='pack_pos_8awg', subsystem='power_48v',
        od_mm=7.0, bundle_od_mm=7.0, min_bend_r_mm=19.0,
        from_port='B5_J1_BAT', to_port='XT90S_BAT',
        waypoints=[
            (1.0,  336.0,  69.6),
            (1.0,  302.0,  94.0),
            (-6.0, 236.0,  86.0),
            (-6.0, 198.0,  84.0),
            (-6.0, 152.0,  64.0),
            (-6.0, 152.0, -18.0),
            (-5.0, 159.0, -45.0),
        ],
    ),
    dict(
        id='W2', name='pack_gnd_8awg', subsystem='power_48v',
        od_mm=7.0, bundle_od_mm=7.0, min_bend_r_mm=19.0,
        from_port='B5_J1_GND', to_port='XT90S_GND',
        waypoints=[
            (15.0, 336.0,  69.6),
            (15.0, 302.0,  94.0),
            (10.0, 236.0,  86.0),
            (10.0, 198.0,  84.0),
            (10.0, 152.0,  64.0),
            (10.0, 152.0, -18.0),
            (5.0,  159.0, -45.0),
        ],
    ),
    dict(
        id='W5', name='waist_16awg_pair', subsystem='power_48v',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='B5_J10_WAIST', to_port='W5_FUSE_IN',
        waypoints=[
            (45.0, 228.2,  68.1),
            (45.0, 194.0,  82.0),
            (45.0, 150.0,  80.0),
            (26.0, 136.0,  46.0),
            (26.0, 180.0,   6.0),
            (10.0, 220.0,   6.0),
            (10.0, 250.0,   6.0),
            (42.5, 250.0,   6.0),
            (42.5, 212.0,   6.0),
        ],
    ),
    dict(
        id='W5_LINK', name='waist_fuse_to_xt30', subsystem='power_48v',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='W5_FUSE_OUT', to_port='W5_XT30_IN',
        waypoints=[
            (42.5, 172.0, 6.0),
            (42.5, 168.0, 6.0),
        ],
    ),

    # --- Subsystem 2: Arm Power Pigtails, Fuse->XT30 Links & L/R Moving Arm Umbilicals (arm_power) ---
    dict(
        id='W3', name='l_arm_pigtail_16awg', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='B5_J8_L_ARM', to_port='FUSE_L_IN',
        waypoints=[
            (45.0, 245.7, 68.1),
            (45.0, 282.0, 86.0),
            (84.5, 312.0, 86.0),
            (84.5, 342.0, 74.0),
            (84.5, 342.0, 48.0),
        ],
    ),
    dict(
        id='W3_LINK', name='l_arm_fuse_to_xt30', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='FUSE_L_OUT', to_port='XT30_L_IN',
        waypoints=[
            (84.5, 342.0, 8.0),
            (84.5, 342.0, 4.0),
        ],
    ),
    dict(
        id='W4', name='r_arm_pigtail_16awg', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='B5_J9_R_ARM', to_port='FUSE_R_IN',
        waypoints=[
            (-45.0, 245.7, 68.1),
            (-45.0, 266.0, 82.0),  # Stays +3.2 mm inside seated shell_waist_front below Y=278!
            (-56.0, 294.0, 96.5),  # Steps forward strictly above waist (Y>278), clearing W11 by +2.55 mm!
            (-84.5, 314.0, 90.0),  # Clears seated shell_chest_front by +3.61 mm!
            (-84.5, 342.0, 74.0),
            (-84.5, 342.0, 48.0),
        ],
    ),
    dict(
        id='W4_LINK', name='r_arm_fuse_to_xt30', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.0, min_bend_r_mm=12.5,
        from_port='FUSE_R_OUT', to_port='XT30_R_IN',
        waypoints=[
            (-84.5, 342.0, 8.0),
            (-84.5, 342.0, 4.0),
        ],
    ),
    dict(
        id='W_L_ARM_S0', name='l_arm_trunk_s0_umbilical', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.2, min_bend_r_mm=12.5,
        from_port='XT30_L_OUT', to_port='L_ARM_UMBILICAL',
        waypoints=[
            (84.5,  342.0,  -28.0),
            (84.5,  310.0,  -28.0),
            (20.0,  310.0,  -28.0),
            (20.0,  340.0,  -50.0),  # Dead-center of open step-floor rear cable pass-through!
            (20.0,  425.0,  -50.0),  # Climbs strictly above torso_jetson_tray (Y=417) & forward of HS50_TABS!
            (50.0,  425.0,  -50.0),  # Clears HS50_TABS (|X|=48) before jogging back to Z=-60.2!
            (68.0,  425.0,  -60.2),  # Dead-center through pitch cup tunnel & rear chest armhole!
            (131.5, 425.0,  -60.2),  # Exits straight -Z through collar umbilical arch (+7.9 mm collar clearance)!
            (131.5, 425.0,  -92.0),
            (160.0, 488.0,  -92.0),  # Clears shoulder_roll_cap & sweeps cleanly into PR #109 drum 10x14 cable port!
            (160.0, 488.0,  -19.5),
            (160.0, 458.0,  -19.5),
        ],
    ),
    dict(
        id='W_R_ARM_S0', name='r_arm_trunk_s0_umbilical', subsystem='arm_power',
        od_mm=3.0, bundle_od_mm=6.2, min_bend_r_mm=12.5,
        from_port='XT30_R_OUT', to_port='R_ARM_UMBILICAL',
        waypoints=[
            (-84.5,  342.0,  -28.0),
            (-84.5,  310.0,  -16.0),  # Strictly forward of W17 (Z=-24) & W12 (Z=-28) while crossing to X=-2!
            (-2.0,   310.0,  -16.0),
            (-2.0,   340.0,  -50.0),  # Dead-center of open step-floor slot (clear of W12 -18, W17 -24, W_IMU -10)!
            (-2.0,   425.0,  -50.0),  # Climbs strictly above torso_jetson_tray (Y=417) & forward of HS50_TABS!
            (-50.0,  425.0,  -50.0),  # Clears HS50_TABS (|X|=48) before jogging back to Z=-60.2!
            (-68.0,  425.0,  -60.2),  # Dead-center through pitch cup tunnel & rear chest armhole!
            (-131.5, 425.0,  -60.2),  # Exits straight -Z through collar umbilical arch (+7.9 mm collar clearance)!
            (-131.5, 425.0,  -92.0),
            (-160.0, 488.0,  -92.0),  # Clears mirrored roll cap & sweeps cleanly into drum 10x14 cable port!
            (-160.0, 488.0,  -19.5),
            (-160.0, 458.0,  -19.5),
        ],
    ),

    # --- Subsystem 3: Regenerative Brake Resistor Pairs (brake) ---
    # W9 (J3, X=29) stays at Z=92..86 while W10 (J25, X=37) climbs strictly forward at Z=104..96 (3.40 mm at plugs, 6.72 mm above Y=355)
    dict(
        id='W9', name='brake_pos_x_18awg', subsystem='brake',
        od_mm=2.3, bundle_od_mm=4.6, min_bend_r_mm=9.5,
        from_port='B5_J3_BRAKE_L', to_port='HS50_L_TAB',
        waypoints=[
            (29.0, 335.4,   86.6),
            (29.0, 366.0,   92.0),
            (54.0, 396.0,   86.0),
            (54.0, 468.25,  86.0),
            (54.0, 468.25, -81.5),
            (21.0, 468.25, -81.5),
        ],
    ),
    dict(
        id='W10', name='brake_neg_x_18awg', subsystem='brake',
        od_mm=2.3, bundle_od_mm=4.6, min_bend_r_mm=9.5,
        from_port='B5_J25_BRAKE_R', to_port='HS50_R_TAB',
        waypoints=[
            (37.0,  335.4,   86.6),
            (37.0,  366.0,  104.0),  # Strictly +12 mm forward of W9 (Z=92) before crossing X=29!
            (-54.0, 404.0,   96.0),
            (-54.0, 468.25,  86.0),
            (-54.0, 468.25, -81.5),
            (-21.0, 468.25, -81.5),
        ],
    ),

    # --- Subsystem 4: 12V & 5V Power Distribution + Roof Fan Branch (power_12v_5v) ---
    # W11 routed wide outboard of -X lower truss column (X=-85, 253.4 mm <= 300 mm I2C limit, zero clash)
    dict(
        id='W11', name='buck12_trunk_12x18awg', subsystem='power_12v_5v',
        od_mm=1.9, bundle_od_mm=7.8, min_bend_r_mm=10.5, max_len_mm=300.0,
        from_port='B5_J24_BUCK12', to_port='BUCK12_J1_IN',
        waypoints=[
            (-30.0, 335.4,  80.6),
            (-52.0, 294.0,  86.0),  # Clears W4 by +2.56 mm & passes truss front corner (+0.19 mm full Ø7.8 bundle clearance)
            (-85.0, 290.0,  84.0),  # Wide outboard of -X lower truss column (X=-65) & inside chest front (+6.67 mm)
            (-85.0, 290.0,   6.0),  # Enters wide-open truss side bay (Z=-30..+30)!
            (-35.5, 274.0,   6.0),
            (-35.5, 274.0, -36.9),
        ],
    ),
    dict(
        id='W12', name='jetson_12v_18awg', subsystem='power_12v_5v',
        od_mm=1.9, bundle_od_mm=3.8, min_bend_r_mm=8.0,
        from_port='BUCK12_J2_JET', to_port='JETSON_DC_12V',
        waypoints=[
            (-18.0, 275.0, -36.9),
            (-18.0, 302.0, -24.0),
            (-18.0, 336.0, -45.0),
            (-18.0, 404.0, -45.0),
            (-46.0, 404.0, -32.0),
            (-46.0, 404.0,  82.0),
            (-40.0, 431.0,  82.0),
            (-40.0, 431.0,  47.5),
        ],
    ),
    dict(
        id='W13', name='pi_buck5v_12v_in', subsystem='power_12v_5v',
        od_mm=1.9, bundle_od_mm=3.8, min_bend_r_mm=8.0,
        from_port='BUCK12_J3_PI5V', to_port='BUCK5V_IN_12V',
        waypoints=[
            (-7.0, 275.0, -36.9),
            (-7.0, 260.0, -12.0),
            (26.0, 235.0, -12.0),
            (26.0, 235.0, -36.0),
        ],
    ),
    dict(
        id='W_PI_5V', name='pi5_usbc_5v_out', subsystem='power_12v_5v',
        od_mm=1.9, bundle_od_mm=3.8, min_bend_r_mm=8.0,
        from_port='BUCK5V_OUT_5V', to_port='PI5_USBC_5V',
        waypoints=[
            (35.0,  245.0, -45.0),
            (35.0,  334.0, -45.0),
            (35.0,  334.0,  26.0),
            (-16.0, 334.0,  26.0),
            (-16.0, 386.0,  28.0),
            (-39.5, 386.0,  36.0),
            (-39.5, 369.2,  19.2),
        ],
    ),
    dict(
        id='W14', name='fans_12v_trunk_22awg', subsystem='power_12v_5v',
        od_mm=1.3, bundle_od_mm=2.6, min_bend_r_mm=5.5,
        from_port='BUCK12_J4_FANS', to_port='FAN_L_PWR',
        waypoints=[
            (4.0,  275.0, -36.9),
            (4.0,  298.0, -24.0),
            (12.0, 336.0, -48.0),
            (12.0, 458.0, -48.0),
            (58.0, 458.0, -48.0),  # Strictly below W9 (Y=468.25), forward of HS50_TABS & outboard of baffle!
            (58.0, 458.0, -64.0),
            (58.0, 498.0, -64.0),  # Climbs cleanly behind open roof rear flank (clear of NECK_BOSS!)
            (48.0, 498.0,  -6.0),
        ],
    ),
    dict(
        id='W21', name='fan_branch_right_26awg', subsystem='power_12v_5v',
        od_mm=1.0, bundle_od_mm=2.2, min_bend_r_mm=5.0,
        from_port='FAN_L_TAP', to_port='FAN_R_PWR',
        waypoints=[
            (40.0,  498.0,  -6.0),
            (40.0,  498.0, -42.0),
            (-46.0, 498.0, -42.0),
            (-46.0, 498.0,  -6.0),
        ],
    ),

    # --- Subsystem 5: Closed E-Stop + Series Thermostats NC Safety Loop via Y=115 6-Pin Quick-Disconnect (safety) ---
    dict(
        id='W18', name='estop_nc_out_gh8', subsystem='safety',
        od_mm=1.0, bundle_od_mm=3.4, min_bend_r_mm=5.5,
        from_port='B5_J20_ESTOP', to_port='ESTOP_QD_TOP_L',
        waypoints=[
            (-54.0, 304.2,  67.1),
            (-56.0, 304.2,  46.0),
            (-48.0, 286.0,  16.0),
            (-16.0, 200.0,  16.0),
            (-16.0, 128.0,  -7.0),
            (-3.0,  122.0,  -7.0),
        ],
    ),
    dict(
        id='W18_PED', name='estop_qd_to_switch', subsystem='safety',
        od_mm=1.0, bundle_od_mm=3.4, min_bend_r_mm=5.5,
        from_port='ESTOP_QD_BOT_L', to_port='ESTOP_TERM',
        waypoints=[
            (-3.0,  96.0, -7.0),
            (-20.0, 62.0, -7.0),
            (-20.0, 22.0, -7.0),
            (-20.0, 22.0,  6.5),
        ],
    ),
    dict(
        id='W19', name='estop_to_therm_pos_x', subsystem='safety',
        od_mm=1.1, bundle_od_mm=2.2, min_bend_r_mm=5.0,
        from_port='ESTOP_QD_TOP_R', to_port='THERM_L_IN',
        waypoints=[
            (3.0,  122.0,  -7.0),
            (15.0, 152.0, -28.0),
            (15.0, 326.0, -28.0),
            (24.0, 350.0, -48.0),
            (24.0, 376.0, -48.0),
            (54.0, 376.0, -52.0),  # Strictly forward of recessed HS50_TABS (Z=-65..-55, |X|=36..48)!
            (54.0, 384.0, -90.0),
            (23.5, 384.0, -90.0),
            (23.5, 400.0, -90.0),
            (23.5, 400.0, -79.0),
        ],
    ),
    dict(
        id='W20', name='therm_pos_to_neg_x', subsystem='safety',
        od_mm=1.1, bundle_od_mm=2.2, min_bend_r_mm=5.0,
        from_port='THERM_L_OUT', to_port='THERM_R_IN',
        waypoints=[
            (18.5,  400.0, -79.0),
            (18.5,  400.0, -94.0),
            (12.0,  386.0, -94.0),
            (-12.0, 386.0, -94.0),
            (-18.5, 400.0, -94.0),
            (-18.5, 400.0, -79.0),
        ],
    ),
    dict(
        id='W18_RET', name='therm_neg_x_return_to_j20', subsystem='safety',
        od_mm=1.1, bundle_od_mm=2.2, min_bend_r_mm=5.0,
        from_port='THERM_R_OUT', to_port='B5_J20_ESTOP',
        waypoints=[
            (-23.5, 400.0, -79.0),
            (-23.5, 400.0, -90.0),
            (-54.0, 380.0, -90.0),
            (-54.0, 376.0, -51.0),  # Strictly forward of recessed HS50_TABS (Z=-65..-55)!
            (-28.0, 376.0, -47.0),
            (-28.0, 356.0, -47.0),
            (-28.0, 326.0, -47.0),
            (-52.0, 316.0,  16.0),
            (-58.0, 316.0,  50.0),
            (-54.0, 304.2,  67.1),
        ],
    ),
    dict(
        id='W18_RST', name='reset_btn_branch_gh8', subsystem='safety',
        od_mm=1.0, bundle_od_mm=2.2, min_bend_r_mm=5.0,
        from_port='ESTOP_QD_BOT_R', to_port='RESET_TERM',
        waypoints=[
            (3.0,  96.0, -7.0),
            (22.0, 62.0, -7.0),
            (22.0, 22.0, -7.0),
            (22.0, 22.0, 22.5),
        ],
    ),

    # --- Subsystem 6: Compute, IMU, USB-CAN Host Links & Arm CAN Pairs (compute_can) ---
    dict(
        id='W17', name='pi_link_gh8_26awg', subsystem='compute_can',
        od_mm=1.0, bundle_od_mm=3.6, min_bend_r_mm=6.0,
        from_port='B5_J21_PI_LINK', to_port='PI5_GPIO_LINK',
        waypoints=[
            (-31.0, 167.0,  67.1),
            (-31.0, 152.0,  56.0),
            (-24.0, 152.0, -24.0),
            (-24.0, 324.0, -24.0),
            (-24.0, 344.0, -48.0),
            (-24.0, 376.0, -48.0),
            (-30.0, 385.2, -42.5),
        ],
    ),
    dict(
        id='W22', name='l_arm_can_28awg', subsystem='compute_can',
        od_mm=1.2, bundle_od_mm=2.4, min_bend_r_mm=5.5,
        from_port='CAN_ADAPT_L', to_port='XT30_L_CAN',
        waypoints=[
            (65.5, 377.0, -24.0),
            (65.5, 370.0, -48.0),  # 6 mm below W19 (Y=376)!
            (28.0, 370.0, -51.0),
            (28.0, 324.0, -51.0),  # Drops cleanly through rear slot strictly behind W_PI_5V (Z=-45)!
            (46.0, 324.0, -51.0),  # Stays behind W_PI_5V (X=35, Z=-45) before sweeping forward!
            (68.0, 324.0, -12.0),
            (98.0, 324.0, -12.0),
            (98.0, 348.0, -12.0),
            (84.5, 346.0, -12.0),  # Mirrors W23 clean outboard approach to XT30_L_CAN!
        ],
    ),
    dict(
        id='W23', name='r_arm_can_28awg', subsystem='compute_can',
        od_mm=1.2, bundle_od_mm=2.4, min_bend_r_mm=5.5,
        from_port='CAN_ADAPT_R', to_port='XT30_R_CAN',
        waypoints=[
            (65.5,  391.0, -24.0),
            (65.5,  394.0, -46.0),
            (32.0,  394.0, -54.5),  # Strictly inboard of +X HS50_TABS (|X|=36) & behind W12 (-45) / W_R_ARM_S0 (-50)!
            (-34.0, 394.0, -54.5),
            (-34.0, 366.0, -52.5),
            (-34.0, 324.0, -51.0),
            (-68.0, 324.0, -12.0),
            (-98.0, 324.0, -12.0),
            (-98.0, 348.0, -12.0),
            (-84.5, 346.0, -12.0),
        ],
    ),
    dict(
        id='W_USB_CAN_L', name='pi5_to_usb_can_left', subsystem='compute_can',
        od_mm=1.5, bundle_od_mm=3.4, min_bend_r_mm=7.0,
        from_port='PI5_USB_HOST_L', to_port='CAN_USB_L',
        waypoints=[
            (35.0, 376.6,  2.0),
            (50.0, 376.6,  2.0),   # 15 mm straight +X USB-A plug exit across open 23 mm Pi-to-CAN bay!
            (50.0, 377.0, 42.0),
            (65.5, 377.0, 42.0),
            (65.5, 377.0, 24.0),
        ],
    ),
    dict(
        id='W_USB_CAN_R', name='pi5_to_usb_can_right', subsystem='compute_can',
        od_mm=1.5, bundle_od_mm=3.4, min_bend_r_mm=7.0,
        from_port='PI5_USB_HOST_R', to_port='CAN_USB_R',
        waypoints=[
            (35.0, 376.6, -8.0),
            (50.0, 376.6, -8.0),   # 15 mm straight +X USB-A plug exit across open 23 mm Pi-to-CAN bay!
            (50.0, 391.0, 42.0),
            (65.5, 391.0, 42.0),
            (65.5, 391.0, 24.0),
        ],
    ),
    dict(
        id='W_IMU', name='bno085_i2c_28awg', subsystem='compute_can',
        od_mm=1.0, bundle_od_mm=2.5, min_bend_r_mm=5.5,
        from_port='BNO085_I2C', to_port='PI5_GPIO_IMU',
        waypoints=[
            (0.0,   500.6,  41.5),
            (0.0,   514.0,  41.5),
            (-3.0,  514.0,   3.0),
            (-3.0,  472.0,   3.0),  # Passes cleanly through Ø26 NECK_BOSS bore
            (6.0,   472.0, -50.0),  # Drops in wide-open gap between W_R_ARM_S0 (X=-2) & W_L_ARM_S0 (X=+20)!
            (6.0,   404.0, -50.0),
            (6.0,   385.2, -42.5),  # Steps forward to Z=-42.5 strictly before crossing X=-2 (W_R_ARM_S0)!
            (-10.0, 385.2, -42.5),
        ],
    ),
]


def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def route_length_mm(route):
    pts = route['waypoints']
    return sum(_dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def min_effective_bend_r(route):
    pts = route['waypoints']
    if len(pts) <= 2:
        return route['min_bend_r_mm']
    best = float('inf')
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        v1 = [a[k] - b[k] for k in range(3)]
        v2 = [c[k] - b[k] for k in range(3)]
        l1 = math.sqrt(sum(x * x for x in v1))
        l2 = math.sqrt(sum(x * x for x in v2))
        dot = max(-0.9999, min(0.9999, sum(v1[k] * v2[k] for k in range(3)) / (l1 * l2)))
        theta = math.acos(dot)
        if theta > math.radians(176.0) or theta < math.radians(4.0):
            continue
        half = theta / 2.0
        d = min(route['min_bend_r_mm'] / math.tan(half), 0.42 * min(l1, l2))
        r_eff = d * math.tan(half)
        best = min(best, r_eff)
    return best if best < float('inf') else route['min_bend_r_mm']


REQUIRED_AUX_ROUTES = {
    'W3_LINK', 'W4_LINK', 'W5_LINK',
    'W_L_ARM_S0', 'W_R_ARM_S0',
    'W_PI_5V', 'W18_PED', 'W18_RET', 'W18_RST',
    'W_USB_CAN_L', 'W_USB_CAN_R', 'W_IMU',
}

REQUIRED_SAFETY_CHAIN = {
    'W18':     ('B5_J20_ESTOP',   'ESTOP_QD_TOP_L'),
    'W18_PED': ('ESTOP_QD_BOT_L', 'ESTOP_TERM'),
    'W19':     ('ESTOP_QD_TOP_R', 'THERM_L_IN'),
    'W20':     ('THERM_L_OUT',    'THERM_R_IN'),
    'W18_RET': ('THERM_R_OUT',    'B5_J20_ESTOP'),
    'W18_RST': ('ESTOP_QD_BOT_R', 'RESET_TERM'),
}


# Rev B6.1 board-local leads fitted directly on power_board_revb (not inter-board torso harness runs)
BOARD_LOCAL_CSV_IDS = {
    'W24',  # 22 AWG heatsink ground bleed lead (J27.1 solder pad -> HS2 M3 heatsink screw on power board)
}


def verify_spec():
    fitted_csv_ids = set()
    with open(HARNESS_WIRES_CSV, newline='') as f:
        for row in csv.DictReader(f):
            if row['status'].strip() == 'fitted':
                fitted_csv_ids.add(row['id'].strip())
    route_by_id = {r['id']: r for r in ROUTES}
    assert len(route_by_id) == len(ROUTES), 'Duplicate route IDs in ROUTES!'
    route_ids = set(route_by_id.keys())
    missing = sorted(fitted_csv_ids - route_ids - BOARD_LOCAL_CSV_IDS)
    assert not missing, f'Missing fitted harness_wires.csv circuits: {missing}'
    missing_aux = sorted(REQUIRED_AUX_ROUTES - route_ids)
    assert not missing_aux, f'Missing required loop/link/inter-board/umbilical routes: {missing_aux}'
    for rid, (fp, tp) in REQUIRED_SAFETY_CHAIN.items():
        r = route_by_id[rid]
        assert (r['from_port'], r['to_port']) == (fp, tp), (
            f'Safety loop route {rid} ports {(r["from_port"], r["to_port"])} != expected {(fp, tp)}'
        )

    total_len = 0.0
    for r in ROUTES:
        pts = r['waypoints']
        assert len(pts) >= 2, f"{r['id']} has < 2 waypoints"
        min_req_inner = 15.0 if r['od_mm'] >= 7.0 else 3.0 * r['od_mm']
        eff_r = min_effective_bend_r(r)
        inner_r = eff_r - 0.5 * r['bundle_od_mm']
        assert inner_r >= min_req_inner - 0.05, (
            f"{r['id']} inner bend R {inner_r:.2f} (center {eff_r:.2f} - od/2 {0.5*r['bundle_od_mm']:.2f}) "
            f"< required {min_req_inner:.2f}"
        )
        p0 = PORTS[r['from_port']]
        p1 = PORTS[r['to_port']]
        assert _dist(pts[0], p0) <= 3.0, f"{r['id']} start {pts[0]} > 3 mm from {r['from_port']} {p0}"
        assert _dist(pts[-1], p1) <= 3.0, f"{r['id']} end {pts[-1]} > 3 mm from {r['to_port']} {p1}"
        for i in range(len(pts) - 1):
            seg = _dist(pts[i], pts[i + 1])
            assert seg >= 2.0, f"{r['id']} segment {i} too short ({seg:.2f} mm)"
        r_len = route_length_mm(r)
        if 'max_len_mm' in r:
            assert r_len <= r['max_len_mm'], f"{r['id']} length {r_len:.1f} mm > max {r['max_len_mm']:.1f} mm"
        total_len += r_len

    print(
        f'HARNESS SPEC VERIFIED: {len(ROUTES)} routes '
        f'({len(fitted_csv_ids)}/18 fitted CSV circuits + {len(ROUTES) - len(fitted_csv_ids)} loop/link/inter-board/umbilical runs), '
        f'all true inner bend radii >= required, {len(PORTS)} ports, total length {total_len:.0f} mm'
    )


if __name__ == '__main__':
    verify_spec()

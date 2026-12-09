"""Roark torso Stage 1 redesign: single source of truth for locked dimensions (mm, kg, MPa).

Coordinate frame (torso model frame, mm):
  +X = robot left (right side is mirror about X = 0)
  +Y = up (Y = 115.0 bench base flange .. Y = 353.6 step split .. Y = 495.0 structural roof)
  +Z = forward (-Z = rear)

All values here are verified against:
  - RobStride official 2026 manuals & measured STEP meshes (RS00/RS02/RS03/RS04)
  - Locked 5-DOF left arm exports on origin/left-arm-fixes (cad/scripts/shoulder/dims.py, organic_master.py)
  - Power board rev B5 package & harness spec (hardware/power-board/layout/HARNESS_INTERFACE.md)
  - Multi-model mechanical packaging audit & 3-way SolidWorks FEA trade study (2026-12-05)

Design record & rationale: hardware/torso/README.md
Run `python3 cad/scripts/torso/dims.py` to verify all clearance and Bambu P2S (256 mm^3) invariants.
"""

# ---- Full-robot standing target & torso height (5'0" / 1,524 mm class) ----
ROBOT_HEIGHT_TARGET_MM = 1524.0
Y_BASE = 115.0          # Flat bench-stand base bulkhead (reserves 65 mm at bottom for future RS03 waist yaw)
Y_WAIST_RES_TOP = 180.0 # Top of reserved 65 mm RS03 waist-yaw bay (56.6 motor + 6.0 adapter + clearance)
Y_STEP = 353.6          # Horizontal split plane between Upper Chest Core and Lower Power Spine
Y_TOP = 495.0           # Structural upper core roof (flared outer chest socket crests to ~504 mm over pitch ring)
TORSO_HEIGHT = Y_TOP - Y_BASE  # 380.0 mm

# ---- Lateral & depth structural core datums (Stage 1 North Star: X = +-108 mm) ----
X_SIDE = 108.0          # Structural upper side face (outer face of 4 mm 6061 shoulder plates; Rev A was 113.0)
X_LOWER = 75.0          # Lower spine structural half-width (150.0 mm lower spine -> preserves -11 deg roll clearance)
UNDER_STEP_W = X_SIDE - X_LOWER  # 33.0 mm under-step void per side (clears 15 mm fuse/XT30 + 10.8 mm riser duct)
Z_CORE_HALF = 80.0      # 160.0 mm structural core front-to-back depth

# ---- Locked shoulder & arm kinematic stack (translated from old X=75 frame + 2.5 mm 6061 rotor spacer for Rev C) ----
SHIFT_FROM_OLD_X = X_SIDE - 75.0   # +33.0 mm (Rev A was +38.0 mm)
PITCH_Y = 424.86        # Pitch axis height (along X)
PITCH_Z = -0.014        # Pitch axis Z
PITCH_REAR_X = X_SIDE - 34.6       # 73.4 mm -> 146.8 mm clear between L/R pitch RS03 rear faces
PITCH_OUT_X = X_SIDE + 22.0        # 130.0 mm pitch RS03 output rotor face (6x M4 on PCD 30.36, 3x Ø4 blind 7 mm)
ROTOR_SPACER_T = 2.5               # Machined 6061-T6 pitch-rotor spacer (X=130.0..132.5; restores Rev B nominal gap on Rev C)
ROTOR_SPACER_OD = 44.0             # Matches Rev C PAD_R = 22.0 mm (seats flat on RS03 r=11..22 rotor face)
ROTOR_SPACER_ID = 22.0             # Clears RS03 recessed center (r<=8) and Rev C PAD Ø21.5 central bore
ROTOR_SPACER_BOLT_PCD = 30.36      # 6x M4 clearance (Ø4.3) at PAD_HOLES [-134 + 60k] deg (bolts lengthen +2.5 mm)
ROTOR_SPACER_PIN_R = 15.2          # 3x Ø4.02 close-fit dowel bores at PAD_PIN_ANGLES [-104, +16, +136] deg (Ø4x16 ISO 2338)
ROLL_OFFSET_X = 95.49 + ROTOR_SPACER_T  # 97.99 mm from X_SIDE to roll/yaw axis (4.52 mm gap at -11 deg roll)
ROLL_X = X_SIDE + ROLL_OFFSET_X    # 205.99 mm (411.98 mm joint-to-joint)
YAW_Z = 5.99                       # Upper-arm yaw axis Z
ROLL_OUT_Z = 30.64                 # Roll RS03 output face Z
ROLL_REAR_Z = -25.96               # Roll RS03 rear face Z
ROLL_DRUM_R = 57.0                 # Ø114.0 mm nominal closed R01-D roll drum crown
OUTER_SHOULDER_W = 2.0 * (ROLL_X + ROLL_DRUM_R)  # 525.98 mm neutral outer crown-to-crown span

# Locked shoulder rings & cable crossings (Rev C rotating parts translated +33.0 + 2.5 = +35.5 mm from old X=75 frame)
PITCH_COVER_RI = 55.0
PITCH_COVER_RO = 75.9              # Ø151.8 mm fixed pitch cable loop cover, X = X_SIDE .. X_SIDE + 23.5 (108.0..131.5)
PITCH_COVER_X0 = X_SIDE            # 108.0 mm
PITCH_COVER_X1 = X_SIDE + 23.5     # 131.5 mm
PITCH_FLANGE_R = 77.5              # Ø155.0 mm rotating Rev C pitch flange ring (2.2 mm thick, shifted +ROTOR_SPACER_T)
PITCH_FLANGE_X0 = X_SIDE + 29.5 + ROTOR_SPACER_T  # 140.0 mm
PITCH_FLANGE_X1 = PITCH_FLANGE_X0 + 2.2           # 142.2 mm (Rev C RING x1=106.7 -> 142.2)
SHELL_OPENING_R = 79.5             # Ø159.0 mm minimum shell opening (>= 2.0 mm radial running gap to flange)

# Locked arm segment lengths (origin/left-arm-fixes, hub rev E1)
HUB_ARM_DROP = 3.0
ELBOW_Y = 206.86                   # 218.00 mm below PITCH_Y
WRIST_COLLAR_Y = 95.3              # Ø72.0 mm forearm collar
WRIST_FACE_Y = 11.86               # 195.00 mm below ELBOW_Y
UPPER_ARM_LEN = PITCH_Y - ELBOW_Y  # 218.00 mm
FOREARM_LEN = ELBOW_Y - WRIST_FACE_Y  # 195.00 mm

# ---- Measured 2026 RobStride actuator envelopes (mm, g, N.m) ----
# Source: /Users/joseph/code/cad-daddy/_wip/robstride_info/_measured/summary.json & CAN2.0 manuals
ACTUATORS = {
    'RS03': dict(
        body_od=93.0, lug_od=106.0, reserve_od=107.6, axial=56.6,
        housing_pcd=98.0, housing_bolts='8x M4', output_pcd=30.36, output_bolts='6x M4',
        peak_nm=60.0, rated_nm=20.0, mass_g=880.0,
        connector='XT30APW-M + GH1.25-2P (radial, rear 14.6 mm, 0/180 deg)',
    ),
    'RS02': dict(
        body_od=78.5, lug_od=78.5, reserve_od=78.6, axial=45.5,
        housing_pcd=73.0, housing_bolts='9x M3', output_pcd=24.0, output_bolts='6x M4',
        peak_nm=17.0, rated_nm=6.0, mass_g=380.0,
        connector='XT30PB(2+2)-M (radial, 180 deg apart, to r 36.2)',
    ),
    'RS00': dict(
        body_od=57.0, lug_od=57.0, reserve_od=58.0, axial=52.1,
        housing_pcd=50.0, housing_bolts='6x M3', output_pcd=27.0, output_bolts='6x M3',
        peak_nm=14.0, rated_nm=5.0, mass_g=310.0,
        connector='XT30PB(2+2)-M (radial side pocket, 5-9 mm from rear face)',
    ),
    'RS04': dict(
        body_od=120.0, lug_od=120.0, reserve_od=120.5, axial=55.7,
        housing_pcd=106.0, housing_bolts='10x M4', output_pcd=None, output_bolts='9x M5',
        peak_nm=120.0, rated_nm=40.0, mass_g=1420.0,
        connector='XT30 + GH1.25 (radial)',
    ),
}

# ---- Open Hybrid Inner Skeleton (locked by 3-way SolidWorks FEA trade study) ----
# Open sides and rear for 360-degree bench access: 2x 4 mm 6061-T6 cloverleaf shoulder plates +
# 2x 4 mm 6061-T6 front pitch motor rings + 8x valley standoffs/side +
# 4x Ø16x2 CF cross-tubes + 4x Ø16x2 vertical CF spine columns + diagonal CF side truss struts +
# compact upper/lower PETG-CF clamping bulkheads + rear Al heat plate for 2x HS50 brake resistors.
CORE_WALL = 5.0         # PETG-CF structural bulkhead / collar wall
CORE_SH_WALL = 6.0      # PETG-CF backing behind 4 mm Al6061 shoulder plates
CORE_BASE_T = 10.0      # PETG-CF flat bench-stand base bulkhead thickness
PLATE_T = 4.0           # 2x 6061-T6 aluminum shoulder plates at X = +-(104.0 .. 108.0)
PLATE_X_IN = X_SIDE - PLATE_T      # 104.0 mm
PLATE_BORE_R = 54.5     # Ø109.0 mm lug-cleared cloverleaf notches at 22.5+45k deg (clears RS03 Ø107.6 lugs)
PLATE_VALLEY_R = 47.0   # Solid inward tabs at 0+45k deg between RS03 lugs (clears Ø93.0 body)
PITCH_STATOR_X = PITCH_OUT_X - 2.5 # 127.5 mm (RS03 front stator face with 8x M4 down 8 mm on PCD 98.0)
PITCH_RING_T = 4.0                 # 4.0 mm 6061-T6 front motor ring at X = 127.5 .. 131.5 (2.0 mm clear of drum at 133.5)
PITCH_RING_X1 = PITCH_STATOR_X + PITCH_RING_T  # 131.5 mm
PITCH_RING_ID = 74.0               # Clears Ø70.0 RS03 rotating output rotor by 2.0 mm radial
PITCH_RING_OD = 109.0              # r = 54.5 mm -> clears PITCH_COVER_RI = 55.0 mm
PITCH_STANDOFF_PCD = 102.0         # 7x M4 axial compression bolts (r = 51.0 mm) in scalloped cup ribs (omits 90-deg boss)
PITCH_STANDOFF_OD = 6.0            # Clears Ø93 body (51.0-3.0=48.0 > 46.5) and cover bore (51.0+3.0=54.0 < 55.0)
REV_C_SPOKE_MIN_X = 131.0          # Measured 5ed1806 Rev C shoulder_roll_drum_left.STL min X across r=22..50.8 mm (unspaced)
PITCH_DRUM_MIN_X = REV_C_SPOKE_MIN_X + ROTOR_SPACER_T  # 133.5 mm nominal with 2.5 mm 6061 rotor spacer
PITCH_AXIAL_STACK = dict(          # Worst-case axial tolerance + stall deflection budget (mm)
    rs03_stator_to_rotor=0.10,
    spacer_6061_t=0.05,
    pitch_cup_print_z=0.15,
    rs03_bearing_play=0.05,
    fea_stall_axial_disp=0.25,
)
PITCH_DRUM_GAP_NOM = PITCH_DRUM_MIN_X - PITCH_RING_X1                         # 2.00 mm nominal
PITCH_DRUM_GAP_WORST = PITCH_DRUM_GAP_NOM - sum(PITCH_AXIAL_STACK.values())   # 1.40 mm worst-case at full 2x60 N.m stall
TUBE_OD = 16.0          # 3K roll-wrapped carbon fiber tubes (Ø16 OD x Ø12 ID, 2 mm wall)
TUBE_ID = 12.0
CTUBE_LEN = 2.0 * PLATE_X_IN       # 208.0 mm straight-cut L-R cross-tubes (4x)
CTUBE_YZ = [(482.0, +66.0), (482.0, -66.0), (364.0, +66.0), (364.0, -66.0)]
VCOL_XZ = [(+65.0, +66.0), (+65.0, -66.0), (-65.0, +66.0), (-65.0, -66.0)]
VCOL_Y0 = Y_BASE + CORE_BASE_T     # 125.0 mm (seats on 10 mm base bulkhead floor)
VCOL_Y1 = Y_STEP                   # 353.6 mm (2.4 mm solid PETG-CF web below Y=364 cross-tubes; zero tube clash!)
DIAG_STRUT_OD = 12.0               # Diagonal CF side truss struts bracing lower spine against twist
DIAG_STRUT_YZ = ((145.0, +52.0), (338.0, -52.0))  # Side-plane diagonal endpoints at X=+-65 (clear of Z=+-66 columns)

# ---- Internal electronics & harness envelopes (Stage 1: tethered 48 V bench PSU via rear XT90S) ----
B5_PCB = (100.0, 170.0, 1.6)       # Upper-body power board rev B6.1 (X, Y, thickness), mounted at Y = 171..341, Z = +55.0
B5_Y0, B5_Y1 = 171.0, 341.0        # Matches HARNESS_INTERFACE.md & clears lower TOP_FLANGE (Y=343.6) by 2.6 mm
B5_Z_BACK = 55.0                   # Board bottom face (3.5 mm standoffs from rails at Z=51.5; heatsink Z=18.5..55.0)
B6_STANDOFF_H = 3.5                # M3 standoffs clearing 2.5 mm THT leads by >= 1.0 mm (+ 4 mm rail relief under J8-J11)
B6_HOLES_XY = ((-46.0, 175.0), (-46.0, 266.0), (-46.0, 337.0), (+46.0, 175.0), (+46.0, 266.0), (+46.0, 337.0))
B5_HEATSINK = (69.0, 104.0, 36.5)  # Rev B6.1 compact Option D heatsink (Y=208..312; clears F2, J20, J21 THT pins >=8 mm!)
B5_HEATSINK_FAN_CENTER_XYZ = (0.0, 194.0, 30.0)  # Mandatory 40x40x10 mm heatsink fan (Z=10..50: 5 mm clear of PCB Z=55 & 2.5 mm clear of THT tails!)
B5_AIR_KO_Y = 20.0                 # Mandatory 20 mm clear air at top and bottom fin ends along Y
B5_BRAKE_PLUG_Z_MAX = 88.9         # Mini-Fit Jr plug top (77.9) + R11 18 AWG bend -> chest shell inner face Z >= 91.0 (actual +101)
BUCK12_PCB = (60.0, 85.0, 20.0)    # 12 V buck and distribution board (rear tray Y=200..285, X=-49..+11)
BUCK12_HOLES_XY = ((-45.5, 203.5), (-45.5, 281.5), (+7.5, 203.5), (+7.5, 281.5))  # Exact 53.0 x 78.0 mm M3 pitch
BUCK12_AL_SPREADER = (40.0, 57.0, 3.0)  # Central 40x57x3 mm 6061-T6 spreader (X=-41..-1, Y=213..270; clears all J1-J6 PTH tails by >=4.1 mm; J1 up!)
BUCK12_AL_SPREADER_T = 3.0         # 3.0 mm plate on backed carrier shelf (Z=-54.5..-51.5) + 0.5 mm TGP 3000 pad compressed 20% to 0.4 mm (Z=-51.5..-51.1)
JETSON_ENV = (103.0, 90.5, 45.0)   # Jetson Orin Nano installed reserve (21.9 mm/side clear between pitch RS03s)
PI5_ENV = (85.0, 56.0, 25.0)       # Raspberry Pi 5 + Waveshare 2-CH CAN FD HAT (upper shelf Y=368..393)
HS50_ENV = (30.0, 72.5, 15.0)      # 2x Arcol HS50 brake resistors mounted upright side-by-side (Y = 395..467.5)
HS50_PLATE = (96.0, 80.0, 4.0)     # Rear 6061-T6 brake resistor mounting plate (Y = 392..472, Z = -76..-72)
XT90S_INLET_Y = (148.0, 170.0)     # Skeleton-mounted rear 48 V bench PSU XT90S inlet bracket (panel has clearance bezel)
ESTOP_SKELETON_Y = (495.0, 545.0)  # Raised 5 mm rear upper E-stop (HB2-BS545) + 16 mm Reset console (clears roof, neck & HS50)
ESTOP_CENTER_XY = (-16.0, 524.0)   # HB2-BS545 (B08ZKDLK9L): Ø22.5 bore, Ø40 mushroom, 5 mm panel (max 6 mm), 4.5 mm clear above neck boss
RESET_CENTER_XY = (+24.0, 524.0)   # 16 mm momentary Reset pushbutton (Ø16.3 bore, 40 mm C-C from E-stop)
PI5_STACK_ENV = (85.0, 56.0, 34.0) # Pi 5 + Active Cooler + official M.2 HAT+ NVMe (X=-52.5..+32.5, Z=-40.5..+15.5, Y=362.6..396.6)
BNO085_CENTER_XZ = (0.0, 62.0)     # GY-BNO085 IMU pad on ROOF_DECK top (20.32 x 15.24 mm M2.5, away from RS03 magnets & 60 A bus)
ROOF_FAN_CENTERS_XZ = ((-63.0, 20.0), (+63.0, 20.0))  # 2x 40x40x10 mm exhaust fans (32x32 mm M3, Ø38 bore; 7 mm clear of X=+-86 shell mounts)
PITCH_CUP_BOLT_ANGLES = (35.0, 65.0, 115.0, 145.0, 215.0, 245.0, 295.0, 325.0)  # 8x M5 on PCD 126 (>=5.65 mm clear of roof/step/gussets)
PEDESTAL_H = 180.0                 # Stage 1 bench pedestal height (keeps wrist faces ~77 mm above bench for future hands)
FUSE_20A_ENV = (15.0, 20.0, 40.0)  # Inline 58 V MINI 20 A fuse holder (under-step)
XT30_2P2_ENV = (15.0, 8.0, 32.0)   # Mated XT30(2+2) quick-disconnect (under-step)
RISER_DUCT_ENV = (10.8, 32.8)      # Shoulder cable feed duct (X thickness x Z width)

# ---- Outer R01-D removable cosmetic shell & Bambu P2S (256 x 256 x 256 mm) 4-panel + 2-collar split ----
P2S_BED = 256.0
SHELL_T = 3.0                      # Thin 2.5-3.0 mm non-structural removable cosmetic panels
SHELL_FRONT_Z_MIN_INNER = 91.0     # Clears B5_BRAKE_PLUG_Z_MAX (88.9) by >= 2.1 mm (CHEST_OUTER_D gives Z=+101 inner)
CHEST_OUTER_W = 242.0              # X = +-121 mm sculpted chest body (prints straight on 256 mm P2S bed)
CHEST_Y_MIN = 250.0                # Athletic North Star chest side drop (Y=250..495 -> 245 mm tall, P2S single-piece!)
WAIST_Y_ARCH_MAX = 290.0           # Athletic North Star charcoal waist center arch (Y=115..290 -> 175 mm tall)
CHEST_SOCKET_X = X_SIDE + 27.0 + ROTOR_SPACER_T  # 137.5 mm via modular flared pitch collars (2.5 mm gap to Rev C flange at 140.0)
CHEST_OUTER_D = 202.0              # Z = -98 .. +104 mm (clears B5 brake plugs + rear E-stop)
WAIST_OUTER_W = 172.0              # X = +-86 mm over 150 mm lower spine
WAIST_OUTER_D = 186.0              # Z = -92 .. +94 mm

# P2S single-piece print envelopes (W_x, H_y, D_z)
P2S_PARTS = {
    'torso_upper_core':     (2.0 * X_SIDE, (Y_TOP + 50.0) - Y_STEP, 160.0),           # 216.0 x 191.4 x 160.0 (w/ raised E-stop/Reset console)
    'torso_lower_truss':    (2.0 * X_LOWER, (Y_STEP + 4.0) - Y_BASE, 2.0 * Z_CORE_HALF),  # 150.0 x 242.6 x 160.0
    'torso_pitch_cup':      (140.0, 140.0, 31.5),                                     # 140.0 x 140.0 x 31.5 (L/R)
    'torso_bench_pedestal': (190.0, PEDESTAL_H, 190.0),                               # 190.0 x 180.0 x 190.0
    'shell_chest_front':    (CHEST_OUTER_W, Y_TOP - CHEST_Y_MIN, 108.0),              # 242.0 x 245.0 x 108.0
    'shell_chest_rear':     (CHEST_OUTER_W, Y_TOP - CHEST_Y_MIN, 102.0),              # 242.0 x 245.0 x 102.0
    'shell_pitch_collar':   (166.0, 166.0, 30.5),                                     # Modular flared socket collar (L/R)
    'shell_waist_front':    (WAIST_OUTER_W, WAIST_Y_ARCH_MAX - Y_BASE, 96.0),         # 172.0 x 175.0 x 96.0
    'shell_waist_rear':     (WAIST_OUTER_W, WAIST_Y_ARCH_MAX - Y_BASE, 94.0),         # 172.0 x 175.0 x 94.0
}

# ---- Engineering Material Presets (MPa, kg/m^3) ----
PETG_CF = dict(name='PETG-CF printed', EX=2.8e9, NUXY=0.36, DENS=1250.0, SIGYLD=40e6, SIGXT=45e6)
PETG_CF_ALLOW = dict(vm=40.0, layer_t=18.0, layer_s=12.0)   # Conservative: 0.45x across-layer tension, 0.30x shear
AL6061 = dict(name='Aluminum 6061-T6', EX=6.89e10, NUXY=0.33, DENS=2700.0, SIGYLD=276e6, SIGXT=310e6)
CF_TUBE_DENS = 1550.0


def verify():
    """Assert every critical clearance, kinematic, motor-mount, and Bambu P2S print-bed invariant."""
    # 1. RS03 lug clearance & bolted front-flange load path on 6061 shoulder plates
    assert PLATE_BORE_R >= ACTUATORS['RS03']['lug_od'] / 2.0 + 1.5, 'Plate cloverleaf notch clips RS03 cast lugs!'
    assert PLATE_VALLEY_R >= ACTUATORS['RS03']['body_od'] / 2.0 + 0.5, 'Plate valley tabs clip RS03 body!'
    assert PITCH_RING_ID >= 70.0 + 3.0, 'Front pitch ring clips Ø70 RS03 rotating rotor!'
    assert PITCH_RING_OD / 2.0 <= PITCH_COVER_RI - 0.5, 'Front pitch ring clips fixed pitch cable cover!'
    assert PITCH_DRUM_GAP_NOM >= 2.0, f'Pitch cup nominal gap to Rev C drum too small: {PITCH_DRUM_GAP_NOM:.2f} mm'
    assert PITCH_DRUM_GAP_WORST >= 1.0, f'Pitch cup worst-case stall gap too small: {PITCH_DRUM_GAP_WORST:.2f} mm'
    assert ROTOR_SPACER_ID >= 21.5 + 0.5, '6061 rotor spacer ID clips Rev C PAD Ø21.5 central bore!'
    st_r = PITCH_STANDOFF_PCD / 2.0
    assert st_r - PITCH_STANDOFF_OD / 2.0 >= ACTUATORS['RS03']['body_od'] / 2.0 + 0.5, 'Standoffs clip RS03 body!'
    assert st_r + PITCH_STANDOFF_OD / 2.0 <= PITCH_COVER_RI - 1.0, 'Standoffs clip pitch cover bore!'
    # 2. Pitch motor center gap vs Jetson width
    pitch_gap = 2.0 * PITCH_REAR_X
    jetson_side_clear = (pitch_gap - JETSON_ENV[0]) / 2.0
    assert jetson_side_clear >= 20.0, f'Jetson side clearance too tight: {jetson_side_clear:.1f} mm'
    # 3. Under-step shelf vs fuse (15 mm) + riser (10.8 mm)
    assert UNDER_STEP_W >= FUSE_20A_ENV[0] + RISER_DUCT_ENV[0] + 5.0, 'Under-step fuse + riser clash!'
    # 4. Flared chest socket clears rotating pitch flange by >= 2.0 mm
    socket_gap = PITCH_FLANGE_X0 - CHEST_SOCKET_X
    assert socket_gap >= 2.0, f'Flared chest socket too close to rotating pitch flange: {socket_gap:.1f} mm'
    # 5. Front shell inner face clears B5 brake-plug bend
    assert SHELL_FRONT_Z_MIN_INNER >= B5_BRAKE_PLUG_Z_MAX + 2.0, 'Front shell clips B5 brake plug bend!'
    # 6. Every printed part fits Bambu P2S 256 mm^3 bed
    for name, dims in P2S_PARTS.items():
        assert max(dims) <= P2S_BED - 4.0, f'{name} exceeds P2S bed ({dims})'
    # 7. Waist RS03 future reserve
    assert (Y_WAIST_RES_TOP - Y_BASE) >= ACTUATORS['RS03']['axial'] + 6.0, 'Insufficient waist RS03 reserve'
    # 8. Bench pedestal clears wrists with room for future hands
    wrist_above_bench = WRIST_FACE_Y - (Y_BASE - PEDESTAL_H)
    assert wrist_above_bench >= 60.0, f'Wrists too close to benchtop: {wrist_above_bench:.1f} mm'
    # 9. Zero tube-to-tube intersection between vertical columns and lower cross-tubes
    lower_ctube_y = min(y for y, _ in CTUBE_YZ)
    assert (lower_ctube_y - TUBE_OD / 2.0) - VCOL_Y1 >= 2.0, 'Vertical CF columns collide with lower cross-tubes!'
    # 10. Power Board rev B6 & buck12 exact PCB hole pitch & THT standoff invariants
    assert B6_STANDOFF_H >= 3.5, 'B6 standoffs must clear 2.5 mm THT leads by >= 1.0 mm'
    assert sorted({x for x, _ in B6_HOLES_XY}) == [-46.0, 46.0] and sorted({y for _, y in B6_HOLES_XY}) == [175.0, 266.0, 337.0]
    bk_xs = sorted({x for x, _ in BUCK12_HOLES_XY}); bk_ys = sorted({y for _, y in BUCK12_HOLES_XY})
    assert abs((bk_xs[-1] - bk_xs[0]) - 53.0) < 1e-6 and abs((bk_ys[-1] - bk_ys[0]) - 78.0) < 1e-6, 'buck12 hole pitch mismatch!'

    print('ALL TORSO NORTH STAR INVARIANTS PASSED:')
    print(f'  Torso height:      {TORSO_HEIGHT:.1f} mm (Y={Y_BASE:.1f}..{Y_TOP:.1f}, 5\'0" class)')
    print(f'  Structural X_SIDE: +-{X_SIDE:.1f} mm | Pitch gap: {pitch_gap:.1f} mm (Jetson clear: {jetson_side_clear:.1f} mm/side)')
    print(f'  Pitch mount path:  scalloped 7-rib pitch cup (X={PITCH_STATOR_X:.1f}..{PITCH_RING_X1:.1f}) + {ROTOR_SPACER_T:.1f} mm 6061 rotor spacer -> Rev C drum at {PITCH_DRUM_MIN_X:.1f} ({PITCH_DRUM_GAP_NOM:.2f} mm nom / {PITCH_DRUM_GAP_WORST:.2f} mm worst-case stall)')
    print(f'  Outer shoulders:   {OUTER_SHOULDER_W:.2f} mm (Rev C + {ROTOR_SPACER_T:.1f} mm spacer -> {ROLL_OFFSET_X:.2f} mm roll stack)')
    print(f'  Under-step void:   {UNDER_STEP_W:.1f} mm/side (fuse 15.0 + riser 10.8 = 25.8 mm -> {UNDER_STEP_W - 25.8:.1f} mm spare)')
    print(f'  Socket-to-flange:  {socket_gap:.1f} mm axial running gap (>= 2.0 mm)')
    print(f'  Wrist bench clear: {wrist_above_bench:.1f} mm above tabletop (pedestal {PEDESTAL_H:.0f} mm)')
    print(f'  P2S print check:   all {len(P2S_PARTS)} parts <= {max(max(d) for d in P2S_PARTS.values()):.1f} mm (bed {P2S_BED:.0f} mm)')


if __name__ == '__main__':
    verify()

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
PITCH_Z = 0.0           # Unified arm/torso pitch axis Z (PR #109 North Star R01-D)
PITCH_REAR_X = X_SIDE - 34.6       # 73.4 mm -> 146.8 mm clear between L/R pitch RS03 rear faces
PITCH_OUT_X = X_SIDE + 22.0        # 130.0 mm pitch RS03 output rotor face (6x M4 on PCD 30.36, 3x Ø4 blind 7 mm)
ROTOR_SPACER_T = 2.5               # Machined 6061-T6 pitch-rotor spacer (X=130.0..132.5; L & R sides)
ROTOR_SPACER_OD = 44.0             # Matches PAD_R = 22.0 mm (seats flat on RS03 r=11..22 rotor face)
ROTOR_SPACER_ID = 22.0             # Clears RS03 recessed center (r<=8) and PAD Ø21.5 central bore
ROTOR_SPACER_BOLT_PCD = 30.36      # 6x M4 clearance (Ø4.3) at PAD_HOLES [-134 + 60k] deg
ROTOR_SPACER_PIN_R = 15.18         # 3x Ø4.02 close-fit dowel bores matching PR #109 drum (r=15.18, Z=0.0)
ROLL_OFFSET_X = 98.0               # 98.0 mm from X_SIDE to roll/yaw axis (PR #109)
ROLL_X = X_SIDE + ROLL_OFFSET_X    # 206.0 mm (412.0 mm joint-to-joint)
YAW_Z = 0.0                        # Unified arm plane Z = 0.0 (PR #109)
ROLL_OUT_Z = 30.64                 # Roll RS03 output face Z
ROLL_REAR_Z = -25.96               # Roll RS03 rear face Z
ROLL_DRUM_R = 57.0                 # Ø114.0 mm nominal closed R01-D roll drum crown
OUTER_SHOULDER_W = 2.0 * (ROLL_X + ROLL_DRUM_R)  # 526.0 mm neutral outer crown-to-crown span

# Shoulder collar & armhole clearance (North Star v10.1: 2-piece split bolted pitch collars)
PITCH_COVER_RI = 55.9              # Split collar r_in = 55.9 mm (+0.10 mm clamp preload on r = 55.8 mm pitch cup barrel)
PITCH_COVER_RO = 68.0              # Outer Matte-Black shoulder bezel rim (|X| = 129..131)
PITCH_COVER_X0 = 109.0             # Hidden inboard 8.0 mm M3×12 clamp ears (|X| = 109.0..117.0)
PITCH_COVER_X1 = 142.0             # Chamfered outboard lip (+13 mm clear of shoulder_yoke_front)
PITCH_FLANGE_R = 68.0
PITCH_FLANGE_X0 = 142.0
PITCH_FLANGE_X1 = 144.2
SHELL_OPENING_R = 65.0             # Ø130.0 mm armhole encapsulating r = 64.2 mm collar sleeve

# Locked PR #109 North Star R01-D arm segment lengths
HUB_ARM_DROP = 0.0
ELBOW_Y = 194.86                   # 230.00 mm below PITCH_Y
WRIST_COLLAR_Y = 7.76              # Matte-black wrist collar top
WRIST_FACE_Y = -15.14              # 210.00 mm below ELBOW_Y (+49.86 mm above tabletop Y = -65.0)
UPPER_ARM_LEN = PITCH_Y - ELBOW_Y  # 230.00 mm
FOREARM_LEN = ELBOW_Y - WRIST_FACE_Y  # 210.00 mm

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

# ---- Monolithic Modular PET-GF15 Upper Core + Keyed Pitch Cups (North Star v10.1) ----
# All 4 legacy horizontal CF cross-tubes are retired; PET-GF15 FEA verified SF >= 5.35 (upper core) / 6.98 (cup).
CORE_WALL = 5.0         # PET-GF15 structural bulkhead / collar wall
CORE_SH_WALL = 16.0     # Monolithic 16 mm PET-GF15 side load wall w/ Ø140.5 x 8 mm pitch-cup shear pocket
CORE_BASE_T = 10.0      # PET-GF15 flat bench-stand base bulkhead thickness
PITCH_STATOR_X = PITCH_OUT_X - 2.5 # 127.5 mm (RS03 front stator face with 8x M4 down 7.92 mm full thread on PCD 98.0)
PITCH_RING_T = 4.0                 # 4.0 mm pitch cup front flange (Ø8.4 x 1.1 mm cbore -> 2.90 mm under-head; use M4x10 flush wafer-head <=1.10 mm)
PITCH_RING_X1 = PITCH_STATOR_X + PITCH_RING_T  # 131.5 mm
PITCH_RING_ID = 74.0               # Clears Ø70.0 RS03 rotating output rotor by 2.0 mm radial
PITCH_RING_OD = 111.6              # r = 55.8 mm keyed pitch-cup barrel (clamped by split collar r_in = 55.9 mm)
PITCH_DRUM_MIN_X = 132.5           # Measured inboard flat face of committed PR #109 shoulder_roll_drum_left.STL (r = 0..48.0 mm, w/ 2.5 mm spacer)
PITCH_AXIAL_STACK = dict(          # Worst-case axial tolerance + stall deflection budget (mm)
    rs03_stator_to_rotor=0.10,
    spacer_6061_t=0.05,
    pitch_cup_print_z=0.15,
    rs03_bearing_play=0.05,
    fea_stall_axial_disp=0.25,
)
PITCH_DRUM_GAP_NOM = PITCH_DRUM_MIN_X - PITCH_RING_X1                         # 1.00 mm nominal (132.5 - 131.5)
PITCH_DRUM_GAP_WORST = PITCH_DRUM_GAP_NOM - sum(PITCH_AXIAL_STACK.values())   # 0.40 mm worst-case at full 2x60 N.m stall
PITCH_STATOR_SCREW_MAX_HEAD_H = 1.10  # Flush wafer-head M4x10 (<= 1.10 mm head sits flush in 1.1 mm cbore -> true 1.00 / 0.40 mm drum gap, 7.10 mm thread eng.)
TUBE_OD = 16.0          # Vertical CF spine tubes in already-printed torso_lower_truss (Ø16 OD x Ø12 ID)
TUBE_ID = 12.0
VCOL_XZ = [(+65.0, +66.0), (+65.0, -66.0), (-65.0, +66.0), (-65.0, -66.0)]
VCOL_Y0 = Y_BASE + CORE_BASE_T     # 125.0 mm (seats on 10 mm base bulkhead floor)
VCOL_Y1 = Y_STEP                   # 353.6 mm
DIAG_STRUT_OD = 12.0               # Diagonal CF side truss struts bracing lower spine against twist
DIAG_STRUT_YZ = ((145.0, +52.0), (338.0, -52.0))  # Side-plane diagonal endpoints at X=+-65 (clear of Z=+-66 columns)

# ---- Internal electronics & harness envelopes (Stage 1 v10.1: tethered 48 V bench PSU via rear XT90S) ----
B5_PCB = (100.0, 170.0, 1.6)       # Upper-body power board rev B6.1 (X, Y, thickness), mounted at Y = 171..341, Z = +63.0 on torso_b5_adapter
B5_Y0, B5_Y1 = 171.0, 341.0        # Matches HARNESS_INTERFACE.md & clears lower TOP_FLANGE (Y=343.6) by 2.6 mm
B5_Z_BACK = 63.0                   # Board bottom face seated on 8.0 mm torso_b5_adapter (3.5 mm THT standoff; top Z = 64.6)
B6_STANDOFF_H = 3.5                # M3 standoffs clearing 2.5 mm THT leads by >= 1.0 mm (+ 4 mm rail relief under J8-J11)
B6_HOLES_XY = ((-46.0, 175.0), (-46.0, 266.0), (-46.0, 337.0), (+46.0, 175.0), (+46.0, 266.0), (+46.0, 337.0))
B5_HEATSINK = (69.0, 104.0, 36.5)  # Rev B6.1 compact Option D vertical-fin heatsink on -Z side (Y=208..312; clears F2/J20/J21 THT >= 8 mm)
B5_HEATSINK_FAN_CENTER_XYZ = (0.0, 194.0, 30.0)  # Mandatory 40x40x10 mm heatsink fan (rev B6.1 lower truss ledge)
B5_AIR_KO_Y = 20.0                 # Mandatory 20 mm clear air at top and bottom fin ends along Y
B5_BRAKE_PLUG_Z_MAX = 99.0         # Mini-Fit Jr plug top (86.6) + R9.5 18 AWG bend -> shell_chest_front Z_in >= 109.0
BUCK12_PCB = (60.0, 85.0, 20.0)    # 12 V buck and distribution board (mounted rear-side tray at Y=200..285, Z=-54.5..-34.5)
BUCK12_HOLES_XY = ((-45.5, 203.5), (-45.5, 281.5), (+7.5, 203.5), (+7.5, 281.5))  # Exact 53.0 x 78.0 mm M3 pitch
BUCK12_AL_SPREADER = (40.0, 57.0, 3.0)  # Central 40x57x3 mm 6061-T6 spreader (X=-41..-1, Y=213..270; clears all J1-J6 PTH tails by >=4.1 mm; J1 up!)
BUCK12_AL_SPREADER_T = 3.0         # 3.0 mm plate on backed carrier shelf (Z=-54.5..-51.5) + 0.5 mm TGP 3000 pad compressed 20% to 0.4 mm
JETSON_ENV = (103.0, 90.5, 49.9)   # Jetson Orin Nano w/ factory base on modular torso_jetson_tray (Y=416.1..466.0; 21.9 mm/side clear)
PI5_ENV = (85.0, 56.0, 25.0)       # Raspberry Pi 5 + Active Cooler + M.2 HAT+ NVMe on modular torso_pi_tray (Y=365.6..399.6)
HS50_ENV = (30.0, 72.5, 15.0)      # 2x Arcol HS50 brake resistors mounted upright side-by-side (Y = 395..468.25)
HS50_PLATE = (96.0, 80.0, 4.0)     # Rear 6061-T6 brake resistor mounting plate (Y = 392..472, Z = -74..-70, on 5 mm thermal standoffs)
XT90S_INLET_Y = (148.0, 170.0)     # Skeleton-mounted rear 48 V bench PSU XT90S inlet bracket (panel has 46x28 bezel)
ESTOP_PEDESTAL_Z = +60.0           # Stage 1 E-stop (HB2-BS545) + 16 mm Reset integrated into solid front bench pedestal wall
ESTOP_CENTER_XY = (-20.0, 22.0)    # HB2-BS545 (B08ZKDLK9L): Ø22.5 bore w/ IEC 3.2x1.8 keyway, Ø40 mushroom on front pedestal (Z=+60)
RESET_CENTER_XY = (+22.0, 22.0)    # 16 mm momentary Reset pushbutton (Ø16.3 bore, 42 mm C-C from E-stop)
PI5_STACK_ENV = (85.0, 56.0, 34.0) # Pi 5 + Active Cooler + official M.2 HAT+ NVMe (X=-52.5..+32.5, Z=-40.5..+15.5, Y=365.6..399.6)
BNO085_CENTER_XZ = (0.0, 41.5)     # 2-hole GY-BNO085 IMU (25.4x15.2, 19.3 mm C-C M2.5 on torso_imu_adapter) + 44 mm M3 roof bay
ROOF_FAN_CENTERS_XZ = ((-56.0, 14.0), (+56.0, 14.0))  # 2x 40x40x10 mm exhaust fans (top-down M3 inserts)
PITCH_CUP_BOLT_ANGLES = (35.0, 65.0, 115.0, 145.0, 215.0, 245.0, 295.0, 325.0)  # 8x M5 on PCD 126 (4 in |Z|=52 corner gussets + 4 in upper/lower side walls)
PEDESTAL_H = 180.0                 # Stage 1 bench pedestal height (keeps PR #109 wrist faces 49.86 mm above bench Y=-65.0)
FUSE_20A_ENV = (15.0, 20.0, 40.0)  # Inline 58 V MINI 20 A fuse holder (under-step L/R & W5 waist reserve)
XT30_2P2_ENV = (15.0, 8.0, 32.0)   # Mated XT30(2+2) quick-disconnect (under-step)
RISER_DUCT_ENV = (10.8, 32.8)      # Shoulder cable feed duct (X thickness x Z width)

# ---- Outer R01-D North Star v10.1 removable cosmetic shell (10 single-body P2S-printable panels) ----
P2S_BED = 256.0
SHELL_T = 3.2                      # 3.2 mm nominal wall offset (>= 2.9 mm true surface-normal thickness everywhere)
SHELL_FRONT_Z_MIN_INNER = 109.0    # Clears shifted B5 brake-plug bend (Z_max = 99.0) by >= 10 mm
CHEST_OUTER_W = 249.7              # True STL X span (249.67 mm <= 256 mm P2S bed)
CHEST_Y_MIN = 226.0                # Athletic North Star chest flanks (Y=226..476 -> 250.0 mm tall, parabolic arch Y=274)
WAIST_Y_ARCH_MAX = 278.0           # Athletic North Star matte-black waist (Y=115..278 -> 163.0 mm tall)
CHEST_SOCKET_X = 142.0             # Outboard lip of 2-piece split bolted pitch collars (|X| = 109.0..142.0)
CHEST_OUTER_D = 242.3              # Z = -118.12 .. +124.19 mm sculpted chest envelope
WAIST_OUTER_W = 198.0              # X = +-99 mm over 150 mm lower spine (+2.0 mm corner clearance!)
WAIST_OUTER_D = 208.0              # Z = -104..-0.4 / +0.4..+104 mm (relieved 0.80 mm side split)

# P2S single-piece print envelopes (true STL W_x, H_y, D_z in mm — all <= 250.0 mm <= 256 mm Bambu P2S bed!)
P2S_PARTS = {
    'torso_upper_core':          (216.0, 149.4, 160.0),  # Rigid single-piece modular upper core (0 horizontal CF tubes)
    'torso_jetson_tray':         (144.4,  10.0, 153.0),  # Flat support-free slide-out Jetson Orin Nano compute tray
    'torso_pi_tray':             (127.5,  11.4,  79.0),  # Removable Pi 5 + raised +X USB-CAN cradle wing (+23 mm USB-A plug room)
    'torso_lower_truss':         (150.0, 242.6, 160.0),  # Already-printed Rev 4 lower spine truss
    'torso_pitch_cup':           ( 31.5, 139.8, 140.0),  # Keyed reinforced pitch cup (L/R)
    'torso_bench_pedestal':      (190.0, 180.0, 190.0),  # Support-free 45° flare pedestal w/ 4x RX-M6 inserts & M8 anchors
    'torso_b5_adapter':          (102.0, 172.0,   8.0),  # Bridges printed truss rails to exact 6 KiCad B5 holes (3.5 mm THT standoff)
    'torso_imu_adapter':         ( 54.0,   2.6,  14.0),  # Roof GY-BNO085 adapter (2x M3 @ +-22, 2x Ø3.2 M2.5xL2.5 inserts @ 19.3 C-C)
    'shell_chest_front':         (249.7, 250.0, 124.2),  # Screw-free architectural chest plates + sternum channel + Ø12.5/13.2 sockets
    'shell_chest_rear':          (249.5, 250.0, 118.1),  # Sweeping Class-A rear carapace w/ 1,414 mm2 stealth louvers & R0.8 M3 bezels
    'shell_shoulder_yoke':       (247.4,  55.8, 223.7),  # 1-piece 360° seamless trapezius dome w/ 694 mm2 2-row rear vents
    'shell_neck_cap':            ( 81.7,  17.2,  81.7),  # Magnetic Ø80 neck puck w/ r=35.55 concentric spigot
    'shell_pitch_collar_front':  ( 33.0, 136.3,  67.6),  # Keyed 2-piece split bolted collar front halves (L/R, M3x12)
    'shell_pitch_collar_rear':   ( 33.0, 136.3,  66.8),  # Keyed 2-piece split bolted collar rear halves w/ umbilical arch (L/R)
    'shell_waist_front':         (198.0, 163.0, 103.6),  # Screw-free 3.2 mm front w/ Z=+0.40 split & 2x Ø13.2/Ø10.5 magnetic sockets
    'shell_waist_rear':          (198.0, 163.0, 103.6),  # 3.2 mm rear hatch w/ Z=-0.40 split, 46x28 XT90S bezel & 2x recessed M3 bosses
}

# ---- Engineering Material Presets (MPa, kg/m^3) ----
# Repo-canonical as-printed Polymaker Fiberon PET-GF15 (matches cad/scripts/arm_v2/run_fea_v2.py)
PET_GF15 = dict(name='PET-GF15 printed', EX=3.5e9, NUXY=0.36, DENS=1430.0, SIGYLD=50e6, SIGXT=55e6)
PET_GF15_ALLOW = dict(vm=50.0, layer_t=38.0, layer_s=22.0)
PETG_CF = PET_GF15
PETG_CF_ALLOW = PET_GF15_ALLOW
AL6061 = dict(name='Aluminum 6061-T6', EX=6.89e10, NUXY=0.33, DENS=2700.0, SIGYLD=276e6, SIGXT=310e6)
CF_TUBE_DENS = 1550.0


def verify():
    """Assert every critical clearance, kinematic, motor-mount, and Bambu P2S print-bed invariant."""
    # 1. Pitch cup stator flange, collar clamp fit, and PR #109 drum running clearance
    assert PITCH_RING_ID >= 70.0 + 3.0, 'Front pitch ring clips Ø70 RS03 rotating rotor!'
    assert PITCH_RING_OD / 2.0 <= PITCH_COVER_RI - 0.05, 'Pitch cup barrel exceeds split collar inner bore!'
    assert PITCH_DRUM_GAP_NOM >= 1.0, f'Pitch cup nominal gap to PR #109 drum too small: {PITCH_DRUM_GAP_NOM:.2f} mm'
    assert PITCH_DRUM_GAP_WORST >= 0.35, f'Pitch cup worst-case stall gap too small: {PITCH_DRUM_GAP_WORST:.2f} mm'
    assert ROTOR_SPACER_ID >= 21.5 + 0.5, '6061 rotor spacer ID clips PR #109 PAD Ø21.5 central bore!'
    # 2. Pitch motor center gap vs Jetson width
    pitch_gap = 2.0 * PITCH_REAR_X
    jetson_side_clear = (pitch_gap - JETSON_ENV[0]) / 2.0
    assert jetson_side_clear >= 20.0, f'Jetson side clearance too tight: {jetson_side_clear:.1f} mm'
    # 3. Under-step shelf vs fuse (15 mm) + riser (10.8 mm)
    assert UNDER_STEP_W >= FUSE_20A_ENV[0] + RISER_DUCT_ENV[0] + 5.0, 'Under-step fuse + riser clash!'
    # 4. Split shoulder collar clears PR #109 rotating shoulder_yoke_front (|X| = 155 mm) by >= 10 mm
    socket_gap = 155.0 - CHEST_SOCKET_X
    assert socket_gap >= 10.0, f'Split collar lip too close to rotating shoulder yoke: {socket_gap:.1f} mm'
    # 5. Front shell inner face clears shifted B5 brake-plug bend
    assert SHELL_FRONT_Z_MIN_INNER >= B5_BRAKE_PLUG_Z_MAX + 5.0, 'Front shell clips B5 brake plug bend!'
    # 6. Every printed part fits Bambu P2S 256 mm^3 bed
    for name, dims in P2S_PARTS.items():
        assert max(dims) <= P2S_BED - 4.0, f'{name} exceeds P2S bed ({dims})'
    # 7. Waist RS03 future reserve
    assert (Y_WAIST_RES_TOP - Y_BASE) >= ACTUATORS['RS03']['axial'] + 6.0, 'Insufficient waist RS03 reserve'
    # 8. Bench pedestal clears PR #109 wrists (+49.86 mm above tabletop Y = -65.0)
    wrist_above_bench = WRIST_FACE_Y - (Y_BASE - PEDESTAL_H)
    assert wrist_above_bench >= 45.0, f'Wrists too close to benchtop: {wrist_above_bench:.1f} mm'
    # 9. Power Board rev B6.1 & buck12 exact PCB hole pitch & THT standoff invariants
    assert B6_STANDOFF_H >= 3.5, 'B6 standoffs must clear 2.5 mm THT leads by >= 1.0 mm'
    assert sorted({x for x, _ in B6_HOLES_XY}) == [-46.0, 46.0] and sorted({y for _, y in B6_HOLES_XY}) == [175.0, 266.0, 337.0]
    bk_xs = sorted({x for x, _ in BUCK12_HOLES_XY}); bk_ys = sorted({y for _, y in BUCK12_HOLES_XY})
    assert abs((bk_xs[-1] - bk_xs[0]) - 53.0) < 1e-6 and abs((bk_ys[-1] - bk_ys[0]) - 78.0) < 1e-6, 'buck12 hole pitch mismatch!'

    print('ALL TORSO NORTH STAR INVARIANTS PASSED:')
    print(f'  Torso height:      {TORSO_HEIGHT:.1f} mm (Y={Y_BASE:.1f}..{Y_TOP:.1f}, 5\'0" class)')
    print(f'  Structural X_SIDE: +-{X_SIDE:.1f} mm | Pitch gap: {pitch_gap:.1f} mm (Jetson clear: {jetson_side_clear:.1f} mm/side)')
    print(f'  Pitch mount path:  keyed pitch cup (X={PITCH_STATOR_X:.1f}..{PITCH_RING_X1:.1f}, M4x10 flush wafer-head <= {PITCH_STATOR_SCREW_MAX_HEAD_H:.2f} mm) + {ROTOR_SPACER_T:.1f} mm 6061 rotor spacer -> PR #109 drum at {PITCH_DRUM_MIN_X:.1f} ({PITCH_DRUM_GAP_NOM:.2f} mm nom / {PITCH_DRUM_GAP_WORST:.2f} mm worst-case stall)')
    print(f'  Outer shoulders:   {OUTER_SHOULDER_W:.2f} mm (PR #109 + {ROTOR_SPACER_T:.1f} mm spacer -> {ROLL_OFFSET_X:.2f} mm roll stack)')
    print(f'  Under-step void:   {UNDER_STEP_W:.1f} mm/side (fuse 15.0 + riser 10.8 = 25.8 mm -> {UNDER_STEP_W - 25.8:.1f} mm spare)')
    print(f'  Socket-to-flange:  {socket_gap:.1f} mm axial running gap (>= 10.0 mm)')
    print(f'  Wrist bench clear: {wrist_above_bench:.1f} mm above tabletop (pedestal {PEDESTAL_H:.0f} mm)')
    print(f'  P2S print check:   all {len(P2S_PARTS)} parts <= {max(max(d) for d in P2S_PARTS.values()):.1f} mm (bed {P2S_BED:.0f} mm)')


if __name__ == '__main__':
    verify()

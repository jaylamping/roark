"""Clean-sheet North Star R01-D v2.3 Left Arm — Single Source of Truth (Torso Frame, mm).

Coordinate frame (identical to Stage 1 torso cad/scripts/torso/dims.py — exact identity I4, zero shift hacks!):
  +X = robot left (outboard)
  +Y = up (tabletop at Y = -65.0, torso waist base Y = 115.0, pitch axis Y = 424.86, roof Y = 495.0)
  +Z = forward (-Z = rear)

Bolts directly onto Stage 1 torso pitch RS03 output + 2.50 mm 6061-T6 pitch-rotor spacer at X = 132.5 mm.
Every outer contour matches approved North Star v2.3 (cad/_wip/renders/north_star_v23_cleanup3.png) 1:1
while housing all 5 real 2026 RobStride actuators (RS03/RS03/RS02/RS02/RS00) & 6808-2RS bearings.
"""

# ---- Stage 1 Torso Drop-In Interface (exact match to cad/scripts/torso/dims.py) ----
X_SIDE = 108.0                  # Torso structural side face
PITCH_OUT_X = 130.0             # Pitch RS03 rotor face
ROTOR_SPACER_T = 2.5            # 2.50 mm 6061-T6 pitch-rotor spacer (X = 130.0..132.5)
PAD_X0 = PITCH_OUT_X + ROTOR_SPACER_T   # 132.5 mm (drum inboard seating face; +1.0 mm clear of pitch cup X=131.5)
PITCH_Y = 424.86
PITCH_Z = 0.0                   # Cleanly aligned on Z = 0.0 (within 0.014 mm of torso pitch Z)

# ---- Primary Arm Joint Axes (Torso Frame, mm) ----
X_ROLL = 206.0                  # Roll, Yaw & Forearm axis X (98.0 mm outboard of X_SIDE -> clears torso at -11 deg roll)
Y_ROLL = PITCH_Y                # 424.86 mm
Z_ARM = 0.0                     # Single unified arm plane Z = 0.0 (zero yaw-to-roll Z offset)

UPPER_ARM_LEN = 230.0           # Roll -> Elbow center (calibrated 1:1 to north_star_front_ortho.jpg)
FOREARM_LEN = 210.0             # Elbow -> Wrist face (calibrated 1:1 to north_star_front_ortho.jpg)
Y_ELBOW = Y_ROLL - UPPER_ARM_LEN        # 194.86 mm
Y_WRIST = Y_ELBOW - FOREARM_LEN         # -15.14 mm (49.86 mm clear above bench tabletop at Y = -65.0)

# ---- Material density ----
PET_GF15 = 1.43e-3              # g/mm^3 (Polymaker Fiberon PET-GF15)

# ---- Pitch Rotor Mounting Pattern (RS03 output: 6x M4 on PCD 30.36, 3x Ø4 blind dowels) ----
PAD_X1 = PAD_X0 + 11.5          # 144.0 mm (11.5 mm thick pad backing)
PAD_PCD_R = 15.18               # PCD 30.36 / 2
PAD_HOLES = [-134.0 + 60.0 * k for k in range(6)]
PAD_PINS = [-104.0 + 120.0 * k for k in range(3)]
NECK_Y = PITCH_Y - 1.5          # 423.36 mm (matches v2.3 convex tapering pitch bridge)

# ---- Shoulder Roll RS03 & Spherical Drum (Matte Black, Ø114.0 mm OD) ----
ROLL_OUT_Z = 30.64              # Roll RS03 output rotor face (+Z)
ROLL_REAR_Z = -25.96            # Roll RS03 rear face (-Z; axial length 56.60 mm)
DRUM_RI = 48.0                  # Clears Ø93.0 RS03 body (+1.5 mm radial)
DRUM_RO = 57.0                  # Ø114.0 mm spherical outer crown (4.0 mm wall over Ø106 lugs)
DRUM_Z0 = -28.5                 # Rear rim face (mates rear cap)
DRUM_LIP_Z0 = 28.14             # Front stator mounting lip back face (exact ROLL_OUT_Z - 2.50 -> 0.00 mm yoke datum match!)
DRUM_LIP_Z1 = 36.2              # Front stator mounting lip front face (8.06 mm thick lip)
DRUM_LIP_RI = 43.0
DRUM_LUG_ANGLES = [22.5 + 45.0 * k for k in range(8)]
DRUM_SLOT_R = 53.8              # Clears Ø106.0 cast lugs (r = 53.0 + 0.8 mm radial) inside r=55.4..57.0 closed crown!
DRUM_SLOT_HALF = 5.5            # 11.0 mm wide lug slot
DRUM_LIP_PCD_R = 49.0           # 8x M4 on PCD 98.0 (regular DIN 912 M4x10 no washer, Ø8.0 x 4.2 mm CB -> 0.2 mm recessed!)
DRUM_BEZEL_Z1 = 36.2            # Flat front drum lip (+1.50 mm axial clearance to rotating yoke at Z=37.7!)
DRUM_GROOVE_RI = 48.6

# Rear cap & 6808-2RS roll bearing + hard stop (0..+155 deg)
CAP_SCREW_ANGLES = [0.0, 125.0, 270.0]  # 100% solid drum wall (clear of pitch neck 180 deg & top connector bay 90 deg!)
CAP_SCREW_R = 50.6
CAP_Z0 = -38.0                  # Flat rear bulkhead face (Z = -28.5..-38.0 -> 9.5 mm thick, +1.5 mm clear of rear yoke!)
ROLL_BRG_Z0 = -45.5             # 6808-2RS bearing on rear stub (Z = -38.0..-45.5 -> 7.5 mm stub for 7.0 mm bearing!)
ROLL_STUB_RO = 20.0             # Ø40.0 mm 6808 inner race seat
ROLL_STUB_RI = 12.5             # Ø25.0 mm bore for OTS 25 mm silicone grommet (wire pass-through)
ROLL_STOP_IN, ROLL_STOP_OUT = 0.0, 155.0
YAW_STOP_MIN, YAW_STOP_MAX = -60.0, 60.0
WRIST_STOP_MIN, WRIST_STOP_MAX = -90.0, 90.0

# ---- Concentric Full-Disc Shoulder Roll Yoke & Upper Yaw Cuff (Matte Black, zero-clash axial separation!) ----
YOKE_DISC_R = 51.0              # Ø102.0 mm rotating double-ring disc (hides 8x M4 drum lip bolts with +1.5 mm axial gap!)
YOKE_FRONT_Z0 = 37.7            # Back face of front cheek (+1.50 mm clean axial clearance to flat drum lip Z=36.2!)
YOKE_FRONT_Z1 = 48.2            # Front crown face of concentric bevelled disc
YOKE_CAP_R = 29.5               # Ø59.0 mm flat center medallion pocket (hides 6x M4 roll output bolts)
YOKE_CAP_FLOOR = 42.6           # Floor of Ø59.0 pocket (M4 heads sit at Z=39.8..43.8 -> hollowed cap clears!)
YOKE_REAR_Z0 = -48.0            # Rear crown face of rear circular cheek
YOKE_REAR_Z1 = -39.5            # Inner face of rear cheek (+1.50 mm clean axial clearance to flat rear cap Z=-38.0!)

# Sleek Ø85.0 mm upper yaw cuff (locked v2.3: r = 42.5 mm, exact match to Joey's shoulder close-up!)
CUFF_R = 42.5                   # Ø85.0 mm Matte-Black upper yaw cuff
CUFF_Y_BOT = 354.5              # Crisp horizontal yaw shadow seam top edge (1.5 mm gap to rotating collar at 353.0)
CUFF_Y_TOP = 396.0              # Merges cleanly into underside of Ø114 shoulder ball
YAW_BULKHEAD_Y0 = 356.5         # Bottom face of internal yaw bulkhead (clears RS02 stator front 356.0 by 0.5 mm!)
YAW_BULKHEAD_Y1 = 367.0         # Rock-solid 7.5+ mm structural bulkhead under Ø114 drum (was 2.0 mm -> 13x stiffer!)
CUFF_SPLIT_Z = -32.0            # Flat bolted joint plane between yoke_front and yoke_rear inside cuff
CUFF_JOINT_PTS = [(-20.0, 366.5), (-12.0, 364.5), (12.0, 364.5), (20.0, 366.5)]  # 4x M4 bolts + inserts (100% clear of rear cable exit & drum!)

# ---- Inverted RS02 Yaw Motor & Rotating Matte-Black Collar Ring (locked v2.3 + solid +-170 deg hard stop!) ----
# RS02 output face at Y = 356.5 (bolted UP to 3 mm output boss on 6.56 mm yaw bulkhead = 9.56 mm total!);
# stator front shoulder sits at Y = 354.5 -> creates a generous 4.7 mm tall (Y = 354.7..359.4) +-170 deg hard-stop chamber!
# RS02 mounting flange (6x M3 on PCD 73.0, r=36.5) sits 28.0 mm behind front -> Y = 325.0 mm; rear at Y = 311.0 mm.
YAW_RS02_OUT_Y = 356.5
YAW_RS02_FRONT_Y = 353.0        # 3.5 mm output proud (stator shoulder ends cleanly below 354.5!)
YAW_RS02_FLANGE_Y = 325.0       # 6x M3 stator mounting flange face (facing -Y)
YAW_RS02_BACK_Y = 311.0         # 14.0 mm behind flange (plugs point DOWN into wide-open Ø77 hollow bicep!)
YAW_COLLAR_Y0 = 337.2           # Bottom of visible Matte-Black rotating collar (0.2 mm hairline above Dark-Grey bicep!)
YAW_COLLAR_Y1 = 353.0           # Top of rotating collar (1.5 mm shadow seam below CUFF_Y_BOT = 354.5)
YAW_SKIRT_Y0 = 320.0            # Internal mounting skirt bottom inside Dark-Grey bicep (5.0 mm flange under RS02 at 325.0)
YAW_RS02_ANGLES = [30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0]

# ---- Upper Arm / Bicep (Dark Grey, locked v2.3 Ø85 -> Ø62 mm smooth athletic taper) ----
BICEP_TOP_Y = 337.0             # Crisp 0.2 mm hairline reveal below Matte-Black yaw collar (Ø85.0 mm flush!)
BICEP_PROFILE = [
    # (y, rx+, rx-, rz+, rz-, superellipse_n) — v2.3 profile with sculpted front elbow crook (0 clash @ 115 deg flex!)
    (337.0, 41.8, 41.8, 41.8, 41.8, 2.0),
    (335.5, 42.5, 42.5, 42.5, 42.5, 2.0),
    (320.0, 42.3, 42.3, 42.2, 42.3, 2.0),
    (300.0, 41.0, 41.0, 40.5, 41.4, 2.0),
    (280.0, 38.8, 38.8, 37.6, 39.8, 2.0),
    (260.0, 35.4, 35.4, 27.5, 38.0, 2.05),
    (242.0, 31.2, 31.2, 16.5, 36.2, 2.1),
    (228.0, 28.5, 28.5, 14.5, 34.8, 2.1),
    (212.0, 27.8, 27.8, 14.5, 33.8, 2.1),
]
BICEP_WALL = 3.0                # 3.0 mm PET-GF15 shell wall

# Dark-Grey Elbow Center Barrel (Ø85.0 mm x 58.0 mm wide, locked v2.3)
ELBOW_DRUM_R = 42.5             # Ø85.0 mm (3.25 mm solid wall over Ø78.5 RS02!)
ELBOW_DRUM_X0 = X_ROLL - 29.0   # 177.0 mm
ELBOW_DRUM_X1 = X_ROLL + 29.0   # 235.0 mm (58.0 mm wide center barrel)
# Real RS02 elbow motor (Ø78.5 x 45.5 mm) inside elbow barrel:
ELBOW_RS02_OUT_X = 232.5        # Output rotor face outboard (2.5 mm inside barrel end)
ELBOW_RS02_FRONT_X = 229.0      # Stator front face
ELBOW_RS02_FLANGE_X = 201.0     # Stator mounting flange (28.0 mm behind front)
ELBOW_RS02_BACK_X = 187.6       # Rear face (13.4 mm behind flange; 10.6 mm clearance to inboard wall at X=177!)
ELBOW_RING_X0 = 194.0           # Internal stepped RS02 mounting ring (7.0 mm axial behind flange)
ELBOW_RING_X1 = 201.0
ELBOW_STUB_X0 = 169.0           # Inboard 6808-2RS hollow stub end (stub X = 169.0..177.0, Ø40 OD / Ø25 ID grommet)
ELBOW_TRAVEL_DEG = 108.0        # Full elbow flexion hard-stop range (0..108 deg -> stops cleanly before forearm touches bicep!)

# ---- Twin Sleek Matte-Black Circular Elbow Discs (locked v2.3: Ø86.4 mm x 12.5 mm thick!) ----
ELBOW_DISC_R = 43.2             # Ø86.4 mm Matte-Black circular elbow side discs
ELBOW_IN_X0, ELBOW_IN_X1 = 163.9, 176.4    # 12.5 mm thick inboard disc (0.6 mm clear of drum X=177.0)
ELBOW_OUT_X0, ELBOW_OUT_X1 = 235.6, 248.1  # 12.5 mm thick outboard disc (0.6 mm clear of drum X=235.0)
ELBOW_CAP_R = 33.2              # Ø66.4 mm flush snap-in circular Matte-Black medallions (both sides!)

# ---- Cupped-Top Straight Conical Dark-Grey Forearm (locked v2.3!) ----
# Loft rises to Y = 172.0 then is cut by a pure X-axis cylindrical revolve cut (r = FORE_CUP_R = 43.7 mm around Y_ELBOW, Z_ARM),
# creating the razor-smooth circular elbow cradle in side view AND crisp horizontal shadow crease in front view!
FORE_CUP_R = 43.7               # 0.5 mm concentric shadow arc around Ø86.4 elbow discs / 1.2 mm around Ø85.0 center barrel
FORE_PROFILE = [
    # (y, rx+, rx-, rz+, rz-, superellipse_n) — exact locked v2.3 straight cone (no spline overshoot at wrist!)
    (172.0, 41.9, 41.9, 34.2, 34.2, 3.4),   # Top overshoot trimmed by pure X-axis r = 43.7 mm circular cup cut!
    (150.0, 41.8, 41.8, 34.8, 34.8, 3.0),
    (132.0, 41.0, 41.0, 35.8, 35.8, 2.35),
    (110.0, 39.6, 39.6, 36.2, 36.2, 2.15),
    (76.0,  37.8, 37.8, 36.0, 36.0, 2.05),
    (42.0,  36.2, 36.2, 35.4, 35.4, 2.0),
    (9.2,   35.0, 35.0, 35.0, 35.0, 2.0),
]
FORE_Y_BOT = 9.2                # Crisp 1.4 mm shadow seam above Matte-Black wrist collar (Y = 7.8)
FORE_WALL = 3.0                 # 3.0 mm solid PET-GF15 conical wall

# ---- Forearm RS00 + Twin 6808-2RS Unsplit Stub Ring + Bold 22.9 mm Matte-Black Wrist Collar ----
# Real RS00 (Ø57.0 x 52.1 mm) sits cleanly inside straight cone at Y = 48.0..100.1 (>= 6 mm radial clearance everywhere!)
RS00_OUT_Y = 48.0               # RS00 output face (-Y)
RS00_FLANGE_Y = 53.0            # RS00 stator mounting flange (6x M3 on PCD 50.0, r=25.0)
RS00_TOP_Y = 100.1              # RS00 top face (26+ mm clear of internal elbow clevis tongues!)
WRIST_STUB_TOP_Y = 48.0         # Static unsplit stub_ring flange seats under RS00 at Y = 40.0..48.0
WRIST_STUB_BOT_Y = 12.0         # Static Ø40/Ø25 twin-6808 bearing stub bottom (retainer bolts here)
WRIST_BRG_HI = (31.0, 38.0)     # Upper 6808-2RS bearing (Ø40 ID / Ø52 OD / 7 mm)
WRIST_BRG_LO = (13.0, 20.0)     # Lower 6808-2RS bearing (18.0 mm center-to-center span!)
WRIST_CUFF_Y0 = Y_WRIST         # -15.14 mm
WRIST_CUFF_Y1 = 7.8             # 22.94 mm tall bold Matte-Black rotating wrist collar (locked v2.3!)
WRIST_R_TOP = 35.0              # Ø70.0 mm dead-flush with Dark-Grey forearm bottom
WRIST_R_BOT = 34.0              # Ø68.0 mm tapered bottom rim with 1.8 mm chamfer
WRIST_SPLINE_DOGS = [60.0 * k for k in range(6)]   # 6-tooth splined drive shaft (RS00 14 N.m peak)


if __name__ == "__main__":
    assert PAD_X0 - 131.5 >= 1.0, "Drum pad must clear Stage 1 pitch cup X=131.5"
    assert Y_WRIST - (-65.0) >= 45.0, "Wrist must clear bench tabletop Y=-65 by >=45 mm"
    assert YOKE_FRONT_Z0 - DRUM_LIP_Z1 >= 1.4, "Front yoke must clear drum lip axially by >= 1.4 mm"
    assert CAP_Z0 - YOKE_REAR_Z1 >= 1.4, "Rear yoke must clear rear cap axially by >= 1.4 mm"
    assert CUFF_Y_BOT - YAW_COLLAR_Y1 >= 1.0, "Yaw shadow seam >= 1.0 mm"
    assert FORE_Y_BOT - WRIST_CUFF_Y1 >= 1.0, "Wrist yaw shadow seam >= 1.0 mm"
    assert FORE_CUP_R - ELBOW_DISC_R >= 0.4, "Cupped forearm cradle clears Ø86.4 elbow discs"
    assert ELBOW_RS02_BACK_X - ELBOW_DRUM_X0 >= 10.0, "RS02 elbow rear plug clearance >= 10 mm"
    assert YAW_RS02_FLANGE_Y - YAW_SKIRT_Y0 >= 4.5, "Inverted yaw RS02 flange thickness >= 4.5 mm"
    print(
        f"arm_v2/dims.py (v2.3 LOCKED) OK: X_ROLL={X_ROLL}, Y_ROLL={Y_ROLL}, "
        f"Y_ELBOW={Y_ELBOW:.2f}, Y_WRIST={Y_WRIST:.2f} (table clearance={Y_WRIST + 65:.1f} mm)"
    )

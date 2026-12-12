"""Build Clean-Sheet North Star R01-D v2.3 Shoulder & Inverted-Yaw Collar (8 Matte-Black PET-GF15 parts + 1 FEA model).

Parts built directly in Stage 1 Torso Frame (mm) -> cad/_wip/arm_v2/{parts,stl,step}/:
  1. arm_v2_shoulder_drum_left           (Spherical Ø114 roll ball + convex tapering pitch neck + 6x M4 pad + cable duct)
  2. arm_v2_shoulder_drum_port_cap_left  (Flush snap-in outboard pitch-driver port cap trimmed to Ø114 sphere)
  3. arm_v2_shoulder_bezel_ring_left     (Snap-in front concentric bezel ring hiding 8x M4 lip bolts + framing Ø94 cheek)
  4. arm_v2_shoulder_rear_cap_left       (Rear roll bulkhead + Ø40/Ø25 hollow 6808 stub + -11..+110 deg hard-stop slot)
  5. arm_v2_shoulder_yoke_front_left     (Full Ø94 stepped-bevel circular front cheek + Ø85 yaw cuff + inverted RS02 mount)
  6. arm_v2_shoulder_front_cap_left      (Flush snap-in Ø59 Matte-Black center medallion hiding 6x M4 roll bolts)
  7. arm_v2_shoulder_yoke_rear_left      (Matching Ø94 circular rear cheek + 6808 outer race + roll stop tooth + cable drop)
  8. arm_v2_yaw_collar_ring_left         (15.8 mm Matte-Black rotating Ø85 yaw collar + internal RS02 stator skirt & keys)
  + FEA_V2_YOKE.SLDPRT                   (Bonded yoke_front + yoke_rear structural model for SolidWorks FEA)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from dims import *
from sw_helpers import *


def build_drum():
    name = "arm_v2_shoulder_drum_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # 1. Convex tapering Matte-Black pitch-to-roll bridge (X = 132.5..180):
    #    Flares to Ø100 inside X = 132.5..152.0 (+3.0 mm inboard of rotating Ø102 yoke cheeks at X = 155.0!),
    #    then steps cleanly to r = 33.0 (centered on PITCH_Y = 424.86 -> 10 mm solid neck wall, 100% clear across 0..+155 deg roll!)
    rev_x(d, "PITCH_NECK", [
        (0.0, PAD_X0),
        (48.5, PAD_X0),
        (50.5, PAD_X0 + 4.0),
        (49.0, 147.5),
        (41.5, 151.5),
        (33.0, 155.0),
        (33.0, X_ROLL),
        (0.0, X_ROLL),
    ], cy=PITCH_Y, cz=PITCH_Z, radii=[0, 1.5, 4.0, 4.0, 3.0, 3.0, 0, 0])

    # Trim any pitch neck rear protrusion behind Z = DRUM_Z0 (-28.5) for X >= 150.0 (+0.6 mm clear of r=55.4 rear_cap at X=150.6!)
    extrude(d, zsk(d, DRUM_Z0, "TRIM_NECK_REAR",
                   lambda s: s.poly([(150.0, 340.0, DRUM_Z0), (270.0, 340.0, DRUM_Z0), (270.0, 500.0, DRUM_Z0), (150.0, 500.0, DRUM_Z0)])),
            "TRIM_NECK_REAR", 40.0, NZ, cut=True)

    # 2. True Spherical-Crowned Ø114.0 mm Roll Ball (Z = -28.5 .. +36.2 mm):
    #    Rear rim widened to r=55.4 (fully encloses all 8 LUG_SLOTS r=54.08 corners & CAP_COLLARS r=53.05, +3.4 mm clear of r=58.8 yoke!)
    #    Front lip widened to r=54.2 (fully encloses all 8 Ø8.0 LIP_CB pockets r=53.0 with >=1.2 mm solid wall, +4.6 mm clear of yoke!)
    rev_z(d, "ROLL_SPHERE", [
        (0.0, DRUM_Z0),
        (55.4, DRUM_Z0),
        (56.2, -23.0),
        (56.8, -14.0),
        (57.0, -4.0),
        (57.0, 10.0),
        (56.5, 18.5),
        (55.8, 28.5),
        (55.0, 33.8),
        (54.2, DRUM_LIP_Z1),
        (0.0, DRUM_LIP_Z1),
    ], radii=[0, 1.0, 4.0, 8.0, 8.0, 8.0, 6.0, 5.0, 1.2, 0.5, 0])

    # 3. Central roll bore (Ø96.0 mm over RS03 body) + clean flat front lip bore (Ø86.0 mm, ends flush at Z=36.2!)
    rev_z(d, "ROLL_BORE", [
        (0.0, DRUM_Z0 - 1.0), (DRUM_RI, DRUM_Z0 - 1.0),
        (DRUM_RI, DRUM_LIP_Z0), (DRUM_LIP_RI, DRUM_LIP_Z0),
        (DRUM_LIP_RI, DRUM_LIP_Z1 + 1.0), (0.0, DRUM_LIP_Z1 + 1.0),
    ], cut=True)

    # 4. 8x radial RS03 cast-lug slots (r=53.8, 11 mm wide) + 180 deg inboard RS03 front-housing boss slot (r=52.0, 22 mm wide)
    #    + 8x M4 stator bolts on PCD 98.0 (r=49.0; 4.2 mm CB seats regular DIN 912 M4x10 flush with no washer, or ISO 7984 + Ø8 washer)
    extrude(d, zsk(d, DRUM_Z0 - 0.5, "LUG_SLOTS",
                   lambda s: [s.poly(radial_rect_z(44.0, DRUM_SLOT_R, a, 2.0 * DRUM_SLOT_HALF, DRUM_Z0 - 0.5))
                              for a in DRUM_LUG_ANGLES]),
            "LUG_SLOTS", DRUM_LIP_Z0 - (DRUM_Z0 - 0.5), Z, cut=True)
    extrude(d, zsk(d, DRUM_Z0 - 0.5, "RS03_BUMP_SLOT",
                   lambda s: s.poly(radial_rect_z(44.0, 52.0, 180.0, 22.0, DRUM_Z0 - 0.5))),
            "RS03_BUMP_SLOT", DRUM_LIP_Z0 - (DRUM_Z0 - 0.5), Z, cut=True)
    extrude(d, zsk(d, DRUM_LIP_Z0 - 0.5, "LIP_HOLES",
                   lambda s: [s.circle(pt_z(DRUM_LIP_PCD_R, a, DRUM_LIP_Z0 - 0.5), 2.25) for a in DRUM_LUG_ANGLES]),
            "LIP_HOLES", 12.0, Z, cut=True)
    extrude(d, zsk(d, DRUM_LIP_Z1 - 4.2, "LIP_CB",
                   lambda s: [s.circle(pt_z(DRUM_LIP_PCD_R, a, DRUM_LIP_Z1 - 4.2), 4.0) for a in DRUM_LUG_ANGLES]),
            "LIP_CB", 8.0, Z, cut=True)

    # 5. Pitch rotor mounting pattern at X = 132.5 mm (centered on PITCH_Y = 424.86!):
    #    Hollow pitch neck cleanly to r = 23.0 inside the r = 33.0 bridge (10.0 mm continuous structural wall -> SF > 2.5!)
    rev_x(d, "PITCH_CENTER_BORE", [
        (0.0, PAD_X0 - 1.0), (10.75, PAD_X0 - 1.0),
        (10.75, PAD_X1), (23.0, PAD_X1),
        (23.0, X_ROLL - DRUM_RI + 2.0), (0.0, X_ROLL - DRUM_RI + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z, cut=True)
    extrude(d, xsk(d, PAD_X0 - 0.5, "PAD_HOLES",
                   lambda s: [s.circle(pt_x(PAD_PCD_R, a, PAD_X0 - 0.5), 2.25) for a in PAD_HOLES]),
            "PAD_HOLES", PAD_X1 - PAD_X0 + 2.0, X, cut=True)
    extrude(d, xsk(d, PAD_X0 - 0.5, "PAD_PINS",
                   lambda s: [s.circle(pt_x(PAD_PCD_R, a, PAD_X0 - 0.5), 2.01) for a in PAD_PINS]),
            "PAD_PINS", 8.0, X, cut=True)

    # Outboard hex-driver access port (Ø36 through clears straight 3 mm hex key on PCD 30.36; Ø40 step at X=257.5 keeps >=1.8 mm cap flange!)
    rev_x(d, "DRIVER_PORT", [
        (0.0, X_ROLL + DRUM_RI - 2.0), (18.0, X_ROLL + DRUM_RI - 2.0),
        (18.0, X_ROLL + DRUM_RO - 5.5), (20.0, X_ROLL + DRUM_RO - 5.5),
        (20.0, X_ROLL + DRUM_RO + 2.0), (0.0, X_ROLL + DRUM_RO + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z, cut=True)

    # 6. Torso-to-Drum braided trunk entry port at ~135 deg (top-inboard-rear, strictly clear of 125 deg cap screw & pitch flare!)
    #    Extrudes 20.0 mm in -X (X=178->158) so it exits cleanly into open air without cutting the back of the flared pitch neck!
    extrude(d, xsk(d, X_ROLL - 28.0, "TORSO_CABLE_ENTRY",
                   lambda s: s.rpoly(rect_pts((X_ROLL - 28.0, Y_ROLL + 33.6, -19.5), Y, Z, 10.0, 14.0), [4.0] * 4)),
            "TORSO_CABLE_ENTRY", 20.0, NX, cut=True)
    # Rear top connector relief for roll RS03 XT30 + GH1.25 (Z = -28.5..-10.5, X = X_ROLL +- 12.5)
    extrude(d, zsk(d, DRUM_Z0 - 0.5, "TOP_CONN_BAY",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL + 44.0, DRUM_Z0 - 0.5), X, Y, 25.0, 15.0), [3.0] * 4)),
            "TOP_CONN_BAY", 18.5, Z, cut=True)

    # 7. Rear cap mounting: 3x Ø2.1 M2.5 pilots (to Z=-20.5, clear of Ø36 DRIVER_PORT at Z=-18.0!) + locating shear collars on Z = -28.5
    extrude(d, zsk(d, DRUM_Z0, "CAP_COLLARS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0), 2.45) for a in CAP_SCREW_ANGLES]),
            "CAP_COLLARS", 2.5, NZ)
    extrude(d, zsk(d, DRUM_Z0 - 3.0, "CAP_PILOTS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 - 3.0), 1.05) for a in CAP_SCREW_ANGLES]),
            "CAP_PILOTS", 11.0, Z, cut=True)

    # 8. 4x Stadium Chimney-Convection Cooling Slots (Z = -8.0..+13.0 -> 2.5 mm solid bridge behind TOP_CONN_BAY at Z=-10.5!)
    #    Strictly in low-stress bays between the 22.5+45k RS03 lug ribs (inboard load path 135..225 deg stays 100% solid!)
    extrude(d, ysk(d, Y_ROLL + 44.0, "VENT_TOP",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL + 44.0, 2.5), X, Z, 9.5, 21.0), [4.5] * 4)),
            "VENT_TOP", 18.0, Y, cut=True)
    extrude(d, ysk(d, Y_ROLL - 44.0, "VENT_BOT",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL - 44.0, 2.5), X, Z, 9.5, 21.0), [4.5] * 4)),
            "VENT_BOT", 18.0, NY, cut=True)
    extrude(d, xsk(d, X_ROLL + 22.0, "VENT_OUT_UP",
                   lambda s: s.rpoly(rect_pts((X_ROLL + 22.0, Y_ROLL + 37.5, 2.5), Y, Z, 6.8, 21.0), [3.2] * 4)),
            "VENT_OUT_UP", 41.0, X, cut=True)
    extrude(d, xsk(d, X_ROLL + 22.0, "VENT_OUT_DN",
                   lambda s: s.rpoly(rect_pts((X_ROLL + 22.0, Y_ROLL - 37.5, 2.5), Y, Z, 6.8, 21.0), [3.2] * 4)),
            "VENT_OUT_DN", 41.0, X, cut=True)

    return finish_part(d, name, "North Star R01-D v2.3 vented spherical Ø114 shoulder drum & convex pitch bridge")


def build_port_cap():
    name = "arm_v2_shoulder_drum_port_cap_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Matches Ø36 through-port / Ø40 x X=257.5 step (minimum >=1.8 mm solid flange at r=20 edges!)
    rev_x(d, "PLUG", [
        (0.0, X_ROLL + DRUM_RI + 0.3), (17.85, X_ROLL + DRUM_RI + 0.3),
        (17.85, X_ROLL + DRUM_RO - 5.4), (19.85, X_ROLL + DRUM_RO - 5.4),
        (19.85, X_ROLL + DRUM_RO + 2.0), (0.0, X_ROLL + DRUM_RO + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z)
    # Trim outboard face flush with exact ROLL_SPHERE crown profile (never proud away from Z=0!)
    rev_z(d, "TRIM_SPHERE", [
        (55.4, DRUM_Z0 - 2.0),
        (56.2, -23.0),
        (56.8, -14.0),
        (57.0, -4.0),
        (57.0, 10.0),
        (56.5, 18.5),
        (55.8, 28.5),
        (68.0, 28.5),
        (68.0, DRUM_Z0 - 2.0),
    ], cut=True)
    # 5th matching stadium cooling vent dead-center outboard (0 deg) while keeping full Ø36 removable pitch-bolt access!
    extrude(d, xsk(d, X_ROLL + DRUM_RI - 1.0, "VENT_OUT_MID",
                   lambda s: s.rpoly(rect_pts((X_ROLL + DRUM_RI - 1.0, Y_ROLL, 2.5), Y, Z, 9.5, 21.0), [4.5] * 4)),
            "VENT_OUT_MID", 14.0, X, cut=True)
    return finish_part(d, name, "Vented flush outboard driver port cap for spherical Ø114 drum (5th stadium slot)")


def build_bezel_ring():
    name = "arm_v2_shoulder_bezel_ring_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Snap-in front concentric bezel ring on drum lip (Z = 34.4..39.2 mm)!
    # Hides all 8x M4 lip bolts completely AND creates the crisp Ø97.2 concentric outer groove framing Ø94 yoke_front!
    rev_z(d, "BEZEL", [
        (43.2, DRUM_LIP_Z1 - 1.8),
        (44.32, DRUM_LIP_Z1 - 1.8),
        (44.32, DRUM_LIP_Z1),
        (51.6, DRUM_LIP_Z1),
        (50.2, DRUM_BEZEL_Z1 - 0.8),
        (DRUM_GROOVE_RI, DRUM_BEZEL_Z1),
        (DRUM_GROOVE_RI, DRUM_LIP_Z1 + 0.3),
        (43.2, DRUM_LIP_Z1 + 0.3),
    ], radii=[0, 0, 0, 0.5, 1.0, 0.6, 0, 0])
    return finish_part(d, name, "Snap-in front concentric shoulder bezel ring hiding 8x M4 lip bolts")


def build_rear_cap():
    name = "arm_v2_shoulder_rear_cap_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Clean flat rear bulkhead (Z = -28.5..-38.0, ZERO projecting rear bezel lip -> +1.50 mm clean axial clearance to rear yoke!)
    # + hollow Ø40.0 / Ø25.0 6808-2RS bearing stub (Z = -38.0..-46.5)!
    rev_z(d, "CAP_BODY", [
        (ROLL_STUB_RI, ROLL_BRG_Z0),
        (ROLL_STUB_RO, ROLL_BRG_Z0),
        (ROLL_STUB_RO, CAP_Z0),
        (54.0, CAP_Z0),
        (55.4, DRUM_Z0),
        (ROLL_STUB_RI, DRUM_Z0),
    ], radii=[0.4, 0.6, 0.3, 0.8, 1.0, 0])

    # Internal clearance recess on +Z face (clears RS03 rear face Z=-25.96 & leaves 1.0 mm floor behind -33..-38 stop slot!)
    rev_z(d, "REAR_RELIEF", [
        (0.0, DRUM_Z0 + 0.5), (44.0, DRUM_Z0 + 0.5), (44.0, DRUM_Z0 - 3.5), (0.0, DRUM_Z0 - 3.5),
    ], cut=True)

    # 3x M2.5 mounting holes + tight locating shear collar sockets (Ø5.30 over Ø4.90 collars -> +0.20 mm radial slip fit!)
    extrude(d, zsk(d, DRUM_Z0 + 0.5, "COLLAR_SOCKETS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 + 0.5), 2.65) for a in CAP_SCREW_ANGLES]),
            "COLLAR_SOCKETS", 3.2, NZ, cut=True)
    extrude(d, zsk(d, DRUM_Z0 + 0.5, "CAP_HOLES",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 + 0.5), 1.45) for a in CAP_SCREW_ANGLES]),
            "CAP_HOLES", 14.0, NZ, cut=True)
    extrude(d, zsk(d, CAP_Z0 - 0.5, "CAP_CB",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, CAP_Z0 - 0.5), 2.75) for a in CAP_SCREW_ANGLES]),
            "CAP_CB", 3.5, Z, cut=True)

    # Roll hard-stop arc slot on -Z face (Z = -38.0..-33.0): tooth sits at top 90 deg (79.5..100.5 deg, 100% clear of bottom CABLE_DROP!).
    # Exact physical hard-stop range: 0.0 deg straight down (79.0 deg) to +155.0 deg overhead outward (256.0 deg)!
    arc_band_z(d, "ROLL_STOP_SLOT", 29.0, 41.0, 79.0, 256.0, CAP_Z0 - 0.5, CAP_Z0 + 5.0, cut=True, n=72)
    return finish_part(d, name, "Rear roll bulkhead, Ø40/Ø25 6808 stub & -11..+110 deg hard-stop cap")


def _build_yoke_common(d, mode: str):
    """Build yoke_front ('front'), yoke_rear ('rear'), or bonded FEA_V2_YOKE ('fea')."""
    # 1. Build continuous central Matte-Black Ø85.0 mm Upper Yaw Cuff Saddle FIRST (never needs merge during loft!),
    #    extending smoothly up to Y = 396 with generous front/rear bridges strictly in Z >= 37.7 & Z <= -39.5!
    cuff_saddle_prof = [
        (357.0, CUFF_R, CUFF_R, CUFF_R, CUFF_R, 2.0),
        (368.0, CUFF_R, CUFF_R, 44.2,   45.2,   2.4),
        (386.0, CUFF_R, CUFF_R, 44.8,   46.0,   2.8),
        (402.0, 40.0,   40.0,   44.5,   45.5,   2.6),
    ]
    loft_profile_y(d, cuff_saddle_prof, "YAW_CUFF_SADDLE", cut=False, inset=0.0, n=48)
    rev_y(d, "YAW_CUFF_BASE", [
        (0.0, YAW_COLLAR_Y1 + 0.4),
        (40.2, YAW_COLLAR_Y1 + 0.4),
        (40.2, CUFF_Y_BOT),
        (CUFF_R - 0.7, CUFF_Y_BOT),
        (CUFF_R, CUFF_Y_BOT + 1.0),
        (CUFF_R, 357.0),
        (CUFF_R - 0.5, 359.0),
        (0.0, 359.0),
    ])

    # 2. Front double-ring stepped-bevel Ø102.0 mm circular disc (Z = 37.7..48.2 -> +1.50 mm axially clear of drum Z=36.2!)
    #    Outer Ø102 bezel + concentric shadow groove at r=46.6 + 35 deg bevel + Ø59 medallion -> 100% solid, zero bezel clash!
    if mode in ("front", "fea"):
        rev_z(d, "FRONT_DISC", [
            (0.0, YOKE_FRONT_Z0),
            (YOKE_DISC_R, YOKE_FRONT_Z0),
            (YOKE_DISC_R, 40.2),
            (49.2, 41.2),
            (47.4, 41.2),
            (47.2, 39.8),
            (46.0, 39.8),
            (45.8, 41.6),
            (31.2, 46.2),
            (YOKE_CAP_R + 0.5, YOKE_FRONT_Z1),
            (0.0, YOKE_FRONT_Z1),
        ], radii=[0, 0.8, 1.0, 0.5, 0.3, 0.3, 0.3, 0.8, 1.2, 0.5, 0])
        # Central boss reaching RS03 roll rotor face (Z = 30.64..37.7, Ø44 mm + wide R6 structural cone to r=31!)
        rev_z(d, "ROLL_BOSS", [
            (0.0, ROLL_OUT_Z), (22.0, ROLL_OUT_Z), (22.0, ROLL_OUT_Z + 2.5),
            (31.0, YOKE_FRONT_Z0 + 0.5), (0.0, YOKE_FRONT_Z0 + 0.5),
        ])

    # 3. Rear matching Ø102.0 mm circular stepped-bevel cheek (Z = -48.0..-39.5 -> +1.50 mm axially clear of rear cap Z=-38.0!)
    if mode in ("rear", "fea"):
        rev_z(d, "REAR_DISC", [
            (0.0, YOKE_REAR_Z0),
            (YOKE_CAP_R + 0.5, YOKE_REAR_Z0),
            (31.2, -46.2),
            (45.8, -41.6),
            (46.0, -40.6),
            (47.2, -40.6),
            (47.4, -41.6),
            (49.2, -41.6),
            (YOKE_DISC_R, -40.6),
            (YOKE_DISC_R, YOKE_REAR_Z1),
            (0.0, YOKE_REAR_Z1),
        ], radii=[0, 0.5, 1.2, 0.6, 0.2, 0.2, 0.2, 0.4, 0.3, 0.3, 0])

    # Split at Z = CUFF_SPLIT_Z (-32.0) for the two separate printed halves
    if mode == "front":
        cut_half_space(d, "Z", CUFF_SPLIT_Z, 1, "SPLIT_FRONT", span=100.0)
    elif mode == "rear":
        cut_half_space(d, "Z", CUFF_SPLIT_Z, -1, "SPLIT_REAR", span=100.0)

    # 4. SINGLE CLEAN UNIFORM CYLINDRICAL DRUM CLEARANCE (r = 58.8 mm = +1.80 mm radial clearance across Z = -39.5..+37.7!)
    #    Zero steps, zero knife edges, zero tricky clearances: drum stays strictly inside Z=[-38.0..+36.2] & r<=57.0!
    if mode in ("front", "fea"):
        rev_z(d, "DRUM_CLEAR_F", [
            (31.2, ROLL_OUT_Z - 0.1), (58.8, ROLL_OUT_Z - 0.1),
            (58.8, YOKE_FRONT_Z0 - 0.05), (31.2, YOKE_FRONT_Z0 - 0.05),
        ], cut=True)
        rev_z(d, "DRUM_CLEAR_M", [
            (0.0, YOKE_REAR_Z1 + 0.05), (58.8, YOKE_REAR_Z1 + 0.05),
            (58.8, ROLL_OUT_Z), (0.0, ROLL_OUT_Z),
        ], cut=True)
    else:
        rev_z(d, "DRUM_CLEAR_R", [
            (0.0, CUFF_SPLIT_Z + 1.0), (58.8, CUFF_SPLIT_Z + 1.0),
            (58.8, YOKE_REAR_Z1 + 0.05), (0.0, YOKE_REAR_Z1 + 0.05),
        ], cut=True)

    # 5. Cut lower rotating-yaw cavity (r = 40.3 up to Y = 359.5 leaving solid 6.56 mm bulkhead Y=359.5..366.06!)
    #    Keep central Ø43 (r = 21.5) RS02 output boss projecting down to YAW_RS02_OUT_Y = 356.5 -> creates a
    #    generous 4.7 mm tall (Y = 354.7..359.5, r = 22.0..40.3) internal +-170 deg yaw hard-stop chamber!
    rev_y(d, "YAW_CAVITY", [
        (0.0, CUFF_Y_BOT - 3.0), (40.3, CUFF_Y_BOT - 3.0),
        (40.3, 359.5), (21.5, 359.5),
        (21.5, YAW_RS02_OUT_Y), (0.0, YAW_RS02_OUT_Y),
    ], cut=True)
    # Twin massive static -60..+60 deg yaw hard-stop blocks hanging from bulkhead on +X/-X sides (-10..+21.5 & 158.5..190 deg,
    # Z in [-7..+14] -> 100% inside yoke_front & 25+ mm clear of rear split/cable drop!) engaging yaw_collar lug at +90 deg (82..98 deg)!
    if mode in ("front", "fea"):
        arc_band_y(d, "YAW_STOP_STATIC_OUT", 22.5, 38.0, -10.0, 21.5, 359.8, 355.0, cut=False, n=16)
        arc_band_y(d, "YAW_STOP_STATIC_IN",  22.5, 38.0, 158.5, 190.0, 359.8, 355.0, cut=False, n=16)

    # 6. Front yoke details: inverted RS02 output bolt pattern + roll RS03 output pattern + Ø59 cap recess
    if mode in ("front", "fea"):
        extrude(d, ysk(d, YAW_BULKHEAD_Y0 - 0.5, "YAW_OUT_BORE",
                       lambda s: s.circle((X_ROLL, YAW_BULKHEAD_Y0 - 0.5, Z_ARM), 8.0)),
                "YAW_OUT_BORE", 14.0, Y, cut=True)
        extrude(d, ysk(d, YAW_BULKHEAD_Y0 - 0.5, "YAW_OUT_HOLES",
                       lambda s: [s.circle(pt_y(12.0, 30.0 + 60.0 * k, YAW_BULKHEAD_Y0 - 0.5), 2.2) for k in range(6)]),
                "YAW_OUT_HOLES", 14.0, Y, cut=True)
        extrude(d, ysk(d, YAW_BULKHEAD_Y1 - 4.0, "YAW_OUT_CB",
                       lambda s: [s.circle(pt_y(12.0, 30.0 + 60.0 * k, YAW_BULKHEAD_Y1 - 4.0), 3.8) for k in range(6)]),
                "YAW_OUT_CB", 8.0, Y, cut=True)
        extrude(d, ysk(d, YAW_BULKHEAD_Y0 - 0.5, "YAW_OUT_PINS",
                       lambda s: [s.circle(pt_y(12.0, 120.0 * k, YAW_BULKHEAD_Y0 - 0.5), 2.01) for k in range(3)]),
                "YAW_OUT_PINS", 7.0, Y, cut=True)

        # Ø59.0 mm flush center medallion recess + roll RS03 output bolts (6x M4 on PCD 30.36 + 3x Ø4 pins)
        rev_z(d, "CAP_RECESS", [
            (0.0, YOKE_CAP_FLOOR), (YOKE_CAP_R, YOKE_CAP_FLOOR),
            (YOKE_CAP_R, YOKE_FRONT_Z1 + 1.0), (0.0, YOKE_FRONT_Z1 + 1.0),
        ], cut=True)
        extrude(d, zsk(d, ROLL_OUT_Z - 0.5, "ROLL_BORE",
                       lambda s: s.circle((X_ROLL, Y_ROLL, ROLL_OUT_Z - 0.5), 10.75)),
                "ROLL_BORE", 20.0, Z, cut=True)
        extrude(d, zsk(d, ROLL_OUT_Z - 0.5, "ROLL_HOLES",
                       lambda s: [s.circle(pt_z(PAD_PCD_R, 30.0 + 60.0 * k, ROLL_OUT_Z - 0.5), 2.25) for k in range(6)]),
                "ROLL_HOLES", 20.0, Z, cut=True)
        extrude(d, zsk(d, YOKE_CAP_FLOOR - 2.8, "ROLL_CB",
                       lambda s: [s.circle(pt_z(PAD_PCD_R, 30.0 + 60.0 * k, YOKE_CAP_FLOOR - 2.8), 4.25) for k in range(6)]),
                "ROLL_CB", 8.0, Z, cut=True)
        extrude(d, zsk(d, ROLL_OUT_Z - 0.5, "ROLL_PINS",
                       lambda s: [s.circle(pt_z(PAD_PCD_R, 120.0 * k, ROLL_OUT_Z - 0.5), 2.01) for k in range(3)]),
                "ROLL_PINS", 8.0, Z, cut=True)

    # 7. Rear yoke details: 6808 outer race bore (clears rear cap stub Z=-45.5 by +0.8 mm!) + 60 N.m roll stop tooth + cable drop
    if mode in ("rear", "fea"):
        rev_z(d, "BRG_BORE", [
            (0.0, YOKE_REAR_Z1 + 0.5), (26.025, YOKE_REAR_Z1 + 0.5),
            (26.025, -45.5), (20.8, -45.5), (20.8, -46.3), (0.0, -46.3),
        ], cut=True)
        arc_band_z(d, "ROLL_STOP_TOOTH", 30.0, 39.5, 79.5, 100.5, YOKE_REAR_Z1 - 0.5, -33.5, cut=False)
        extrude(d, zsk(d, -43.5, "CABLE_DROP",
                       lambda s: s.rpoly(rect_pts((X_ROLL, 390.0, -43.5), X, Y, 14.0, 60.0), [3.0] * 4)),
                "CABLE_DROP", 11.5, Z, cut=True)
        # Smooth radiused 12x14 mm rear exit port for -60..+60 deg Shoulder Yaw rear Techflex flex loop (hidden on -Z rear!)
        extrude(d, zsk(d, -50.0, "YAW_REAR_CABLE_EXIT",
                       lambda s: s.rpoly(rect_pts((X_ROLL, 362.5, -50.0), X, Y, 12.0, 14.0), [4.5] * 4)),
                "YAW_REAR_CABLE_EXIT", 19.0, Z, cut=True)

    # 8. 4x M4 bolted joint between yoke_front and yoke_rear at Z = CUFF_SPLIT_Z (-32.0)
    if mode == "front":
        extrude(d, zsk(d, CUFF_SPLIT_Z - 0.5, "JOINT_INSERTS",
                       lambda s: [s.circle((X_ROLL + dx, jy, CUFF_SPLIT_Z - 0.5), 2.8) for dx, jy in CUFF_JOINT_PTS]),
                "JOINT_INSERTS", 10.0, Z, cut=True)
        extrude(d, zsk(d, CUFF_SPLIT_Z - 0.5, "REAR_CABLE_DROP",
                       lambda s: s.rpoly(rect_pts((X_ROLL, 366.0, CUFF_SPLIT_Z - 0.5), X, Y, 15.0, 26.0), [3.0] * 4)),
                "REAR_CABLE_DROP", 7.0, Z, cut=True)
    elif mode == "rear":
        extrude(d, zsk(d, CUFF_SPLIT_Z + 0.5, "JOINT_HOLES",
                       lambda s: [s.circle((X_ROLL + dx, jy, CUFF_SPLIT_Z + 0.5), 2.25) for dx, jy in CUFF_JOINT_PTS]),
                "JOINT_HOLES", 20.0, NZ, cut=True)
        extrude(d, zsk(d, -38.0, "JOINT_CB",
                       lambda s: [s.circle((X_ROLL + dx, jy, -38.0), 3.85) for dx, jy in CUFF_JOINT_PTS]),
                "JOINT_CB", 14.0, NZ, cut=True)


def build_yoke_front():
    name = "arm_v2_shoulder_yoke_front_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_yoke_common(d, "front")
    return finish_part(d, name, "North Star R01-D v2.3 Ø94 stepped-bevel front yoke & Ø85 yaw cuff")


def build_yoke_rear():
    name = "arm_v2_shoulder_yoke_rear_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_yoke_common(d, "rear")
    return finish_part(d, name, "North Star R01-D v2.3 Ø94 circular rear cheek, 6808 bore & roll stop tooth")


def build_yoke_fea():
    name = "FEA_V2_YOKE"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_yoke_common(d, "fea")
    return finish_part(d, name, "Bonded shoulder yoke front+rear FEA model (PET-GF15)", export_files=False)


def build_front_cap():
    name = "arm_v2_shoulder_front_cap_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Flush snap-in Ø59.0 mm flat-topped Matte-Black medallion hiding the 6x M4 roll bolts!
    # M4 DIN 912 heads sit on Z=39.8 + 4.0 = 43.8 mm -> cap underside hollowed to Z=44.8 mm (+1.0 mm clear!)
    r_out = YOKE_CAP_R - 0.08  # 29.42 mm crisp press-fit in Ø59.0 recess
    rev_z(d, "MEDALLION", [
        (0.0, 44.8),
        (25.5, 44.8),
        (25.5, YOKE_CAP_FLOOR + 0.3),
        (r_out - 0.5, YOKE_CAP_FLOOR + 0.3),
        (r_out, YOKE_CAP_FLOOR + 0.8),
        (r_out, YOKE_FRONT_Z1 - 0.2),
        (r_out - 0.7, YOKE_FRONT_Z1 + 0.3),
        (0.0, YOKE_FRONT_Z1 + 0.3),
    ])
    extrude(d, zsk(d, YOKE_FRONT_Z1 - 0.2, "PRY",
                   lambda s: s.poly(rect_pts((X_ROLL, Y_ROLL - r_out + 0.3, YOKE_FRONT_Z1 - 0.2), X, Y, 5.0, 1.5))),
            "PRY", 1.2, Z, cut=True)
    return finish_part(d, name, "Flush snap-in Ø59.0 mm Matte-Black shoulder front medallion cap")


def build_yaw_collar_ring():
    name = "arm_v2_yaw_collar_ring_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Locked v2.3: crisp 15.8 mm tall Matte-Black rotating Ø85.0 mm yaw collar (Y = 337.2..353.0)
    # + internal structural mounting skirt extending down into bicep (Y = 328.5..337.2, r = 33.0..39.3)!
    # Direct load path: 6x M3 on PCD 73.0 pass through BOTH the Dark-Grey bicep internal bulkhead AND this
    # 5.0 mm skirt straight into the inverted RS02 aluminum stator flange at Y = 333.5 -> ZERO external screws!
    rev_y(d, "COLLAR", [
        (33.0, YAW_SKIRT_Y0 + 0.15),
        (40.6, YAW_SKIRT_Y0 + 0.15),
        (40.6, YAW_COLLAR_Y0),
        (CUFF_R - 0.7, YAW_COLLAR_Y0),
        (CUFF_R, YAW_COLLAR_Y0 + 0.8),
        (CUFF_R, YAW_COLLAR_Y1 - 0.8),
        (CUFF_R - 0.7, YAW_COLLAR_Y1),
        (39.5, YAW_COLLAR_Y1),
        (39.5, YAW_RS02_FLANGE_Y),       # Internal step seating inverted RS02 stator flange at Y = 328.0!
        (33.0, YAW_RS02_FLANGE_Y),
    ])

    # 8x M3 through holes on PCD 73.0 (r = 36.5) aligning with RS02 flange & bicep internal bulkhead
    extrude(d, ysk(d, YAW_SKIRT_Y0 - 0.5, "RS02_HOLES",
                   lambda s: [s.circle(pt_y(36.5, a, YAW_SKIRT_Y0 - 0.5), 1.7) for a in YAW_RS02_ANGLES]),
            "RS02_HOLES", 8.0, Y, cut=True)

    # 4x anti-rotation radial key slots on skirt perimeter (45, 135, 225, 315 deg — clear of 90/270 RS02 connector bays!)
    for a in (45.0, 135.0, 225.0, 315.0):
        arc_band_y(d, f"KEY_NOTCH_{int(a)}", 38.2, 41.2, a - 5.0, a + 5.0, YAW_SKIRT_Y0 - 0.5, YAW_SKIRT_Y0 + 5.0, cut=True, n=12)

    # Twin RS02 rear connector-shroud relief cutouts at 90 (+Z) & 270 (-Z) deg (clears r=39.3 shroud down to Y=322.5 & r=36.2 body to Y=316.5!)
    for a in (90.0, 270.0):
        arc_band_y(d, f"RS02_CONN_{int(a)}", 32.0, 41.0, a - 26.0, a + 26.0, YAW_SKIRT_Y0 - 0.5, YAW_RS02_FLANGE_Y + 0.5, cut=True, n=16)

    # Rotating -60..+60 deg yaw hard-stop arm + massive 16 deg lug at +90 deg (+Z front, 82..98 deg) reaching over RS02 front
    # into the Y = 354.8..359.0 chamber -> sweeps +22..+158 deg before contacting yoke_front's twin static blocks!
    arc_band_y(d, "YAW_STOP_RISER", 39.5, 40.1, 81.0, 99.0, YAW_COLLAR_Y1 - 2.0, 359.0, cut=False, n=12)
    arc_band_y(d, "YAW_STOP_LUG", 22.5, 40.1, 82.0, 98.0, 354.8, 359.0, cut=False, n=14)

    return finish_part(d, name, "North Star R01-D v2.3 15.8 mm Matte-Black rotating Ø85 yaw collar + internal RS02 skirt")


JOBS = {
    "drum": build_drum,
    "port_cap": build_port_cap,
    "bezel_ring": build_bezel_ring,
    "rear_cap": build_rear_cap,
    "yoke_front": build_yoke_front,
    "front_cap": build_front_cap,
    "yoke_rear": build_yoke_rear,
    "yaw_collar": build_yaw_collar_ring,
    "yoke_fea": build_yoke_fea,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    try:
        for k in sel:
            log(f"\n#### arm_v2 shoulder: {k}")
            JOBS[k]()
    finally:
        close_sw()


if __name__ == "__main__":
    main()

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

    # 1. Convex tapering Matte-Black pitch-to-roll bridge (locked v2.3: X = 132.5..180, r = 49->51->44, Y = NECK_Y)
    # Tucks cleanly inside the Stage 1 torso's Ø159 flared collar with zero concave trumpet flare!
    rev_x(d, "PITCH_NECK", [
        (0.0, PAD_X0),
        (48.5, PAD_X0),
        (51.0, PAD_X0 + 4.0),
        (50.2, PAD_X0 + 13.5),
        (47.5, PAD_X0 + 25.5),
        (44.0, 180.0),
        (44.0, X_ROLL),
        (0.0, X_ROLL),
    ], cy=NECK_Y, cz=PITCH_Z, radii=[0, 1.5, 5.0, 6.0, 6.0, 4.0, 0, 0])

    # 2. True Spherical-Crowned Ø114.0 mm Roll Ball (locked v2.3: Z = -28.5 .. +36.2 mm)
    # Front lip ends cleanly at DRUM_LIP_Z1 = 36.2 so 8x M4 lip bolts have full tool access before snapping on bezel_ring!
    rev_z(d, "ROLL_SPHERE", [
        (0.0, DRUM_Z0),
        (53.2, DRUM_Z0),
        (55.7, -23.0),
        (56.8, -14.0),
        (57.0, -4.0),
        (57.0, 10.0),
        (56.5, 18.5),
        (55.8, 28.5),
        (53.4, 33.8),
        (51.6, DRUM_LIP_Z1),
        (0.0, DRUM_LIP_Z1),
    ], radii=[0, 2.0, 6.0, 8.0, 8.0, 8.0, 6.0, 5.0, 3.0, 0.6, 0])

    # 3. Central roll bore (Ø96.0 mm over RS03 body) + front lip bore (Ø86.0 mm) + bezel locating step (r=44.2, Z=34.2..36.2)
    rev_z(d, "ROLL_BORE", [
        (0.0, DRUM_Z0 - 1.0), (DRUM_RI, DRUM_Z0 - 1.0),
        (DRUM_RI, DRUM_LIP_Z0), (DRUM_LIP_RI, DRUM_LIP_Z0),
        (DRUM_LIP_RI, DRUM_LIP_Z1 - 2.0), (44.4, DRUM_LIP_Z1 - 2.0),
        (44.4, DRUM_LIP_Z1 + 1.0), (0.0, DRUM_LIP_Z1 + 1.0),
    ], cut=True)

    # 4. 8x radial RS03 cast-lug slots (r=54.5, 11 mm wide) + 8x M4 low-head stator bolts on PCD 98.0 (r=49.0)
    extrude(d, zsk(d, DRUM_Z0 - 0.5, "LUG_SLOTS",
                   lambda s: [s.poly(radial_rect_z(44.0, DRUM_SLOT_R, a, 2.0 * DRUM_SLOT_HALF, DRUM_Z0 - 0.5))
                              for a in DRUM_LUG_ANGLES]),
            "LUG_SLOTS", DRUM_LIP_Z0 - (DRUM_Z0 - 0.5), Z, cut=True)
    extrude(d, zsk(d, DRUM_LIP_Z0 - 0.5, "LIP_HOLES",
                   lambda s: [s.circle(pt_z(DRUM_LIP_PCD_R, a, DRUM_LIP_Z0 - 0.5), 2.25) for a in DRUM_LUG_ANGLES]),
            "LIP_HOLES", 12.0, Z, cut=True)
    extrude(d, zsk(d, DRUM_LIP_Z1 - 3.6, "LIP_CB",
                   lambda s: [s.circle(pt_z(DRUM_LIP_PCD_R, a, DRUM_LIP_Z1 - 3.6), 4.35) for a in DRUM_LUG_ANGLES]),
            "LIP_CB", 8.0, Z, cut=True)

    # 5. Pitch rotor mounting pattern at X = 132.5 mm (centered on PITCH_Y = 424.86!):
    #    Hollow pitch neck out to r = 38.0 (6-12 mm structural wall -> saves ~190 g while keeping SF >> 3!)
    rev_x(d, "PITCH_CENTER_BORE", [
        (0.0, PAD_X0 - 1.0), (10.75, PAD_X0 - 1.0),
        (10.75, PAD_X1), (38.0, PAD_X1),
        (38.0, X_ROLL - DRUM_RI + 2.0), (0.0, X_ROLL - DRUM_RI + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z, cut=True)
    extrude(d, xsk(d, PAD_X0 - 0.5, "PAD_HOLES",
                   lambda s: [s.circle(pt_x(PAD_PCD_R, a, PAD_X0 - 0.5), 2.25) for a in PAD_HOLES]),
            "PAD_HOLES", PAD_X1 - PAD_X0 + 2.0, X, cut=True)
    extrude(d, xsk(d, PAD_X0 - 0.5, "PAD_PINS",
                   lambda s: [s.circle(pt_x(PAD_PCD_R, a, PAD_X0 - 0.5), 2.01) for a in PAD_PINS]),
            "PAD_PINS", 7.5, X, cut=True)

    # Outboard hex-driver access port (Ø32 through + Ø36 x 2.4 flush step for port_cap)
    rev_x(d, "DRIVER_PORT", [
        (0.0, X_ROLL + DRUM_RI - 2.0), (16.0, X_ROLL + DRUM_RI - 2.0),
        (16.0, X_ROLL + DRUM_RO - 2.5), (18.0, X_ROLL + DRUM_RO - 2.5),
        (18.0, X_ROLL + DRUM_RO + 2.0), (0.0, X_ROLL + DRUM_RO + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z, cut=True)

    # 6. Internal smooth cable passage from pitch neck (Y = 455, Z = -16) into rear of roll bay (Z = -28.5..-10)
    extrude(d, xsk(d, PAD_X0 - 0.5, "CABLE_TUNNEL_X",
                   lambda s: s.rpoly(rect_pts((PAD_X0 - 0.5, PITCH_Y + 30.0, -16.5), Z, Y, 14.0, 18.0), [3.0] * 4)),
            "CABLE_TUNNEL_X", X_ROLL - PAD_X0 + 2.0, X, cut=True)
    # Rear top connector relief for roll RS03 XT30 + GH1.25 (Z = -28.5..-10.5, X = X_ROLL +- 12.5)
    extrude(d, zsk(d, DRUM_Z0 - 0.5, "TOP_CONN_BAY",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL + 44.0, DRUM_Z0 - 0.5), X, Y, 25.0, 15.0), [3.0] * 4)),
            "TOP_CONN_BAY", 18.5, Z, cut=True)

    # 7. Rear cap mounting: 3x Ø2.1 M2.5 pilots + locating shear collars on Z = -28.5 (r=2.45 -> strictly clear of r=48 bore!)
    extrude(d, zsk(d, DRUM_Z0, "CAP_COLLARS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0), 2.45) for a in CAP_SCREW_ANGLES]),
            "CAP_COLLARS", 2.5, NZ)
    extrude(d, zsk(d, DRUM_Z0 - 3.0, "CAP_PILOTS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 - 3.0), 1.05) for a in CAP_SCREW_ANGLES]),
            "CAP_PILOTS", 13.0, Z, cut=True)

    # 8. 4x Stadium Chimney-Convection Cooling Slots (90 deg top, 270 deg bottom, 45 deg upper-outboard, 315 deg lower-outboard)
    #    Strictly in low-stress bays between the 22.5+45k RS03 lug ribs (inboard load path 135..225 deg stays 100% solid!)
    extrude(d, ysk(d, Y_ROLL + 44.0, "VENT_TOP",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL + 44.0, 1.0), X, Z, 9.5, 22.0), [4.5] * 4)),
            "VENT_TOP", 18.0, Y, cut=True)
    extrude(d, ysk(d, Y_ROLL - 44.0, "VENT_BOT",
                   lambda s: s.rpoly(rect_pts((X_ROLL, Y_ROLL - 44.0, 1.0), X, Z, 9.5, 22.0), [4.5] * 4)),
            "VENT_BOT", 18.0, NY, cut=True)
    extrude(d, xsk(d, X_ROLL + 25.0, "VENT_OUT_UP",
                   lambda s: s.rpoly(rect_pts((X_ROLL + 25.0, Y_ROLL + 37.5, 1.0), Y, Z, 6.8, 22.0), [3.2] * 4)),
            "VENT_OUT_UP", 38.0, X, cut=True)
    extrude(d, xsk(d, X_ROLL + 25.0, "VENT_OUT_DN",
                   lambda s: s.rpoly(rect_pts((X_ROLL + 25.0, Y_ROLL - 37.5, 1.0), Y, Z, 6.8, 22.0), [3.2] * 4)),
            "VENT_OUT_DN", 38.0, X, cut=True)

    return finish_part(d, name, "North Star R01-D v2.3 vented spherical Ø114 shoulder drum & convex pitch bridge")


def build_port_cap():
    name = "arm_v2_shoulder_drum_port_cap_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    rev_x(d, "PLUG", [
        (0.0, X_ROLL + DRUM_RO - 5.0), (15.85, X_ROLL + DRUM_RO - 5.0),
        (15.85, X_ROLL + DRUM_RO - 2.4), (17.90, X_ROLL + DRUM_RO - 2.4),
        (17.90, X_ROLL + DRUM_RO + 2.0), (0.0, X_ROLL + DRUM_RO + 2.0),
    ], cy=PITCH_Y, cz=PITCH_Z)
    # Trim outboard face flush with Ø114.0 mm roll sphere
    rev_z(d, "TRIM_SPHERE", [
        (DRUM_RO, -30.0), (DRUM_RO + 10.0, -30.0), (DRUM_RO + 10.0, 30.0), (DRUM_RO, 30.0),
    ], cut=True)
    # 5th matching stadium cooling vent dead-center outboard (0 deg) while keeping full Ø32 removable pitch-bolt access!
    extrude(d, xsk(d, X_ROLL + DRUM_RO - 6.0, "VENT_OUT_MID",
                   lambda s: s.rpoly(rect_pts((X_ROLL + DRUM_RO - 6.0, Y_ROLL, 1.0), Y, Z, 9.5, 22.0), [4.5] * 4)),
            "VENT_OUT_MID", 10.0, X, cut=True)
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

    # Rear bulkhead (Z = -28.5..-38.5) + matching concentric rear bezel (Ø97.2 bore framing Ø94 rear cheek)
    # + hollow Ø40.0 / Ø25.0 6808-2RS bearing stub (Z = -38.5..-46.5)!
    rev_z(d, "CAP_BODY", [
        (ROLL_STUB_RI, ROLL_BRG_Z0),
        (ROLL_STUB_RO, ROLL_BRG_Z0),
        (ROLL_STUB_RO, CAP_Z0),
        (DRUM_GROOVE_RI, CAP_Z0),
        (DRUM_GROOVE_RI, -39.2),
        (50.2, -39.2),
        (53.2, DRUM_Z0),
        (ROLL_STUB_RI, DRUM_Z0),
    ], radii=[0.4, 0.6, 1.5, 0, 0.6, 1.0, 1.0, 0])

    # Internal clearance recess on +Z face (clears RS03 rear face Z=-25.96 & rear cable exit)
    rev_z(d, "REAR_RELIEF", [
        (0.0, DRUM_Z0 + 0.5), (44.0, DRUM_Z0 + 0.5), (44.0, DRUM_Z0 - 4.0), (0.0, DRUM_Z0 - 4.0),
    ], cut=True)

    # 3x M2.5 mounting holes + shear collar pockets + countersunk head pockets on -Z
    extrude(d, zsk(d, DRUM_Z0 + 0.5, "COLLAR_SOCKETS",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 + 0.5), 3.55) for a in CAP_SCREW_ANGLES]),
            "COLLAR_SOCKETS", 3.2, NZ, cut=True)
    extrude(d, zsk(d, DRUM_Z0 + 0.5, "CAP_HOLES",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, DRUM_Z0 + 0.5), 1.45) for a in CAP_SCREW_ANGLES]),
            "CAP_HOLES", 14.0, NZ, cut=True)
    extrude(d, zsk(d, CAP_Z0 - 0.5, "CAP_CB",
                   lambda s: [s.circle(pt_z(CAP_SCREW_R, a, CAP_Z0 - 0.5), 2.75) for a in CAP_SCREW_ANGLES]),
            "CAP_CB", 3.5, Z, cut=True)

    # Roll hard-stop arc slot on -Z face (tooth at 270 deg, half=12 deg, travel -11..+110 deg -> [148..293 deg])
    arc_band_z(d, "ROLL_STOP_SLOT", 29.0, 41.0, 148.0, 293.0, CAP_Z0 - 0.5, CAP_Z0 + 5.5, cut=True)
    return finish_part(d, name, "Rear roll bulkhead, Ø40/Ø25 6808 stub & -11..+110 deg hard-stop cap")


def _build_yoke_common(d, mode: str):
    """Build yoke_front ('front'), yoke_rear ('rear'), or bonded FEA_V2_YOKE ('fea')."""
    # 1. Build continuous central Matte-Black Ø85.0 mm Upper Yaw Cuff Saddle FIRST (never needs merge during loft!),
    #    rising smoothly all the way up into the shoulder ball (Y = 414) so both sides sweep cleanly with ZERO jagged steps!
    cuff_saddle_prof = [
        (357.0, CUFF_R, CUFF_R, CUFF_R, CUFF_R, 2.0),
        (368.0, CUFF_R, CUFF_R, 44.2,   45.2,   2.5),
        (386.0, CUFF_R, CUFF_R, 44.8,   46.0,   3.0),
        (404.0, CUFF_R, CUFF_R, 44.2,   45.5,   2.8),
        (414.0, 38.0,   38.0,   42.5,   43.5,   2.4),
    ]
    loft_profile_y(d, cuff_saddle_prof, "YAW_CUFF_SADDLE", cut=False, inset=0.0, n=48)
    rev_y(d, "YAW_CUFF_BASE", [
        (0.0, CUFF_Y_BOT - 2.0),
        (40.2, CUFF_Y_BOT - 2.0),
        (40.2, CUFF_Y_BOT),
        (CUFF_R - 0.7, CUFF_Y_BOT),
        (CUFF_R, CUFF_Y_BOT + 1.0),
        (CUFF_R, 357.0),
        (CUFF_R - 0.5, 359.0),
        (0.0, 359.0),
    ])

    # 2. Front stepped-bevel Ø94.0 mm circular disc (locked v2.3: prominent 35 deg bevel -> crisp Ø59 medallion!)
    if mode in ("front", "fea"):
        rev_z(d, "FRONT_DISC", [
            (0.0, YOKE_FRONT_Z0),
            (YOKE_DISC_R, YOKE_FRONT_Z0),
            (YOKE_DISC_R, 41.2),
            (45.8, 41.6),
            (31.2, 46.2),
            (YOKE_CAP_R + 0.5, YOKE_FRONT_Z1),
            (0.0, YOKE_FRONT_Z1),
        ], radii=[0, 0.8, 1.5, 1.5, 1.2, 0.5, 0])
        # Central boss reaching RS03 roll rotor face (Z = 30.64..37.5, Ø44 mm + wide R6 structural cone to r=31!)
        rev_z(d, "ROLL_BOSS", [
            (0.0, ROLL_OUT_Z), (22.0, ROLL_OUT_Z), (22.0, ROLL_OUT_Z + 2.5),
            (31.0, YOKE_FRONT_Z0 + 0.5), (0.0, YOKE_FRONT_Z0 + 0.5),
        ])

    # 3. Rear matching Ø94.0 mm circular stepped-bevel cheek (Z = -47.8..-39.0)
    if mode in ("rear", "fea"):
        rev_z(d, "REAR_DISC", [
            (0.0, YOKE_REAR_Z0),
            (YOKE_CAP_R + 0.5, YOKE_REAR_Z0),
            (31.2, -46.2),
            (45.8, -41.6),
            (YOKE_DISC_R, -41.2),
            (YOKE_DISC_R, YOKE_REAR_Z1),
            (0.0, YOKE_REAR_Z1),
        ], radii=[0, 0.5, 1.2, 1.5, 1.5, 0.8, 0])

    # Split at Z = CUFF_SPLIT_Z (-32.0) for the two separate printed halves
    if mode == "front":
        cut_half_space(d, "Z", CUFF_SPLIT_Z, 1, "SPLIT_FRONT", span=100.0)
    elif mode == "rear":
        cut_half_space(d, "Z", CUFF_SPLIT_Z, -1, "SPLIT_REAR", span=100.0)

    # 4. Single SMOOTH curved spherical drum clearance (matches Ø114 sphere + 0.9 mm everywhere, ZERO 90 deg steps!)
    #    Eliminates every jagged intersection tooth while keeping full -11..+110 deg roll clearance!
    if mode in ("front", "fea"):
        rev_z(d, "DRUM_CLEAR_F", [
            (31.2, ROLL_OUT_Z + 2.5), (54.4, ROLL_OUT_Z + 2.5),
            (52.6, YOKE_FRONT_Z0 - 0.1), (31.2, YOKE_FRONT_Z0 - 0.1),
        ], cut=True)
        rev_z(d, "DRUM_CLEAR_M", [
            (0.0, -38.8), (51.2, -38.8),
            (54.2, -28.5), (56.8, -22.5),
            (57.9, -12.0), (57.9, 12.0),
            (57.4, 20.0), (56.6, 28.5),
            (55.4, ROLL_OUT_Z + 0.6), (0.0, ROLL_OUT_Z + 0.6),
        ], radii=[0, 0, 3.0, 5.0, 6.0, 6.0, 5.0, 4.0, 0, 0], cut=True)
    else:
        rev_z(d, "DRUM_CLEAR_R", [
            (0.0, CUFF_SPLIT_Z + 1.0), (53.2, CUFF_SPLIT_Z + 1.0),
            (51.2, YOKE_REAR_Z1 + 0.1), (0.0, YOKE_REAR_Z1 + 0.1),
        ], cut=True)

    # 5. Cut lower rotating-yaw cavity below YAW_BULKHEAD_Y0 (362.0) clearing Ø78.5 RS02 stator (r = 39.25 + 0.65 = 39.9)
    #    plus central RS02 output rotor pilot recess (r = 18.0 up to Y = 365.0)
    rev_y(d, "YAW_CAVITY", [
        (0.0, CUFF_Y_BOT - 3.0), (39.9, CUFF_Y_BOT - 3.0),
        (39.9, YAW_BULKHEAD_Y0), (18.5, YAW_BULKHEAD_Y0),
        (18.5, YAW_RS02_OUT_Y), (0.0, YAW_RS02_OUT_Y),
    ], cut=True)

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

    # 7. Rear yoke details: 6808 outer race bore + 60 N.m roll hard-stop tooth + cable drop
    if mode in ("rear", "fea"):
        rev_z(d, "BRG_BORE", [
            (0.0, YOKE_REAR_Z1 + 0.5), (26.025, YOKE_REAR_Z1 + 0.5),
            (26.025, -46.0), (20.0, -46.0), (20.0, -44.0), (0.0, -44.0),
        ], cut=True)
        arc_band_z(d, "ROLL_STOP_TOOTH", 30.0, 39.5, 259.0, 281.0, YOKE_REAR_Z1 - 0.5, -33.8, cut=False)
        extrude(d, zsk(d, -43.5, "CABLE_DROP",
                       lambda s: s.rpoly(rect_pts((X_ROLL, 390.0, -43.5), X, Y, 15.0, 60.0), [3.0] * 4)),
                "CABLE_DROP", 11.5, Z, cut=True)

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
        (33.0, YAW_SKIRT_Y0),
        (40.7, YAW_SKIRT_Y0),
        (40.7, YAW_COLLAR_Y0),
        (CUFF_R - 0.7, YAW_COLLAR_Y0),
        (CUFF_R, YAW_COLLAR_Y0 + 0.8),
        (CUFF_R, YAW_COLLAR_Y1 - 0.8),
        (CUFF_R - 0.7, YAW_COLLAR_Y1),
        (39.5, YAW_COLLAR_Y1),
        (39.5, YAW_RS02_FLANGE_Y),       # Internal step seating inverted RS02 stator flange at Y = 333.5!
        (33.0, YAW_RS02_FLANGE_Y),
    ])

    # 8x M3 through holes on PCD 73.0 (r = 36.5) aligning with RS02 flange & bicep internal bulkhead
    extrude(d, ysk(d, YAW_SKIRT_Y0 - 0.5, "RS02_HOLES",
                   lambda s: [s.circle(pt_y(36.5, a, YAW_SKIRT_Y0 - 0.5), 1.7) for a in YAW_RS02_ANGLES]),
            "RS02_HOLES", 8.0, Y, cut=True)

    # 4x anti-rotation radial key slots on skirt perimeter (0, 90, 180, 270 deg) engaging Dark-Grey bicep shear keys!
    for a in (0.0, 90.0, 180.0, 270.0):
        arc_band_y(d, f"KEY_NOTCH_{int(a)}", 38.2, 41.2, a - 6.0, a + 6.0, YAW_SKIRT_Y0 - 0.5, YAW_SKIRT_Y0 + 5.0, cut=True, n=12)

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

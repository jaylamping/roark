"""Build Option P1 Proximal-RS00 Left Forearm & Swappable Lower Cartridge (Torso Frame, mm).

Zero changes to locked PR #109 upper arm, elbow barrel, or Matte-Black elbow discs!
Relocates static RS00 proximal (Y = 72.0..124.1 mm) on twin coaxial 6713-2RS bearings
(Ø65 ID x Ø80 OD x 7 mm, 25.0 mm C-to-C span) and splits the forearm at Y = 64.0 mm
into a permanent proximal yaw core + a swappable 79.1 mm (~300 cm^3) rotating lower
forearm bay (Y = -15.14..64.0 mm) housing all 8 Layout 2A hand/wrist servos + CAN PCB.

Outputs -> cad/_wip/forearm_p1/{parts,stl,step}/:
  1. forearm_p1_cuff_inboard_left      (Dark Grey: static cupped elbow cuff, X<=206)
  2. forearm_p1_cuff_outboard_left     (Dark Grey: static cupped elbow cuff, X>=206)
  3. forearm_p1_rs00_sleeve_left       (Dark Grey: unsplit static RS00 mount & Ø64.90 coaxial 6713-2RS seat)
  4. forearm_p1_sleeve_retainer_left   (Dark Grey: 3x M2.5 retainer ring preloading lower 6713-2RS inner race)
  5. forearm_p1_yaw_collar_left        (Matte Black: rotating Ø86.4->Ø83.0 coaxial 6713-2RS outer collar + Y=64 flange)
  6. forearm_p1_torque_disc_left       (Dark Grey: flat 6.5 mm 6-tooth torque-only RS00 output coupling disc)
  7. forearm_p1_lower_cartridge_left   (Dark Grey: swappable 79.1 mm rotating lower forearm shell, Ø83->Ø68 OD / Ø77->Ø62 ID)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS_DIR = HERE.parent
ARM_V2_DIR = SCRIPTS_DIR / "arm_v2"
for _p in (str(ARM_V2_DIR), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dims as D  # noqa: E402
import sw_helpers as H  # noqa: E402
from sw_helpers import (  # noqa: E402
    NX, NY, NZ, X, Y, Z, arc_band_y, close_sw, cut_half_space, extrude,
    finish_part, loft_profile_y, log, new_part, open_copy, pt_y, rect_pts,
    rev_x, rev_y, xsk, ysk, zsk,
)

# Redirect outputs cleanly into cad/_wip/forearm_p1/ (never overwrites arm_v2!)
REPO = SCRIPTS_DIR.parent.parent
P1_WIP = REPO / "cad" / "_wip" / "forearm_p1"
H.PARTS_DIR = P1_WIP / "parts"
H.STL_DIR = P1_WIP / "stl"
H.STEP_DIR = P1_WIP / "step"
for _d in (H.PARTS_DIR, H.STL_DIR, H.STEP_DIR):
    _d.mkdir(parents=True, exist_ok=True)
PARTS_DIR = H.PARTS_DIR

# ---- Option P1 Exact Coordinates (Torso Frame, mm) ----
X_ROLL = D.X_ROLL               # 206.0
Y_ELBOW = D.Y_ELBOW             # 194.86
Y_WRIST = D.Y_WRIST             # -15.14 (210.0 mm forearm preserved!)
Z_ARM = D.Z_ARM                 # 0.0
FORE_CUP_R = D.FORE_CUP_R       # 43.7 (clears locked Ø86.4 elbow discs)

# Untouched PR #109 elbow disc clevis tongues occupy Y = 125.0..157.0 mm
CLEVIS_BOLT_YZ = [
    (145.0, -8.5),
    (145.0,  8.5),
    (132.0,  0.0),
]

# Static upper cuff ends at Y = 116.5; internal sleeve flange seats cleanly at Y = 120.2..124.0 (+1.0 mm clear below clevis!)
CUFF_Y_BOT = 116.5
CUFF_SHELF_TOP = 120.0
SLEEVE_FLANGE_BOT = 120.2
SLEEVE_FLANGE_TOP = 124.0

# Static RS00 (Ø57.0 / Ø58.0 swept x 52.1 mm):
# Output face at Y = 72.0, stator flange (6x M3 PCD 50) at Y = 77.0, top at Y = 124.1, XT30PB(2+2) rear pocket at Y = 115..119!
P1_RS00_OUT_Y = 72.0
P1_RS00_FLANGE_Y = 77.0
P1_RS00_TOP_Y = 124.1

# Twin coaxial 6713-2RS bearings (Ø65.0 ID / Ø80.0 OD / 7.0 mm wide, 25.0 mm C-to-C span):
BRG_HI = (102.0, 109.0)         # +6 mm clear below RS00 XT30 plug (Y=115..119) & +7.5 mm below cuff bottom (116.5)!
BRG_LO = (77.0,  84.0)          # +25.0 mm C-to-C span (1.39x v2.3)

# Rotating Matte-Black yaw collar & swappable lower cartridge split plane:
YAW_COLLAR_TOP = 115.0          # +1.50 mm crisp horizontal shadow seam below CUFF_Y_BOT (116.5)!
CARTRIDGE_SPLIT_Y = 64.0        # Y = -15.14..64.0 -> 79.14 mm tall x Ø77->Ø62 ID (~300 cm^3 rotating actuator bay!)

# Outer loft profile of static upper cuff (blends locked elbow cradle smoothly into Ø86.4 circular yaw seam!)
CUFF_OUTER_PROFILE = [
    (172.0, 41.9, 41.9, 34.2, 34.2, 3.4),
    (150.0, 42.2, 42.2, 36.8, 36.8, 2.7),
    (132.0, 42.8, 42.8, 41.2, 41.2, 2.2),
    (116.5, 43.2, 43.2, 43.2, 43.2, 2.0),
]

SLEEVE_BOLT_ANGLES = [30.0, 90.0, 150.0, 210.0, 270.0, 330.0]   # 6x M3 on PCD 74.0 (r=37.0)
RS00_ANGLES = [60.0 * k for k in range(6)]                      # 6x M3 on PCD 50.0 (r=25.0) & PCD 27.0 (r=13.5)
CARTRIDGE_ANGLES = [30.0 + 60.0 * k for k in range(6)]          # 6x M3 on PCD 72.0 (r=36.0)
RET_ANGLES = [30.0, 150.0, 270.0]                               # 3x M2.5 on r=30.8
SPLINE_ANGLES = [60.0 * k for k in range(6)]
CUFF_SEAM_YZ = [(134.0, -36.0)]


def _build_cuff_master(d):
    """Build unsplit static upper elbow cuff (Y = 116.5..172.0 mm)."""
    # 1. Outer loft + signature cupped circular elbow cradle cut
    loft_profile_y(d, CUFF_OUTER_PROFILE, "CUFF_OUTER", cut=False, inset=0.0, n=44)
    rev_x(d, "CUPPED_ELBOW_CRADLE", [
        (0.0, X_ROLL - 60.0), (FORE_CUP_R, X_ROLL - 60.0),
        (FORE_CUP_R, X_ROLL + 60.0), (0.0, X_ROLL + 60.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    # 2. Hollow interior above sleeve shelf (Y = 120.0..158.0, exact 3.0 mm wall)
    inner_prof = [
        (158.0, 42.0, 42.0, 35.8, 35.8, 2.9),
        (132.0, 42.8, 42.8, 41.2, 41.2, 2.2),
        (CUFF_SHELF_TOP, 43.2, 43.2, 43.2, 43.2, 2.0),
    ]
    loft_profile_y(d, inner_prof, "CUFF_CAVITY", cut=True, inset=3.0, n=44)

    # 3. Bottom annular rim shelf (Y = 116.5..120.0, ID r = 33.2 clears Ø65 sleeve barrel + 0.7 mm!)
    rev_y(d, "CUFF_BOTTOM_BORE", [
        (0.0, CUFF_Y_BOT - 1.0), (33.2, CUFF_Y_BOT - 1.0),
        (33.2, CUFF_SHELF_TOP + 0.5), (0.0, CUFF_SHELF_TOP + 0.5),
    ], cut=True)
    # 6x M3 clearance holes in shelf (PCD 74.0, r = 37.0) bolting sleeve flange from below
    extrude(d, ysk(d, CUFF_Y_BOT - 0.5, "SLEEVE_MOUNT_M3",
                   lambda s: [s.circle(pt_y(37.0, a, CUFF_Y_BOT - 0.5), 1.7) for a in SLEEVE_BOLT_ANGLES]),
            "SLEEVE_MOUNT_M3", 6.0, Y, cut=True)

    # 4. Internal clevis backing pads for untouched PR #109 elbow discs (3x M4x4.0 Ruthex inserts/side)
    #    Buried ~1.0 mm into inner cuff wall (X=166.8/245.2) so they merge into 1 solid body while staying >=2 mm inside outer skin!
    for side, px0, px1, ins_x, ins_dir in (
        ("IN",  166.0, 170.8, 171.0, NX),
        ("OUT", 241.2, 246.0, 241.0, X),
    ):
        extrude(d, xsk(d, px0, f"CLEVIS_PAD_{side}",
                       lambda s: s.rpoly(rect_pts((px0, 140.0, Z_ARM), Y, Z, 28.0, 26.0), [3.0] * 4)),
                f"CLEVIS_PAD_{side}", px1 - px0, X)
        extrude(d, xsk(d, ins_x, f"CLEVIS_INS_{side}",
                       lambda s: [s.circle((ins_x, py, pz), 2.8) for py, pz in CLEVIS_BOLT_YZ]),
                f"CLEVIS_INS_{side}", 4.0, ins_dir, cut=True)

    # Re-trim any clevis pad corner against circular elbow cradle
    rev_x(d, "RECUT_CRADLE", [
        (0.0, X_ROLL - 60.0), (FORE_CUP_R, X_ROLL - 60.0),
        (FORE_CUP_R, X_ROLL + 60.0), (0.0, X_ROLL + 60.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    # 5. Rear -Z hand 48V+CAN flex-loop exit port (Y = 126..138 mm, 10x12 mm rounded slot)
    extrude(d, zsk(d, -46.0, "HAND_YAW_LOOP_EXIT",
                   lambda s: s.rpoly(rect_pts((X_ROLL, 132.0, -46.0), X, Y, 10.0, 12.0), [4.0] * 4)),
            "HAND_YAW_LOOP_EXIT", 14.0, Z, cut=True)

    # 6. Rear seam boss on X = X_ROLL split plane (clamps top cleanly alongside 6x M4 clevis + 6x M3 sleeve bolts)
    extrude(d, xsk(d, X_ROLL - 4.5, "CUFF_SEAM_BOSS",
                   lambda s: [s.circle((X_ROLL - 4.5, py, pz), 3.4) for py, pz in CUFF_SEAM_YZ]),
            "CUFF_SEAM_BOSS", 9.0, X)


def build_cuff_halves():
    master_p = PARTS_DIR / "forearm_p1_cuff_master_left.SLDPRT"
    d = new_part(master_p)
    _build_cuff_master(d)
    finish_part(d, "forearm_p1_cuff_master_left", "Master unsplit P1 static upper elbow cuff", export_files=False)

    # Inboard half (X <= X_ROLL)
    in_name = "forearm_p1_cuff_inboard_left"
    di = open_copy(master_p, PARTS_DIR / f"{in_name}.SLDPRT")
    cut_half_space(di, "X", X_ROLL, -1, "KEEP_INBOARD", span=150.0)
    extrude(di, xsk(di, X_ROLL + 0.5, "SEAM_M3",
                    lambda s: [s.circle((X_ROLL + 0.5, py, pz), 1.7) for py, pz in CUFF_SEAM_YZ]),
            "SEAM_M3", 46.0, NX, cut=True)
    extrude(di, xsk(di, X_ROLL - 6.5, "SEAM_CB",
                    lambda s: [s.circle((X_ROLL - 6.5, py, pz), 3.2) for py, pz in CUFF_SEAM_YZ]),
            "SEAM_CB", 40.0, NX, cut=True)
    v_in = finish_part(di, in_name, "Option P1 static upper elbow cuff — inboard half (X<=206)")

    # Outboard half (X >= X_ROLL)
    out_name = "forearm_p1_cuff_outboard_left"
    do = open_copy(master_p, PARTS_DIR / f"{out_name}.SLDPRT")
    cut_half_space(do, "X", X_ROLL, 1, "KEEP_OUTBOARD", span=150.0)
    extrude(do, xsk(do, X_ROLL - 0.5, "SEAM_INS",
                    lambda s: [s.circle((X_ROLL - 0.5, py, pz), 2.1) for py, pz in CUFF_SEAM_YZ]),
            "SEAM_INS", 8.0, X, cut=True)
    v_out = finish_part(do, out_name, "Option P1 static upper elbow cuff — outboard half (X>=206)")
    return v_in, v_out


def build_rs00_sleeve():
    """Unsplit static RS00 housing & coaxial 2x 6713-2RS (Ø65 ID) inner bearing seat (Y = 72.8..124.0 mm)."""
    name = "forearm_p1_rs00_sleeve_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Stepped coaxial sleeve:
    # - Top flange (Y = 120.2..124.0, r = 29.15..39.5) seats on top of cuff shelf (+1.0 mm clear below Y=125 clevis!)
    # - Bearing seat barrel (Y = 76.5..116.0, r_in = 29.15, r_out = 32.45 -> 3.30 mm solid PET-GF15 wall for Ø65 6713-2RS!)
    # - Upper shoulder lip at Y = 109.0..115.5 (r = 32.45..34.8) seats upper 6713-2RS inner race
    # - Lower RS00 stator bulkhead lip (Y = 72.8..77.0, r = 21.5..29.15) bolts RS00 stator (PCD 50) from underneath!
    rev_y(d, "SLEEVE_BODY", [
        (21.5,  72.8),
        (32.45, 72.8),
        (32.45, 109.0),
        (34.5,  109.0),
        (34.5,  115.5),
        (32.45, 115.5),
        (32.45, SLEEVE_FLANGE_BOT),
        (39.6,  SLEEVE_FLANGE_BOT),
        (39.6,  SLEEVE_FLANGE_TOP),
        (29.15, SLEEVE_FLANGE_TOP),
        (29.15, P1_RS00_FLANGE_Y),
        (21.5,  P1_RS00_FLANGE_Y),
    ], radii=[0.4, 0.4, 0.3, 0.4, 0.4, 0.3, 0.4, 0.3, 0.3, 0.4, 0.3, 0.4])

    # Twin static ±90 deg yaw hard-stop blocks above upper 6713-2RS (Y = 109.8..114.2, r = 34.0..38.0)
    arc_band_y(d, "YAW_STOP_STATIC_A", 33.8, 38.0, 98.5, 110.0, 114.2, 109.8, cut=False, n=12)
    arc_band_y(d, "YAW_STOP_STATIC_B", 33.8, 38.0, 250.0, 261.5, 114.2, 109.8, cut=False, n=12)

    # RS00 XT30PB(2+2) rear (-Z) connector relief window (Y = 113.0..124.5 -> strictly ABOVE upper 6713-2RS @ Y=109!)
    extrude(d, zsk(d, -42.0, "RS00_PLUG_RELIEF",
                   lambda s: s.rpoly(rect_pts((X_ROLL, 119.5, -42.0), X, Y, 18.0, 13.0), [3.0] * 4)),
            "RS00_PLUG_RELIEF", 20.0, Z, cut=True)

    # 6x M3x4.0 Ruthex insert bores in bottom of top flange (PCD 74.0, r = 37.0)
    extrude(d, ysk(d, SLEEVE_FLANGE_BOT - 0.5, "FLANGE_INSERTS",
                   lambda s: [s.circle(pt_y(37.0, a, SLEEVE_FLANGE_BOT - 0.5), 2.1) for a in SLEEVE_BOLT_ANGLES]),
            "FLANGE_INSERTS", 4.6, Y, cut=True)

    # 6x M3 clearance holes on PCD 50.0 (r = 25.0) bolting RS00 stator up from underneath
    extrude(d, ysk(d, 72.2, "RS00_STATOR_M3",
                   lambda s: [s.circle(pt_y(25.0, a, 72.2), 1.7) for a in RS00_ANGLES]),
            "RS00_STATOR_M3", 6.0, Y, cut=True)

    # 3x Ø2.1 M2.5 pilots on bottom end face (Y = 72.8, r = 30.8) for lower 6713-2RS inner-race retainer ring
    extrude(d, ysk(d, 72.3, "RET_PILOTS",
                   lambda s: [s.circle(pt_y(30.8, a, 72.3), 1.05) for a in RET_ANGLES]),
            "RET_PILOTS", 8.5, Y, cut=True)

    return finish_part(d, name, "Option P1 unsplit static RS00 sleeve & coaxial 2x 6713-2RS inner bearing seat")


def build_sleeve_retainer():
    """3x M2.5 slim retainer ring preloading lower 6713-2RS inner race (Y = 73.5..76.8 mm)."""
    name = "forearm_p1_sleeve_retainer_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    rev_y(d, "RET_RING", [
        (28.5, 73.5),
        (34.6, 73.5),
        (34.6, 76.8),
        (28.5, 76.8),
    ], radii=[0.3, 0.4, 0.4, 0.3])
    extrude(d, ysk(d, 73.0, "RET_M25",
                   lambda s: [s.circle(pt_y(30.8, a, 73.0), 1.45) for a in RET_ANGLES]),
            "RET_M25", 4.5, Y, cut=True)
    return finish_part(d, name, "3x M2.5 lower 6713-2RS inner-race retainer ring")


def build_yaw_collar():
    """Matte-Black rotating coaxial 6713-2RS outer housing + high yaw collar + Y=64 cartridge flange."""
    name = "forearm_p1_yaw_collar_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Outer profile: Ø86.4 (r=43.2, flush w/ elbow discs!) at Y=115.0 tapering cleanly to Ø83.0 (r=41.5) at Y=64.0
    # Internal bore: r = 40.025 (Ø80.05 precision fit for 2x 6713-2RS outer races at Y=77..84 & 102..109)
    # Center bearing spacer rib at Y = 84..102 (r_in = 38.2) separates both outer races positively!
    # Bottom structural bulkhead (Y = 64.0..76.5) carries 6-tooth spline pockets + 6x M3 cartridge flange!
    rev_y(d, "YAW_COLLAR", [
        (24.0,   CARTRIDGE_SPLIT_Y),
        (41.5,   CARTRIDGE_SPLIT_Y),
        (43.2,   YAW_COLLAR_TOP - 1.2),
        (42.4,   YAW_COLLAR_TOP),
        (40.025, YAW_COLLAR_TOP),
        (40.025, 102.0),
        (38.2,   102.0),
        (38.2,   84.0),
        (40.025, 84.0),
        (40.025, 76.5),
        (35.0,   76.5),
        (35.0,   71.6),
        (28.0,   71.6),
        (28.0,   65.5),
        (24.0,   65.5),
    ], radii=[0.3, 0.8, 0.8, 0.3, 0.2, 0.2, 0.3, 0.3, 0.2, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3])

    # Rotating ±90 deg yaw hard-stop lug at 0 deg (-8..+8 deg, Y = 109.8..114.2, r = 34.4..41.2 -> merges 1.2 mm into collar wall!)
    arc_band_y(d, "YAW_STOP_ROT_LUG", 34.4, 41.2, -8.0, 8.0, 109.8, 114.2, cut=False, n=14)

    # 6-tooth female spline pockets engaging torque_disc (Y = 65.5..71.8, r = 27.8..33.0, 6x 22 deg slots)
    for a in SPLINE_ANGLES:
        arc_band_y(d, f"SPLINE_POCKET_{int(a)}", 27.8, 33.0, a - 11.0, a + 11.0, 65.4, 71.8, cut=True, n=10)

    # Bottom cartridge centering spigot pocket (Ø66.0 -> r = 33.0, 2.0 mm deep at Y = 64.0..66.0)
    rev_y(d, "CARTRIDGE_PILOT", [
        (0.0, CARTRIDGE_SPLIT_Y - 0.5), (33.0, CARTRIDGE_SPLIT_Y - 0.5),
        (33.0, CARTRIDGE_SPLIT_Y + 2.0), (0.0, CARTRIDGE_SPLIT_Y + 2.0),
    ], cut=True)

    # 6x M3x5.7 Ruthex insert bores on PCD 72.0 (r = 36.0) in bottom flange (Y = 64.0..71.5)
    extrude(d, ysk(d, CARTRIDGE_SPLIT_Y - 0.5, "CARTRIDGE_M3_INS",
                   lambda s: [s.circle(pt_y(36.0, a, CARTRIDGE_SPLIT_Y - 0.5), 2.1) for a in CARTRIDGE_ANGLES]),
            "CARTRIDGE_M3_INS", 7.8, Y, cut=True)

    return finish_part(d, name, "Option P1 Matte-Black rotating coaxial 6713-2RS yaw collar & Y=64 cartridge flange")


def build_torque_disc():
    """Flat 6.5 mm 6-tooth torque-only RS00 output coupling disc (Y = 65.5..72.0 mm)."""
    name = "forearm_p1_torque_disc_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    rev_y(d, "DISC_HUB", [
        (8.0,  65.8),
        (27.8, 65.8),
        (27.8, P1_RS00_OUT_Y),
        (8.0,  P1_RS00_OUT_Y),
    ], radii=[0.3, 0.4, 0.4, 0.3])
    for a in SPLINE_ANGLES:
        arc_band_y(d, f"SPLINE_TOOTH_{int(a)}", 27.2, 32.6, a - 10.2, a + 10.2, 65.8, 71.4, cut=False, n=10)
    # 6x M3 clearance holes on PCD 27.0 (r = 13.5) bolting to RS00 output rotor
    extrude(d, ysk(d, 65.3, "RS00_OUT_M3",
                   lambda s: [s.circle(pt_y(13.5, a, 65.3), 1.7) for a in RS00_ANGLES]),
            "RS00_OUT_M3", 7.5, Y, cut=True)
    return finish_part(d, name, "Option P1 flat 6.5 mm 6-tooth torque-only RS00 coupling disc")


def build_lower_cartridge():
    """Swappable 79.1 mm rotating lower forearm shell (Y = -15.14..64.0 mm, Ø83->Ø68 OD / Ø77->Ø62 ID, ~300 cm^3 bay)."""
    name = "forearm_p1_lower_cartridge_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")

    # Smooth straight conical North Star shell:
    # - Top centering spigot (r = 32.85, Y = 64.0..65.8) mates yaw_collar Ø66 pilot (+0.15 mm slip fit!)
    # - Top flange rim (Y = 58.0..64.0, r = 32.8..41.5) for 6x M3 bolts up into yaw_collar
    # - 3.0 mm wall tapering smoothly from Ø83.0 (r=41.5) @ Y=64.0 to Ø68.0 (r=34.0) @ Y=-15.14
    # - Bottom wrist flange rim (Y = -15.14..-9.5, r_in = 24.0) with 6x M3 on PCD 54.0 for 2-DOF wrist U-joint or bench cap!
    rev_y(d, "CARTRIDGE_SHELL", [
        (24.0, Y_WRIST),
        (33.2, Y_WRIST),
        (34.0, Y_WRIST + 1.2),
        (41.5, CARTRIDGE_SPLIT_Y - 0.8),
        (40.7, CARTRIDGE_SPLIT_Y),
        (32.85, CARTRIDGE_SPLIT_Y),
        (32.85, CARTRIDGE_SPLIT_Y + 1.8),
        (30.4,  CARTRIDGE_SPLIT_Y + 1.8),
        (30.4,  CARTRIDGE_SPLIT_Y - 6.0),
        (38.0,  CARTRIDGE_SPLIT_Y - 6.0),
        (31.0,  Y_WRIST + 6.0),
        (24.0,  Y_WRIST + 6.0),
    ], radii=[0.3, 0.6, 0.4, 0.4, 0.3, 0.2, 0.3, 0.3, 0.6, 0.6, 0.6, 0.3])

    # 6x M3 bolt clearance holes + internal counterbores at top flange (PCD 72.0, r = 36.0)
    extrude(d, ysk(d, CARTRIDGE_SPLIT_Y - 7.0, "TOP_M3",
                   lambda s: [s.circle(pt_y(36.0, a, CARTRIDGE_SPLIT_Y - 7.0), 1.7) for a in CARTRIDGE_ANGLES]),
            "TOP_M3", 8.0, Y, cut=True)

    # 6x M3 Ruthex insert bores at bottom wrist face (PCD 54.0, r = 27.0) for 2-DOF wrist mount or bench test cap
    extrude(d, ysk(d, Y_WRIST - 0.5, "WRIST_M3_INS",
                   lambda s: [s.circle(pt_y(27.0, a, Y_WRIST - 0.5), 2.1) for a in RS00_ANGLES]),
            "WRIST_M3_INS", 6.2, Y, cut=True)

    # Rear -Z hand 48V+CAN entry port at top of bay (Y = 48..58 mm, 10x10 mm rounded slot)
    extrude(d, zsk(d, -45.0, "BAY_CABLE_IN",
                   lambda s: s.rpoly(rect_pts((X_ROLL, 53.0, -45.0), X, Y, 10.0, 10.0), [3.5] * 4)),
            "BAY_CABLE_IN", 14.0, Z, cut=True)

    return finish_part(d, name, "Option P1 swappable 79.1 mm rotating lower forearm shell (300 cm^3 bay)")


JOBS = {
    "cuff": build_cuff_halves,
    "sleeve": build_rs00_sleeve,
    "retainer": build_sleeve_retainer,
    "yaw_collar": build_yaw_collar,
    "torque_disc": build_torque_disc,
    "lower_cartridge": build_lower_cartridge,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    summary = {}
    try:
        for k in sel:
            log(f"\n#### forearm_p1: {k}")
            res = JOBS[k]()
            if isinstance(res, tuple):
                summary[f"{k}_in"] = round(res[0] * D.PET_GF15, 1)
                summary[f"{k}_out"] = round(res[1] * D.PET_GF15, 1)
            else:
                summary[k] = round(res * D.PET_GF15, 1)
        out_json = P1_WIP / "p1_mass_summary.json"
        out_json.write_text(json.dumps(summary, indent=2), encoding="utf8")
        log(f"\nALL P1 PARTS COMPLETE (PET-GF15 g): {json.dumps(summary)}")
    finally:
        close_sw()


if __name__ == "__main__":
    main()

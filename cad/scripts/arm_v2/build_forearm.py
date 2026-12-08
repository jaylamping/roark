"""Build Clean-Sheet North Star R01-D v2.3 Elbow Discs, Cupped Forearm & Wrist (10 parts + 2 FEA models).

Parts built directly in Stage 1 Torso Frame (mm) -> cad/_wip/arm_v2/{parts,stl,step}/:
  1. arm_v2_elbow_disc_inboard_left   (Matte Black: 12.5 mm Ø86.4 circular disc + internal clevis tongue + 6808 bore + 120 deg stop slot)
  2. arm_v2_elbow_disc_outboard_left  (Matte Black: 12.5 mm Ø86.4 circular disc + internal clevis tongue + RS02 output boss)
  3. arm_v2_elbow_cap_inboard_left    (Matte Black: flush snap-in Ø66.4 medallion covering 6.5 mm loom coil pocket)
  4. arm_v2_elbow_cap_outboard_left   (Matte Black: flush snap-in Ø66.4 medallion hiding 6x M4 elbow output bolts)
  5. arm_v2_forearm_inboard_left      (Dark Grey: inboard half X<=206 of cupped-top straight cone Ø84->Ø70)
  6. arm_v2_forearm_outboard_left     (Dark Grey: outboard half X>=206 of cupped-top straight cone Ø84->Ø70)
  7. arm_v2_wrist_stub_ring_left      (Dark Grey: unsplit static RS00 bulkhead + Ø40/Ø25 twin-6808 bearing stub + ±170 deg stop)
  8. arm_v2_wrist_collar_left         (Matte Black: bold 22.9 mm rotating wrist collar + twin-6808 hub + 6-tooth spline + hand mount)
  9. arm_v2_wrist_drive_shaft_left    (Dark Grey: rotating RS00 output flange + Ø21/Ø15 hollow shaft + 6-tooth spline)
 10. arm_v2_wrist_stub_retainer_left  (Dark Grey: 3x M2.5 end cap preloading twin 6808-2RS inner races)
  + FEA_V2_FORE.SLDPRT                (Bonded forearm + twin elbow discs FEA model)
  + FEA_V2_WRIST.SLDPRT               (Bonded rotating wrist collar + splined drive shaft FEA model)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from dims import *
from sw_helpers import *

# 3x M4 bolts per internal elbow clevis tongue (strictly inside Y=126..154, Z=+-14 -> >= 1.6 mm solid outer skin!)
CLEVIS_BOLT_YZ = [
    (145.0, -8.5),
    (145.0,  8.5),
    (132.0,  0.0),
]
# 2x M3 rear-inboard seam posts on X = X_ROLL split plane (facing torso -Z -> 100% spotless front & sides;
# top & bottom are already clamped 360 deg by 6x M4 elbow clevis bolts + 6x M3 wrist_stub_ring bolts!)
FORE_SEAM_YZ = [
    (114.0, -30.4),
    (76.0,  -32.2),
]
RS00_STATOR_ANGLES = [60.0 * k for k in range(6)]
STUB_RIM_ANGLES = [30.0 + 60.0 * k for k in range(6)]
WRIST_RET_ANGLES = [30.0, 150.0, 270.0]


def _add_elbow_disc(d, side: str, fea_bonded: bool = False):
    """Add inboard ('in') or outboard ('out') Matte-Black circular Ø86.4 elbow disc + hidden internal clevis tongue."""
    sgn = -1.0 if side == "in" else 1.0
    x_in = ELBOW_IN_X1 if side == "in" else ELBOW_OUT_X0       # 176.4 or 235.6 (inner face toward barrel)
    x_out = ELBOW_IN_X0 if side == "in" else ELBOW_OUT_X1      # 163.9 or 248.1 (outer face)

    # 1. Exact v2.3 circular Matte-Black elbow disc (Ø86.4 mm, 12.5 mm thick!)
    p_disc = [
        (0.0, x_in),
        (ELBOW_DISC_R - 2.0, x_in),
        (ELBOW_DISC_R, x_in + sgn * 1.8),
        (ELBOW_DISC_R, x_out - sgn * 2.2),
        (ELBOW_DISC_R - 2.4, x_out),
        (0.0, x_out),
    ]
    rev_x(d, f"ELBOW_DISC_{side.upper()}", p_disc, cy=Y_ELBOW, cz=Z_ARM)

    # 2. Strengthened hidden internal structural clevis tongue tucked 100% INSIDE the cupped Dark-Grey forearm shell!
    #    Inboard tongue: X = 171.0..176.4 (+0.2 mm FDM clearance to forearm pad X=170.8 & +0.6 mm clear of barrel X=177.0!)
    #    Outboard tongue: X = 235.6..241.0 (+0.2 mm FDM clearance to forearm pad X=241.2 & +0.6 mm clear of barrel X=235.0!)
    tx0 = 171.0 if side == "in" else 235.6
    tx1 = 176.4 if side == "in" else 241.0
    extrude(d, xsk(d, tx0, f"TONGUE_{side.upper()}",
                   lambda s: s.rpoly(rect_pts((tx0, 141.0, Z_ARM), Y, Z, 32.0, 28.0), [4.0] * 4)),
            f"TONGUE_{side.upper()}", tx1 - tx0, X)

    if side == "in":
        # 6808-2RS outer-race bore (Ø52.05, r=26.025, X = 169.4..176.4) + 6.5 mm braided-loom coil pocket + Ø66.6 cap recess!
        rev_x(d, "IN_BRG_AND_CAP", [
            (0.0, x_in + 0.5), (26.025, x_in + 0.5),
            (26.025, 169.2), (31.5, 169.2),
            (31.5, 165.8), (ELBOW_CAP_R + 0.1, 165.8),
            (ELBOW_CAP_R + 0.1, x_out - 0.5), (0.0, x_out - 0.5),
        ], cy=Y_ELBOW, cz=Z_ARM, cut=True)
        # Exact 0..108 deg elbow flexion hard-stop arc slot (r=27.4..35.4, receives upper-arm lug at 180 +- 11 deg -> [168.5..299.5 deg]!)
        arc_band_x(d, "ELBOW_STOP_SLOT", 27.4, 35.4, 168.5, 299.5, x_in + 0.4, 171.2, cut=True, n=48)
        # Internal wire slot dropping cleanly from 6808 coil pocket behind top of TONGUE_IN into hollow forearm (Y=152..176, Z=-18..+6!)
        extrude(d, xsk(d, 170.0, "IN_LOOM_EXIT",
                       lambda s: s.rpoly(rect_pts((170.0, 164.0, Z_ARM - 6.0), Y, Z, 24.0, 24.0), [4.0] * 4)),
                "IN_LOOM_EXIT", 7.0, X, cut=True)
    else:
        # Outboard central boss reaching RS02 output face (X = 232.5..236.0, Ø36 + R3 root)
        rev_x(d, "OUT_RS02_BOSS", [
            (0.0, ELBOW_RS02_OUT_X), (18.5, ELBOW_RS02_OUT_X),
            (18.5, x_in - 1.5), (22.5, x_in + 0.5), (0.0, x_in + 0.5),
        ], cy=Y_ELBOW, cz=Z_ARM)
        # Ø66.6 flush medallion recess on outboard face (X = 242.5..248.1 -> M4 DIN 912 heads sit at X=240.0..244.0!)
        rev_x(d, "OUT_CAP_RECESS", [
            (0.0, 242.5), (ELBOW_CAP_R + 0.1, 242.5),
            (ELBOW_CAP_R + 0.1, x_out + 0.5), (0.0, x_out + 0.5),
        ], cy=Y_ELBOW, cz=Z_ARM, cut=True)
        # RS02 output pattern: Ø16 center bore, 6x M4 on PCD 24.0 (r=12.0), 3x Ø4 locating pins!
        extrude(d, xsk(d, ELBOW_RS02_OUT_X - 0.5, "OUT_BORE",
                       lambda s: s.circle((ELBOW_RS02_OUT_X - 0.5, Y_ELBOW, Z_ARM), 8.0)),
                "OUT_BORE", 14.0, X, cut=True)
        extrude(d, xsk(d, ELBOW_RS02_OUT_X - 0.5, "OUT_HOLES",
                       lambda s: [s.circle(pt_x(12.0, 30.0 + 60.0 * k, ELBOW_RS02_OUT_X - 0.5, Y_ELBOW, Z_ARM), 2.2) for k in range(6)]),
                "OUT_HOLES", 14.0, X, cut=True)
        extrude(d, xsk(d, 239.5, "OUT_CB",
                       lambda s: [s.circle(pt_x(12.0, 30.0 + 60.0 * k, 239.5, Y_ELBOW, Z_ARM), 3.85) for k in range(6)]),
                "OUT_CB", 6.0, X, cut=True)
        extrude(d, xsk(d, ELBOW_RS02_OUT_X - 0.5, "OUT_PINS",
                       lambda s: [s.circle(pt_x(12.0, 120.0 * k, ELBOW_RS02_OUT_X - 0.5, Y_ELBOW, Z_ARM), 2.01) for k in range(3)]),
                "OUT_PINS", 7.0, X, cut=True)

    # 3x M4 through holes + counterbores on tongue inner face (bolted radially outward into Dark-Grey forearm inserts!)
    if not fea_bonded:
        extrude(d, xsk(d, tx0 - 0.5, f"TONGUE_M4_{side.upper()}",
                       lambda s: [s.circle((tx0 - 0.5, py, pz), 2.25) for py, pz in CLEVIS_BOLT_YZ]),
                f"TONGUE_M4_{side.upper()}", (tx1 - tx0) + 1.0, X, cut=True)
        cb_x = tx1 - 3.6 if side == "in" else tx0 + 3.6
        cb_dir = X if side == "in" else NX
        extrude(d, xsk(d, cb_x, f"TONGUE_CB_{side.upper()}",
                       lambda s: [s.circle((cb_x, py, pz), 3.9) for py, pz in CLEVIS_BOLT_YZ]),
                f"TONGUE_CB_{side.upper()}", 5.0, cb_dir, cut=True)


def build_elbow_disc_inboard():
    name = "arm_v2_elbow_disc_inboard_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _add_elbow_disc(d, "in", fea_bonded=False)
    return finish_part(d, name, "North Star R01-D v2.3 12.5 mm Matte-Black Ø86.4 inboard elbow disc")


def build_elbow_disc_outboard():
    name = "arm_v2_elbow_disc_outboard_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _add_elbow_disc(d, "out", fea_bonded=False)
    return finish_part(d, name, "North Star R01-D v2.3 12.5 mm Matte-Black Ø86.4 outboard elbow disc")


def _build_elbow_cap(side: str):
    sgn = -1.0 if side == "in" else 1.0
    name = f"arm_v2_elbow_cap_{'inboard' if side == 'in' else 'outboard'}_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    x_out = ELBOW_IN_X0 if side == "in" else ELBOW_OUT_X1       # 163.9 or 248.1
    x_cap = x_out + sgn * 1.1                                   # 162.8 or 249.2 (exact v2.3 proud crown!)
    x_seat = 165.6 if side == "in" else 242.8
    x_hollow = 165.0 if side == "in" else 245.2                 # clears 165.8 pocket floor (+0.2 mm) & M4 heads (+1.2 mm)!
    r_out = ELBOW_CAP_R - 0.06                                  # 33.14 mm crisp press-fit in Ø66.6 recess
    rev_x(d, "ELBOW_MEDALLION", [
        (0.0, x_hollow),
        (r_out - 3.6, x_hollow),
        (r_out - 3.6, x_seat),
        (r_out - 0.5, x_seat),
        (r_out, x_seat + sgn * 0.5),
        (r_out, x_out + sgn * 0.6),
        (r_out - 1.2, x_cap),
        (0.0, x_cap),
    ], cy=Y_ELBOW, cz=Z_ARM)
    # Tiny pry notch on bottom rim (Y = Y_ELBOW - r_out)
    extrude(d, xsk(d, x_out, "PRY",
                   lambda s: s.poly(rect_pts((x_out, Y_ELBOW - r_out + 0.4, Z_ARM), Y, Z, 1.6, 5.0))),
            "PRY", 2.0, X if sgn > 0 else NX, cut=True)
    return finish_part(d, name, f"Flush snap-in Ø66.4 Matte-Black {side} elbow medallion cap")


def build_elbow_cap_inboard():
    return _build_elbow_cap("in")


def build_elbow_cap_outboard():
    return _build_elbow_cap("out")


def _build_forearm_master(d, fea_bonded: bool = False):
    """Build complete cupped-top straight conical Dark-Grey forearm (exact locked v2.3!) in Torso Frame."""
    # 1. Loft straight conical outer shell rising to Y = 172.0 (exact FORE_PROFILE)
    loft_profile_y(d, FORE_PROFILE, "FORE_OUTER", cut=False, inset=0.0, n=44)

    # 2. THE SIGNATURE v2.3 CUPPED CIRCULAR ELBOW CRADLE CUT!
    #    A single pure X-axis cylindrical revolve cut (r = FORE_CUP_R = 43.7 mm around Y_ELBOW = 194.86, Z_ARM = 0)
    #    trims the top rim into a razor-smooth circular arc hugging both Ø86.4 Matte-Black elbow discs!
    rev_x(d, "CUPPED_ELBOW_CRADLE", [
        (0.0, X_ROLL - 60.0), (FORE_CUP_R, X_ROLL - 60.0),
        (FORE_CUP_R, X_ROLL + 60.0), (0.0, X_ROLL + 60.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    # 3. Hollow forearm interior cleanly (exact 3.0 mm wall via inset lofted cut from Y = 158 down to Y = 43.5 -> wide open for elbow cable!)
    inner_prof = [
        (158.0, 41.8, 41.8, 34.8, 34.8, 3.0),
        (132.0, 41.0, 41.0, 35.8, 35.8, 2.35),
        (110.0, 39.6, 39.6, 36.2, 36.2, 2.15),
        (76.0,  37.8, 37.8, 36.0, 36.0, 2.05),
        (43.5,  36.4, 36.4, 35.6, 35.6, 2.0),
    ]
    loft_profile_y(d, inner_prof, "FORE_CAVITY", cut=True, inset=FORE_WALL, n=44)

    # Option 5A: Smooth 10x12 mm rear exit port (Y = 50..62, -Z rear) for future dexterous hand cable (+-90 deg wrist flex loop!)
    if not fea_bonded:
        extrude(d, zsk(d, -42.0, "HAND_REAR_CABLE_EXIT",
                       lambda s: s.rpoly(rect_pts((X_ROLL, 56.0, -42.0), X, Y, 10.0, 12.0), [4.0] * 4)),
                "HAND_REAR_CABLE_EXIT", 16.0, Z, cut=True)

    # 4. Lower rotating-wrist-sleeve bore (Y = 9.2..39.5, r = 32.0 clears wrist collar dark neck r = 31.6 & sleeve r = 30.6!)
    #    Leaves solid internal annular rim shelf at Y = 39.5..43.5 (ID r = 27.5); wrist_stub_ring seats cleanly ON TOP at Y = 43.7..48.0!
    rev_y(d, "WRIST_CAVITY", [
        (0.0, FORE_Y_BOT - 1.0), (32.0, FORE_Y_BOT - 1.0),
        (32.0, 39.5), (27.5, 39.5),
        (27.5, 44.0), (0.0, 44.0),
    ], cut=True)
    # 6x M3 clearance holes in the Y = 39.5..43.5 internal rim shelf on PCD 60.0 (r = 30.0) bolting wrist_stub_ring from below!
    extrude(d, ysk(d, 39.0, "STUB_RIM_HOLES",
                   lambda s: [s.circle(pt_y(30.0, a, 39.0), 1.7) for a in STUB_RIM_ANGLES]),
            "STUB_RIM_HOLES", 6.0, Y, cut=True)

    # 5. Internal clevis backing pads tucked strictly >= 1.1 mm INSIDE curved forearm cone (zero outer square, zero dot!)
    #    Inboard pad: X = 168.6..170.8 (tongue seats at 170.8..176.4); Outboard pad: X = 241.2..243.4 (tongue at 235.6..241.2)
    for side, px0, px1, ins_x, ins_dir in (
        ("IN",  168.6, 170.8, 171.0, NX),
        ("OUT", 241.2, 243.4, 241.0, X),
    ):
        extrude(d, xsk(d, px0, f"CLEVIS_PAD_{side}",
                       lambda s: s.rpoly(rect_pts((px0, 140.0, Z_ARM), Y, Z, 28.0, 26.0), [3.0] * 4)),
                f"CLEVIS_PAD_{side}", px1 - px0, X)
        if not fea_bonded:
            # 3x M4x4.0 short Ruthex inserts (3.8 mm deep from 241.2 -> stops at 245.0, >= 1.6 mm clear of outer cone!)
            extrude(d, xsk(d, ins_x, f"CLEVIS_INS_{side}",
                           lambda s: [s.circle((ins_x, py, pz), 2.8) for py, pz in CLEVIS_BOLT_YZ]),
                    f"CLEVIS_INS_{side}", 4.0, ins_dir, cut=True)

    # Re-trim any clevis pad corner outside the pure r = FORE_CUP_R (43.7 mm) circular elbow cradle!
    rev_x(d, "RECUT_CRADLE", [
        (0.0, X_ROLL - 60.0), (FORE_CUP_R, X_ROLL - 60.0),
        (FORE_CUP_R, X_ROLL + 60.0), (0.0, X_ROLL + 60.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    # Crisp 0.8 mm lower bevel at wrist seam (Y = 9.2..10.2) cut cleanly AFTER straight-cone loft (zero spline wave!)
    rev_y(d, "WRIST_BEVEL", [
        (34.2, FORE_Y_BOT - 0.5), (37.0, FORE_Y_BOT - 0.5),
        (37.0, FORE_Y_BOT + 1.2), (35.0, FORE_Y_BOT + 1.2),
        (34.2, FORE_Y_BOT),
    ], cut=True)

    # 6. Internal M3 seam bosses on X = X_ROLL split plane (r = 3.2 mm -> +0.5 mm clear of RS00 r=28.5 & zero dimples!)
    extrude(d, xsk(d, X_ROLL - 4.5, "FORE_SEAM_BOSSES",
                   lambda s: [s.circle((X_ROLL - 4.5, py, pz), 3.2) for py, pz in FORE_SEAM_YZ]),
            "FORE_SEAM_BOSSES", 9.0, X)

    # 7. For bonded FEA model, merge both elbow discs directly into the cupped forearm
    if fea_bonded:
        _add_elbow_disc(d, "in", fea_bonded=True)
        _add_elbow_disc(d, "out", fea_bonded=True)


def build_forearm_master_and_halves():
    master_p = PARTS_DIR / "arm_v2_forearm_master_left.SLDPRT"
    d = new_part(master_p)
    _build_forearm_master(d, fea_bonded=False)
    finish_part(d, "arm_v2_forearm_master_left", "Master unsplit v2.3 Dark-Grey cupped forearm", export_files=False)

    # Inboard Half (X <= X_ROLL): counterbored M3 seam holes from inboard side
    in_name = "arm_v2_forearm_inboard_left"
    di = open_copy(master_p, PARTS_DIR / f"{in_name}.SLDPRT")
    cut_half_space(di, "X", X_ROLL, -1, "KEEP_INBOARD", span=150.0)
    extrude(di, xsk(di, X_ROLL + 0.5, "SEAM_HOLES",
                    lambda s: [s.circle((X_ROLL + 0.5, py, pz), 1.7) for py, pz in FORE_SEAM_YZ]),
            "SEAM_HOLES", 46.0, NX, cut=True)
    extrude(di, xsk(di, X_ROLL - 6.5, "SEAM_CB",
                    lambda s: [s.circle((X_ROLL - 6.5, py, pz), 3.2) for py, pz in FORE_SEAM_YZ]),
            "SEAM_CB", 40.0, NX, cut=True)
    finish_part(di, in_name, "North Star R01-D v2.3 cupped-top Dark-Grey forearm — inboard half (X<=206)")

    # Outboard Half (X >= X_ROLL): 4x M3x5.7 Ruthex insert bores on X = X_ROLL
    out_name = "arm_v2_forearm_outboard_left"
    do = open_copy(master_p, PARTS_DIR / f"{out_name}.SLDPRT")
    cut_half_space(do, "X", X_ROLL, 1, "KEEP_OUTBOARD", span=150.0)
    extrude(do, xsk(do, X_ROLL - 0.5, "SEAM_INSERTS",
                    lambda s: [s.circle((X_ROLL - 0.5, py, pz), 2.1) for py, pz in FORE_SEAM_YZ]),
            "SEAM_INSERTS", 8.0, X, cut=True)
    finish_part(do, out_name, "North Star R01-D v2.3 cupped-top Dark-Grey forearm — outboard half (X>=206)")


def build_wrist_stub_ring():
    name = "arm_v2_wrist_stub_ring_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Static unsplit structural RS00 bulkhead + continuous Ø40.0 / Ø25.0 twin-6808-2RS bearing stub!
    # Outer flange (r=27.2..32.8, Y=43.7..48.0) seats cleanly ON TOP of forearm rim (Y=43.5, +0.2 mm FDM gap!).
    # Inner stepped bulkhead (r=18.6..27.2, Y=42.8..48.0) supports 6x M3 RS00 stator bolts (r=25.0) & clears Ø35 drive-shaft
    # top flange (r=17.5, Y=45.0..48.0) by +1.1 mm radial & +0.7 mm axial (recess floor Y=44.3)!
    rev_y(d, "STUB_RING", [
        (12.5, WRIST_STUB_BOT_Y),
        (19.95, WRIST_STUB_BOT_Y),
        (19.95, 39.0),
        (21.5, 42.8),
        (27.2, 42.8),
        (27.2, 43.7),
        (32.8, 43.7),
        (32.8, WRIST_STUB_TOP_Y),
        (18.6, WRIST_STUB_TOP_Y),
        (18.6, 44.3),
        (12.5, 44.3),
    ], radii=[0.4, 0.5, 0.6, 0.6, 0.3, 0.3, 0.3, 0.3, 0.3, 0.4, 0.3])

    # Twin static ±90 deg wrist yaw hard-stop blocks above upper 6808 (98.5..110.0 & 250.0..261.5 deg, r = 21.8..25.8, Y = 39.0..43.2)
    # Placed cleanly between 60/120 & 240/300 deg RS00 mounting bolts so every screw has full underside wrench access!
    arc_band_y(d, "WRIST_STOP_STATIC_A", 21.8, 25.8, 98.5, 110.0, 43.2, 39.0, cut=False, n=12)
    arc_band_y(d, "WRIST_STOP_STATIC_B", 21.8, 25.8, 250.0, 261.5, 43.2, 39.0, cut=False, n=12)
    # 6x M3 holes on PCD 50.0 (r = 25.0) bolting RS00 stator from underneath
    extrude(d, ysk(d, 42.0, "RS00_HOLES",
                   lambda s: [s.circle(pt_y(25.0, a, 42.0), 1.7) for a in RS00_STATOR_ANGLES]),
            "RS00_HOLES", 7.0, Y, cut=True)
    # 6x M3x4.0 Ruthex insert bores on PCD 60.0 (r = 30.0) in bottom of flange (Y = 43.7..48.0) locking cleanly to forearm rim!
    extrude(d, ysk(d, 43.2, "RIM_INSERTS",
                   lambda s: [s.circle(pt_y(30.0, a, 43.2), 2.1) for a in STUB_RIM_ANGLES]),
            "RIM_INSERTS", 5.5, Y, cut=True)
    # 3x Ø2.1 M2.5 pilots on bottom end face (Y = 12.0, r = 16.2) for wrist_stub_retainer!
    extrude(d, ysk(d, WRIST_STUB_BOT_Y - 0.5, "RET_PILOTS",
                   lambda s: [s.circle(pt_y(16.2, a, WRIST_STUB_BOT_Y - 0.5), 1.05) for a in WRIST_RET_ANGLES]),
            "RET_PILOTS", 11.0, Y, cut=True)
    return finish_part(d, name, "Unsplit static RS00 bulkhead & Ø40/Ø25 twin-6808 wrist bearing stub")


def _build_wrist_collar_geom(d, with_shaft_bonded: bool = False):
    # Bold 22.9 mm rotating Matte-Black wrist collar (locked v2.3: Y = -15.14..+7.8, Ø70.0 -> Ø68.0 mm)
    # + dark recessed shadow neck (r = 31.6 -> +0.4 mm clear inside r = 32.0 forearm lower bore!)
    # + internal twin-6808 outer-race housing sleeve (r = 26.025..30.6, Y = 10.4..38.6)!
    rev_y(d, "WRIST_COLLAR", [
        (12.0, WRIST_CUFF_Y0),
        (WRIST_R_BOT - 1.4, WRIST_CUFF_Y0),
        (WRIST_R_BOT, WRIST_CUFF_Y0 + 1.8),
        (WRIST_R_TOP, WRIST_CUFF_Y1 - 1.2),
        (WRIST_R_TOP - 0.8, WRIST_CUFF_Y1),
        (31.6, WRIST_CUFF_Y1),
        (31.6, 10.4),
        (30.6, 10.4),
        (30.6, 38.6),
        (26.025, 38.6),
        (26.025, 12.2),
        (22.5, 12.2),
        (22.5, 8.2),
        (14.2, 8.2),
        (14.2, 1.5),
        (12.0, 1.5),
    ])
    # Internal lightening annulus inside wrist collar (r = 19.5..29.5, Y = -5.8..+7.2 -> saves ~75 g at distal wrist tip
    # while preserving a solid 9.3 mm bottom hand-mount flange for M3x5.7 inserts & 5.0 mm roof under 6808 bearing!)
    rev_y(d, "WRIST_LIGHTEN", [
        (19.5, WRIST_CUFF_Y0 + 9.4),
        (29.5, WRIST_CUFF_Y0 + 9.4),
        (29.5, 7.2),
        (22.5, 7.2),
        (22.5, 1.5),
        (19.5, 1.5),
    ], cut=True)
    rev_y(d, "HAND_PILOT", [
        (0.0, WRIST_CUFF_Y0 - 0.5), (17.5, WRIST_CUFF_Y0 - 0.5),
        (17.5, WRIST_CUFF_Y0 + 2.0), (0.0, WRIST_CUFF_Y0 + 2.0),
    ], cut=True)
    extrude(d, ysk(d, WRIST_CUFF_Y0 - 0.5, "HAND_M3_INSERTS",
                   lambda s: [s.circle(pt_y(25.0, a, WRIST_CUFF_Y0 - 0.5), 2.1) for a in RS00_STATOR_ANGLES]),
            "HAND_M3_INSERTS", 8.5, Y, cut=True)

    if with_shaft_bonded:
        _add_drive_shaft_geom(d, bonded=True)
    else:
        # 6-tooth splined female pockets (Y = 1.5..8.2, r = 13.8..18.5, 6x 22 deg slots) engaging wrist_drive_shaft!
        for a in WRIST_SPLINE_DOGS:
            arc_band_y(d, f"SPLINE_SLOT_{int(a)}", 13.5, 18.6, a - 11.0, a + 11.0, 1.4, 8.4, cut=True, n=10)
        # Rotating ±90 deg wrist yaw hard-stop lug at 0 deg (-8..+8 deg): base flange Y=38.0..39.1 (clears forearm rim Y=39.5 by +0.4 mm)
        # + beefy 16 deg vertical stop block strictly inside r=22.0..26.8, Y=39.0..42.4 (+0.7 mm clear of rim r=27.5 & +0.5 mm clear of stub root!)
        arc_band_y(d, "WRIST_STOP_BASE", 22.0, 30.2, -8.0, 8.0, 38.0, 39.1, cut=False, n=14)
        arc_band_y(d, "WRIST_STOP_LUG", 22.0, 26.8, -8.0, 8.0, 39.0, 42.4, cut=False, n=14)


def _add_drive_shaft_geom(d, bonded: bool = False):
    # Beefed-up rotating RS00 drive shaft: Ø23.4 OD / Ø13.0 ID (+0.80 mm clear in Ø25 stub & +0.70 mm clear in Ø24.8 retainer!)
    # Top flange at Y = 45.0..48.0 (+0.7 mm axially clear above wrist_stub_ring inner step at Y = 44.3!)
    rev_y(d, "DRIVE_SHAFT", [
        (6.5, 1.8),
        (14.0, 1.8),
        (14.0, 8.0),
        (11.7, 8.0),
        (11.7, 45.0),
        (17.5, 45.0),
        (17.5, RS00_OUT_Y),
        (6.5, RS00_OUT_Y),
    ], radii=[0, 0.4, 0.4, 1.5, 1.0, 0.4, 0.4, 0])
    for a in WRIST_SPLINE_DOGS:
        arc_band_y(d, f"SPLINE_TOOTH_{int(a)}", 13.4, 18.4, a - 10.2, a + 10.2, 1.8, 7.9, cut=False, n=10)
    # 6x M3 holes on PCD 27.0 (r = 13.5) bolting to RS00 output rotor
    extrude(d, ysk(d, 44.0, "RS00_OUT_M3",
                   lambda s: [s.circle(pt_y(13.5, a, 44.0), 1.7) for a in RS00_STATOR_ANGLES]),
            "RS00_OUT_M3", 5.0, Y, cut=True)


def build_wrist_collar():
    name = "arm_v2_wrist_collar_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_wrist_collar_geom(d, with_shaft_bonded=False)
    return finish_part(d, name, "North Star R01-D v2.3 bold 22.9 mm Matte-Black rotating wrist collar")


def build_wrist_drive_shaft():
    name = "arm_v2_wrist_drive_shaft_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _add_drive_shaft_geom(d, bonded=False)
    return finish_part(d, name, "Rotating 6-tooth splined RS00 wrist drive shaft (Ø23.4/Ø13.0 hollow)")


def build_wrist_stub_retainer():
    name = "arm_v2_wrist_stub_retainer_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # 3x M2.5 end cap at Y = 9.0..11.85 (+0.15 mm clear of stub end, Ø24.8 ID -> +0.70 mm clear around Ø23.4 drive shaft!)
    rev_y(d, "WRIST_RET", [
        (12.4, WRIST_STUB_BOT_Y - 3.0),
        (21.8, WRIST_STUB_BOT_Y - 3.0),
        (21.8, WRIST_STUB_BOT_Y - 0.15),
        (12.4, WRIST_STUB_BOT_Y - 0.15),
    ], radii=[0.3, 0.5, 0.3, 0.3])
    extrude(d, ysk(d, WRIST_STUB_BOT_Y - 3.5, "WRIST_RET_HOLES",
                   lambda s: [s.circle(pt_y(16.2, a, WRIST_STUB_BOT_Y - 3.5), 1.45) for a in WRIST_RET_ANGLES]),
            "WRIST_RET_HOLES", 5.0, Y, cut=True)
    return finish_part(d, name, "3x M2.5 retainer cap preloading twin 6808-2RS wrist bearings")


def build_fore_fea():
    name = "FEA_V2_FORE"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_forearm_master(d, fea_bonded=True)
    return finish_part(d, name, "Bonded cupped forearm + twin elbow discs FEA model (PET-GF15)", export_files=False)


def build_wrist_fea():
    name = "FEA_V2_WRIST"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_wrist_collar_geom(d, with_shaft_bonded=True)
    return finish_part(d, name, "Bonded rotating wrist collar + splined drive shaft FEA model (PET-GF15)", export_files=False)


JOBS = {
    "disc_in": build_elbow_disc_inboard,
    "disc_out": build_elbow_disc_outboard,
    "cap_in": build_elbow_cap_inboard,
    "cap_out": build_elbow_cap_outboard,
    "forearm": build_forearm_master_and_halves,
    "stub_ring": build_wrist_stub_ring,
    "wrist_collar": build_wrist_collar,
    "drive_shaft": build_wrist_drive_shaft,
    "wrist_retainer": build_wrist_stub_retainer,
    "fore_fea": build_fore_fea,
    "wrist_fea": build_wrist_fea,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    try:
        for k in sel:
            log(f"\n#### arm_v2 forearm: {k}")
            JOBS[k]()
    finally:
        close_sw()


if __name__ == "__main__":
    main()

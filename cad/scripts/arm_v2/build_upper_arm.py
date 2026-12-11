"""Build Clean-Sheet North Star R01-D v2.3 Upper Arm / Bicep & Elbow Barrel (4 Dark-Grey parts + 1 FEA model).

Parts built directly in Stage 1 Torso Frame (mm) -> cad/_wip/arm_v2/{parts,stl,step}/:
  1. arm_v2_bicep_front_left          (Front half Z>=0 of Ø85->Ø62 athletic Dark-Grey bicep & Ø85x58 elbow barrel)
  2. arm_v2_bicep_back_left           (Rear half Z<=0 of Dark-Grey bicep & elbow barrel + rear M3 seam screws)
  3. arm_v2_elbow_rs02_ring_left      (Internal stepped RS02 elbow mounting ring: 6x M3 PCD 73 + 4 shear keys)
  4. arm_v2_elbow_stub_retainer_left  (2x M2.5 clamping retainer cap locking split 6808-2RS inboard elbow stub)
  + FEA_V2_UPPER.SLDPRT               (Bonded upper-arm + RS02 ring structural model for SolidWorks FEA)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from dims import *
from sw_helpers import *

BICEP_SEAM_POSTS = [
    # (x, y) on Z = 0 split plane: embedded ~0.8 mm into 3 mm wall & >=2.1 mm inside outer skin (zero dimples!)
    (X_ROLL - 35.4, 306.0),
    (X_ROLL + 35.4, 306.0),
    (X_ROLL - 26.2, 246.0),
    (X_ROLL + 26.2, 246.0),
]
ELBOW_RING_HOLES = [30.0, 60.0, 120.0, 150.0, 210.0, 240.0, 300.0, 330.0]


def _build_upper_master(d, include_ring_bonded: bool = False):
    """Build complete hollow unsplit North Star v2.3 Upper Arm + Elbow Barrel in Torso Frame."""
    # 1. Loft smooth athletic Dark-Grey bicep (exact locked v2.3 BICEP_PROFILE, extending into elbow barrel at Y=198)
    outer_prof = list(BICEP_PROFILE) + [(198.0, 27.6, 27.6, 14.5, 33.8, 2.1)]
    loft_profile_y(d, outer_prof, "BICEP_OUTER", cut=False, inset=0.0, n=44)

    # 2. Revolved Ø85.0 x 58.0 mm Dark-Grey elbow center barrel (exact v2.3: X = 177.0..235.0, r = 42.5)
    rev_x(d, "ELBOW_BARREL", [
        (0.0, ELBOW_DRUM_X0),
        (ELBOW_DRUM_R - 2.0, ELBOW_DRUM_X0),
        (ELBOW_DRUM_R, ELBOW_DRUM_X0 + 2.0),
        (ELBOW_DRUM_R, ELBOW_DRUM_X1 - 2.0),
        (ELBOW_DRUM_R - 2.0, ELBOW_DRUM_X1),
        (0.0, ELBOW_DRUM_X1),
    ], cy=Y_ELBOW, cz=Z_ARM)

    # 3. Hollow bicep interior cleanly with exact 3.0 mm inset lofted cut (tracks BICEP_PROFILE 1:1 -> zero wall breakthrough!)
    inner_prof = [
        (314.0, 41.9, 41.9, 41.8, 41.9, 2.0),
        (300.0, 41.0, 41.0, 40.5, 41.4, 2.0),
        (280.0, 38.8, 38.8, 37.6, 39.8, 2.0),
        (260.0, 35.4, 35.4, 27.5, 38.0, 2.05),
        (242.0, 31.2, 31.2, 16.5, 36.2, 2.1),
        (228.0, 28.5, 28.5, 14.5, 34.8, 2.1),
        (220.0, 27.8, 27.8, 14.5, 33.8, 2.1),
    ]
    loft_profile_y(d, inner_prof, "BICEP_CAVITY", cut=True, inset=BICEP_WALL, n=44)

    # 4. Top Inverted-RS02 Yaw Socket & Bulkhead (Y = 314.0..337.0):
    #    - Upper recess r=40.85 (Y=320.0..337.5) receives Matte-Black yaw_collar_ring's r=40.6 internal skirt!
    #    - 6.0 mm solid structural bulkhead (Y=314.0..320.0) with Ø65.5 (r=32.75) bore clearing RS02 rear Ø65!
    rev_y(d, "YAW_SOCKET_BORE", [
        (0.0, 313.0), (32.75, 313.0),
        (32.75, YAW_SKIRT_Y0), (40.85, YAW_SKIRT_Y0),
        (40.85, BICEP_TOP_Y + 1.0), (0.0, BICEP_TOP_Y + 1.0),
    ], radii=[0, 2.0, 1.5, 0.5, 0, 0], cut=True)
    # 4x radial anti-rotation shear keys engaging yaw_collar_ring notches (45, 135, 225, 315 deg — clear of 90/270 RS02 connector bays!)
    for a in (45.0, 135.0, 225.0, 315.0):
        arc_band_y(d, f"YAW_KEY_{int(a)}", 38.4, 41.2, a - 4.2, a + 4.2, YAW_SKIRT_Y0, YAW_SKIRT_Y0 + 4.4, cut=False, n=10)
    # Twin RS02 rear connector-housing relief notches at 90 (+Z) & 270 (-Z) deg (clears r=36.17 rear cover to Y=316.5!)
    for a in (90.0, 270.0):
        arc_band_y(d, f"YAW_RS02_CONN_{int(a)}", 31.5, 37.5, a - 26.0, a + 26.0, 313.0, YAW_SKIRT_Y0 + 0.5, cut=True, n=16)
    # 8x M3 through holes on PCD 73.0 (r=36.5) passing upward through bicep shelf & yaw collar into RS02 stator!
    extrude(d, ysk(d, 313.0, "YAW_RS02_HOLES",
                   lambda s: [s.circle(pt_y(36.5, a, 313.0), 1.7) for a in YAW_RS02_ANGLES]),
            "YAW_RS02_HOLES", 10.0, Y, cut=True)

    # 5. Internal Elbow Barrel Bores (X = 177.0..235.0):
    #    - Outboard RS02 stator bay: r = 39.55 (Ø79.1 clearing Ø78.5 RS02), X = 201.0..235.5
    #    - Internal RS02 mounting rib: X = 194.0..201.0 (r_in = 34.5 if separate ring, or bonded 6x M3 ring for FEA)
    #    - Inboard cable bay: X = 183.0..194.0 (r = 37.5, open straight up into hollow bicep!)
    #    - Inboard bulkhead wall: X = 177.0..183.0 (6.0 mm solid wall)
    rib_ri = 32.75 if include_ring_bonded else 35.0
    rev_x(d, "ELBOW_BORE", [
        (0.0, ELBOW_DRUM_X0 + 6.0), (37.5, ELBOW_DRUM_X0 + 6.0),
        (37.5, ELBOW_RING_X0), (rib_ri, ELBOW_RING_X0),
        (rib_ri, ELBOW_RING_X1), (39.55, ELBOW_RING_X1),
        (39.55, ELBOW_DRUM_X1 + 1.0), (0.0, ELBOW_DRUM_X1 + 1.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    if include_ring_bonded:
        extrude(d, xsk(d, ELBOW_RING_X0 - 0.5, "ELBOW_RS02_HOLES_FEA",
                       lambda s: [s.circle(pt_x(36.5, a, ELBOW_RING_X0 - 0.5, Y_ELBOW, Z_ARM), 1.7) for a in ELBOW_RING_HOLES]),
                "ELBOW_RS02_HOLES_FEA", 9.0, X, cut=True)
    else:
        # 4x radial key pockets in rib (45, 135, 225, 315 deg) locking arm_v2_elbow_rs02_ring_left against 17 N.m torque!
        for a in (45.0, 135.0, 225.0, 315.0):
            arc_band_x(d, f"ELBOW_KEY_SLOT_{int(a)}", 34.5, 39.2, a - 8.0, a + 8.0, ELBOW_RING_X0 - 0.2, ELBOW_RING_X1 + 0.2, cut=True, n=12)
    # Twin RS02 rear connector-shroud relief notches at 90 (+Z) & 270 (-Z) deg (clears r=39.3 shroud & r=36.2 rear cover!)
    for a in (90.0, 270.0):
        arc_band_x(d, f"ELBOW_RS02_CONN_{int(a)}", 32.0, 39.8, a - 27.5, a + 27.5, ELBOW_RING_X0 - 0.5, ELBOW_RING_X1 + 0.5, cut=True, n=16)

    # (BICEP_CAVITY down to Y=220 already opens wide into ELBOW_BORE top Y=232.4 across X=183..230 -> clean wire pass-through!)

    # 6. Inboard 6808-2RS Hollow Bearing Stub (X = 169.0..177.0, Ø40.0 OD / Ø25.0 ID silicone grommet bore!)
    rev_x(d, "ELBOW_STUB", [
        (12.5, ELBOW_STUB_X0),
        (19.95, ELBOW_STUB_X0),
        (19.95, ELBOW_DRUM_X0 + 0.5),
        (12.5, ELBOW_DRUM_X0 + 0.5),
    ], cy=Y_ELBOW, cz=Z_ARM, radii=[0.4, 0.5, 0, 0])
    # Bore Ø25.0 mm central cable tunnel all the way through inboard bulkhead into elbow cable bay
    rev_x(d, "ELBOW_STUB_BORE", [
        (0.0, ELBOW_STUB_X0 - 1.0), (12.5, ELBOW_STUB_X0 - 1.0),
        (12.5, ELBOW_DRUM_X0 + 7.0), (0.0, ELBOW_DRUM_X0 + 7.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)
    # 2x Ø2.1 M2.5 pilot holes on stub end face (X = 169.0, r = 16.2, at Z = +-8, Y = Y_ELBOW +- 14) for stub_retainer!
    extrude(d, xsk(d, ELBOW_STUB_X0 - 0.5, "STUB_PILOTS",
                   lambda s: [s.circle((ELBOW_STUB_X0 - 0.5, Y_ELBOW, Z_ARM + 16.2), 1.05),
                              s.circle((ELBOW_STUB_X0 - 0.5, Y_ELBOW, Z_ARM - 16.2), 1.05)]),
            "STUB_PILOTS", 11.0, X, cut=True)

    # 7. 120 deg Elbow Hard-Stop Lug projecting inboard (X = 171.8..177.2, r = 28.0..34.8, bottom 180 +- 11 deg)
    arc_band_x(d, "ELBOW_STOP_LUG", 28.0, 34.8, 169.0, 191.0, ELBOW_DRUM_X0 + 0.5, 171.8, cut=False, n=18)

    # 7b. Annular elbow-disc sweep relief cuts (clears Ø86.4 Matte-Black discs across full 0..120 deg flexion by +0.6 mm!)
    rev_x(d, "DISC_SWEEP_IN", [
        (35.5, 162.0), (44.0, 162.0), (44.0, ELBOW_DRUM_X0), (35.5, ELBOW_DRUM_X0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)
    rev_x(d, "DISC_SWEEP_OUT", [
        (35.5, ELBOW_DRUM_X1), (44.0, ELBOW_DRUM_X1), (44.0, 250.0), (35.5, 250.0),
    ], cy=Y_ELBOW, cz=Z_ARM, cut=True)

    # 8. 4x Internal M3 Seam Bosses on Z = 0 split plane (r = 3.9 mm -> zero exterior dimple, solid merge into 3 mm wall!)
    extrude(d, zsk(d, -4.5, "SEAM_BOSSES",
                   lambda s: [s.circle((px, py, -4.5), 3.9) for px, py in BICEP_SEAM_POSTS]),
            "SEAM_BOSSES", 9.0, Z)
    # Trim any seam boss protrusion outside outer bicep skin? No: positions are safely >= 4.5 mm inside outer skin!


def build_upper_master_and_halves():
    # Step 1: Build master unsplit solid
    master_p = PARTS_DIR / "arm_v2_upper_master_left.SLDPRT"
    d = new_part(master_p)
    _build_upper_master(d, include_ring_bonded=False)
    finish_part(d, "arm_v2_upper_master_left", "Master unsplit v2.3 Dark-Grey upper arm", export_files=False)

    # Step 2: Front Half (Z >= 0) + 4x M3x5.7 Ruthex insert bores (Ø4.2 x 7.5 mm deep from Z = 0)
    fn = "arm_v2_bicep_front_left"
    df = open_copy(master_p, PARTS_DIR / f"{fn}.SLDPRT")
    cut_half_space(df, "Z", 0.0, 1, "KEEP_FRONT", span=150.0)
    extrude(df, zsk(df, -0.5, "SEAM_INSERTS",
                    lambda s: [s.circle((px, py, -0.5), 2.1) for px, py in BICEP_SEAM_POSTS]),
            "SEAM_INSERTS", 8.0, Z, cut=True)
    finish_part(df, fn, "North Star R01-D v2.3 Dark-Grey bicep & elbow barrel — front half (Z>=0)")

    # Step 3: Back Half (Z <= 0) + 4x M3 clearance holes & rear counterbores + smooth 12x14 mm yaw flex-loop entry port!
    bn = "arm_v2_bicep_back_left"
    db = open_copy(master_p, PARTS_DIR / f"{bn}.SLDPRT")
    cut_half_space(db, "Z", 0.0, -1, "KEEP_BACK", span=150.0)
    extrude(db, zsk(db, 0.5, "SEAM_HOLES",
                    lambda s: [s.circle((px, py, 0.5), 1.7) for px, py in BICEP_SEAM_POSTS]),
            "SEAM_HOLES", 46.0, NZ, cut=True)
    extrude(db, zsk(db, -6.5, "SEAM_CB",
                    lambda s: [s.circle((px, py, -6.5), 3.2) for px, py in BICEP_SEAM_POSTS]),
            "SEAM_CB", 40.0, NZ, cut=True)
    # Rear -Z braided trunk entry port below inverted Yaw RS02 (Y = 296..310 -> directly into hollow bicep & Tier-2 fuse bay!)
    extrude(db, zsk(db, -48.0, "YAW_REAR_CABLE_ENTRY",
                    lambda s: s.rpoly(rect_pts((X_ROLL, 303.0, -48.0), X, Y, 12.0, 14.0), [4.5] * 4)),
            "YAW_REAR_CABLE_ENTRY", 16.0, Z, cut=True)
    finish_part(db, bn, "North Star R01-D v2.3 Dark-Grey bicep & elbow barrel — back half (Z<=0)")


def build_elbow_rs02_ring():
    name = "arm_v2_elbow_rs02_ring_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Stepped internal RS02 mounting ring (X = 190.5..201.0):
    # - Continuous rear tie-ring at X=190.5..192.8 (r=33.2..37.2, behind RS02 connector bays z=-36.5 -> 1 solid body!)
    # - Main stepped collar at X=192.8..201.0 (r_in=33.2 clears Ø65 RS02 rear cap; r_out=34.85 seats in bicep rib + 4 keys to r=39.0!)
    rev_x(d, "RING", [
        (33.2, 190.5),
        (37.2, 190.5),
        (37.2, 192.8),
        (34.85, 192.8),
        (34.85, ELBOW_RING_X1),
        (33.2, ELBOW_RING_X1),
    ], cy=Y_ELBOW, cz=Z_ARM)
    for a in (45.0, 135.0, 225.0, 315.0):
        arc_band_x(d, f"KEY_{int(a)}", 34.0, 39.0, a - 7.2, a + 7.2, ELBOW_RING_X0, ELBOW_RING_X1, cut=False, n=12)
    # 8x M3 on PCD 73.0 (r = 36.5) with counterbores on -X side (M3x16 + Ø6 washer)
    extrude(d, xsk(d, 190.0, "RS02_HOLES",
                   lambda s: [s.circle(pt_x(36.5, a, 190.0, Y_ELBOW, Z_ARM), 1.7) for a in ELBOW_RING_HOLES]),
            "RS02_HOLES", 12.0, X, cut=True)
    extrude(d, xsk(d, 190.0, "RS02_CB",
                   lambda s: [s.circle(pt_x(36.5, a, 190.0, Y_ELBOW, Z_ARM), 3.2) for a in ELBOW_RING_HOLES]),
            "RS02_CB", 7.0, X, cut=True)
    # Twin RS02 connector-shroud cutouts at 90 (+Z) & 270 (-Z) deg across X = 192.8..201.5 (rear tie-ring at 190.5..192.8 stays intact!)
    for a in (90.0, 270.0):
        arc_band_x(d, f"RING_RS02_CONN_{int(a)}", 32.0, 39.8, a - 27.5, a + 27.5, 192.8, ELBOW_RING_X1 + 0.5, cut=True, n=16)
    return finish_part(d, name, "Internal stepped RS02 elbow mounting ring (6x M3 PCD 73 + 4 shear keys)")


def build_elbow_stub_retainer():
    name = "arm_v2_elbow_stub_retainer_left"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    # Clamping retainer cap (X = 166.3..168.85 -> +0.15 mm FDM clearance to stub face X=169.0!)
    rev_x(d, "RETAINER", [
        (12.5, ELBOW_STUB_X0 - 2.7),
        (21.8, ELBOW_STUB_X0 - 2.7),
        (21.8, ELBOW_STUB_X0 - 0.15),
        (12.5, ELBOW_STUB_X0 - 0.15),
    ], cy=Y_ELBOW, cz=Z_ARM, radii=[0.3, 0.5, 0.3, 0.3])
    extrude(d, xsk(d, ELBOW_STUB_X0 - 3.0, "RET_HOLES",
                   lambda s: [s.circle((ELBOW_STUB_X0 - 3.0, Y_ELBOW, Z_ARM + 16.2), 1.45),
                              s.circle((ELBOW_STUB_X0 - 3.0, Y_ELBOW, Z_ARM - 16.2), 1.45)]),
            "RET_HOLES", 5.0, X, cut=True)
    return finish_part(d, name, "2x M2.5 clamping retainer locking split 6808-2RS elbow bearing stub")


def build_upper_fea():
    name = "FEA_V2_UPPER"
    d = new_part(PARTS_DIR / f"{name}.SLDPRT")
    _build_upper_master(d, include_ring_bonded=True)
    return finish_part(d, name, "Bonded upper arm + elbow barrel FEA model (PET-GF15)", export_files=False)


JOBS = {
    "halves": build_upper_master_and_halves,
    "rs02_ring": build_elbow_rs02_ring,
    "stub_retainer": build_elbow_stub_retainer,
    "upper_fea": build_upper_fea,
}


def main():
    sel = sys.argv[1:] or list(JOBS.keys())
    try:
        for k in sel:
            log(f"\n#### arm_v2 upper_arm: {k}")
            JOBS[k]()
    finally:
        close_sw()


if __name__ == "__main__":
    main()

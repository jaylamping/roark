#!/usr/bin/env python3
"""Automated 3D geometry, clash, wall-thickness, and ROM audit for Phase 2 shoulder parts (Drum Rev C, Cap Rev 2, Ring Rev 2, Cover Rev 2)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "cad" / "scripts"))
sys.path.insert(0, str(REPO / "tools" / "cad"))
from cad_daddy import find_cad_daddy_root  # noqa: E402

CAD_DADDY = find_cad_daddy_root()
sys.path.insert(0, str(CAD_DADDY / "solidworks"))
import sheet  # noqa: E402
import left_arm_audit as A  # noqa: E402

RX, RY, PZ, ROLL_OUT = 170.49, 424.86, -0.014, 30.64


def rot_roll(deg: float) -> np.ndarray:
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    o = np.array([RX, RY, 0.0])
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = o - R @ o
    return M


def run_audit(tag: str = "phase2_revC", fork_tag: str = "fork_optC") -> int:
    W = REPO / "cad" / "_wip" / "shoulder-pass1"
    d_dir = W / f"stl_look_{tag}"
    f_dir = W / f"stl_look_{fork_tag}"
    rs03_stl = CAD_DADDY / "_wip" / "robstride_info" / "_measured" / "rs03_official_2026.stl"

    drum = sheet.read_stl(d_dir / "drum.stl")
    cap = sheet.read_stl(d_dir / "cap.stl")
    ring = sheet.read_stl(d_dir / "ring.stl")
    cover = sheet.read_stl(d_dir / "cover.stl")
    ff = sheet.read_stl(f_dir / "fork_front.stl")
    fr = sheet.read_stl(f_dir / "fork_rear.stl")

    # Official 2026 RS03 in roll position (model is in meters -> *1000, output at Z=0 facing -Z -> Rz(180) + flip Z)
    rs03_raw = sheet.read_stl(rs03_stl)
    pts = rs03_raw.reshape(-1, 3)
    if (pts.max() - pts.min()) < 1.0:
        rs03_raw = rs03_raw * 1000.0
    # In official RS03 STEP: output face at Z=0, body extends to Z=+56.6; roll RS03 output is at Z=ROLL_OUT facing +Z, body extends -Z
    # Check housing bump angle in official STEP: bump at +90 deg -> rotate so bump faces -X (180 deg) => Rz(+90) after Rx(180)
    M_roll = np.eye(4)
    # Rx(180) maps +Z -> -Z, +Y -> -Y; then Rz(-90) maps -Y -> +X, wait: bump was at +90 (+Y) -> after Rx(180) it's at -Y (-90) -> Rz(-90) puts it at -X (180)!
    R_rx = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)
    R_rz = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)  # -90 deg
    M_roll[:3, :3] = R_rz @ R_rx
    M_roll[:3, 3] = [RX, RY, ROLL_OUT]
    rs03_roll = A.transform_tris(rs03_raw, M_roll)

    print(f"=== PHASE 2 AUDIT ({tag} + {fork_tag}) ===", flush=True)
    print("\n1. Static pairwise solid clashes (0.25 mm inset):", flush=True)
    for nm, ma, mb in [
        ("drum <-> cap", drum, cap),
        ("drum <-> ring", drum, ring),
        ("ring <-> cover", ring, cover),
        ("drum <-> fork_front(0°)", drum, ff),
        ("cap  <-> fork_rear(0°)", cap, fr),
        ("drum <-> roll_RS03(2026)", drum, rs03_roll),
        ("cap  <-> roll_RS03(2026)", cap, rs03_roll),
    ]:
        r = A.check_solid_clash(ma, mb, inset=0.25)
        print(f"  {nm:28s}: clash={r['clash']} hits={r['hits']}", flush=True)

    print("\n2. Roll-stop ROM clashes (-11°, +110°):", flush=True)
    for deg in (-11.0, 110.0):
        M = rot_roll(deg)
        ff_r = A.transform_tris(ff, M)
        fr_r = A.transform_tris(fr, M)
        for nm, ma, mb in [
            (f"roll {deg:+.0f}° fork_front <-> drum", ff_r, drum),
            (f"roll {deg:+.0f}° fork_front <-> ring", ff_r, ring),
            (f"roll {deg:+.0f}° fork_rear  <-> cap", fr_r, cap),
            (f"roll {deg:+.0f}° fork_rear  <-> ring", fr_r, ring),
        ]:
            r = A.check_solid_clash(ma, mb, inset=0.25)
            print(f"  {nm:34s}: clash={r['clash']} hits={r['hits']}", flush=True)

    print("\n3. Critical solid-wall interior probes (100% solid = PASS):", flush=True)
    # (a) Drum front lip rim wall outside LIP_CB (r = 53.6..55.4 at Z = 35.7, all 8 lug angles)
    lip_pts = []
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        for r_ in (53.8, 54.4, 55.0):
            for z_ in (33.5, 34.8, 35.7):
                lip_pts.append([RX + r_ * math.cos(a), RY + r_ * math.sin(a), z_])
    lip_pts = np.array(lip_pts)
    print(f"  Drum lip outer wall (r=53.8..55.0, Z=33.5..35.7): {int(sheet.inside(drum, lip_pts).sum())}/{len(lip_pts)} solid", flush=True)

    # (b) Drum spoke backing wall behind 4.5 mm M3 inserts (X = 98.3..99.7 at r = 46, 5 spoke angles)
    spk_pts = []
    for k in range(5):
        a = math.radians(108.0 + 72.0 * k)
        for x_ in (98.3, 99.0, 99.7):
            spk_pts.append([x_, RY + 46.0 * math.cos(a), PZ + 46.0 * math.sin(a)])
    spk_pts = np.array(spk_pts)
    print(f"  Drum spoke backing behind M3 inserts (X=98.3..99.7): {int(sheet.inside(drum, spk_pts).sum())}/{len(spk_pts)} solid", flush=True)

    # (c) Drum pitch pad 3xØ4 dowel holes open (X=97.5..104.0) & backed (X=105.0..108.0)
    pin_open, pin_back = [], []
    for a_deg in (-104.0, 16.0, 136.0):
        a = math.radians(a_deg)
        y_, z_ = RY + 15.2 * math.cos(a), PZ + 15.2 * math.sin(a)
        for x_ in (98.0, 101.0, 103.5):
            pin_open.append([x_, y_, z_])
        for x_ in (105.2, 106.5, 108.0):
            pin_back.append([x_, y_, z_])
    print(f"  Drum pitch dowel bores OPEN (should be 0/{len(pin_open)}):   {int(sheet.inside(drum, np.array(pin_open)).sum())}/{len(pin_open)}", flush=True)
    print(f"  Drum pitch dowel backing SOLID (X=105.2..108):    {int(sheet.inside(drum, np.array(pin_back)).sum())}/{len(pin_back)}", flush=True)

    # (d) Rear cap outer rim outside COLLAR_SOCKETS (r = 53.5..55.2 at Z = -30.0)
    cap_pts = []
    for a_deg in (0.0, 180.0, 270.0):
        a = math.radians(a_deg)
        for r_ in (53.5, 54.3, 55.1):
            for z_ in (-29.2, -30.5, -32.0):
                cap_pts.append([RX + r_ * math.cos(a), RY + r_ * math.sin(a), z_])
    cap_pts = np.array(cap_pts)
    print(f"  Rear cap rim wall outside collars (r=53.5..55.1): {int(sheet.inside(cap, cap_pts).sum())}/{len(cap_pts)} solid", flush=True)

    # (e) Rear cap OTS Amazon 25 mm silicone grommet seat (Ø25.0 collar at Z=-45.0..-46.6, Ø32.0 chamber at Z=-37..-41)
    grom_open, grom_wall = [], []
    for a_deg in range(0, 360, 45):
        a = math.radians(a_deg)
        for z_ in (-46.5, -45.5, -42.0, -39.0):
            grom_open.append([RX + 11.8 * math.cos(a), RY + 11.8 * math.sin(a), z_])
        for z_ in (-46.0, -45.2):
            grom_wall.append([RX + 14.0 * math.cos(a), RY + 14.0 * math.sin(a), z_])
        for z_ in (-44.0, -41.0):
            grom_wall.append([RX + 18.0 * math.cos(a), RY + 18.0 * math.sin(a), z_])
    print(f"  Rear cap OTS 25mm grommet bore OPEN (0/{len(grom_open)}):      {int(sheet.inside(cap, np.array(grom_open)).sum())}/{len(grom_open)}", flush=True)
    print(f"  Rear cap stub wall SOLID ({len(grom_wall)}/{len(grom_wall)}):              {int(sheet.inside(cap, np.array(grom_wall)).sum())}/{len(grom_wall)}", flush=True)

    # (f) Happy Curves 3D Bezier conduit continuity (Power 16x8.0 & Signal 10x6.5 centerlines 100% OPEN from X=101 to Z=-28.5)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import envelope as EV
    p_ctrl, s_ctrl = EV.trunk_curves()
    ts_p = np.linspace(0.02, 0.98, 40)
    p_pts, _ = EV.bezier3(*p_ctrl, ts_p)
    s_pts, _ = EV.bezier3(*s_ctrl, ts_p)
    print(f"  Drum Happy Curves Power centerline OPEN (0/40):   {int(sheet.inside(drum, p_pts).sum())}/40", flush=True)
    print(f"  Drum Happy Curves Signal centerline OPEN (0/40):  {int(sheet.inside(drum, s_pts).sum())}/40", flush=True)

    print("\n4. Thin-wall scans (< 1.2 mm):", flush=True)
    for nm, m_ in (("drum", drum), ("cap", cap), ("ring", ring), ("cover", cover), ("fork_front", ff), ("fork_rear", fr)):
        tw = A.scan_thin_walls(m_, min_wall_mm=1.2, n_samples=3500)
        print(f"  {nm:10s}: min={tw['min_wall_mm']} mm, thin_count={tw['thin_count']}, top3={tw['worst'][:3]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(run_audit(*(sys.argv[1:] or [])))

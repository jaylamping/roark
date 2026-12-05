#!/usr/bin/env python3
"""Automated 3D geometry, clash, swept-clearance, and wall audit for Phase 4 (Forearm RS00, inboard cap/cheek, wide-spaced 6808 yaw stack)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "cad" / "scripts"))
sys.path.insert(0, str(REPO / "tools" / "cad"))
from cad_daddy import find_cad_daddy_root  # noqa: E402

CAD_DADDY = find_cad_daddy_root()
sys.path.insert(0, str(CAD_DADDY / "solidworks"))
import sheet  # noqa: E402
import left_arm_audit as A  # noqa: E402

HX, CY, CZ = 170.49, 209.860668, 5.985875


def run_audit(fa_dir: Path, y_ring_top: float = 98.3) -> int:
    rs00_stl = fa_dir.parent / "rs00_official_2026.stl"
    if not rs00_stl.exists():
        rs00_stl = CAD_DADDY / "_wip" / "robstride_info" / "_measured" / "rs00_official_2026.stl"

    inb = sheet.read_stl(fa_dir / "forearm_organic_shell_inboard_left.stl")
    outb = sheet.read_stl(fa_dir / "forearm_organic_shell_outboard_left.stl")
    din = sheet.read_stl(fa_dir / "forearm_organic_cheek_inboard_left.stl")
    dout = sheet.read_stl(fa_dir / "forearm_organic_cheek_outboard_left.stl")
    cin = sheet.read_stl(fa_dir / "forearm_organic_cap_inboard_left.stl")
    cout = sheet.read_stl(fa_dir / "forearm_organic_cap_outboard_left.stl")
    sring = sheet.read_stl(fa_dir / "forearm_organic_stub_ring_left.stl")
    snut = sheet.read_stl(fa_dir / "forearm_organic_stub_nut_left.stl")
    shaft = sheet.read_stl(fa_dir / "forearm_organic_drive_shaft_left.stl")
    hub = sheet.read_stl(fa_dir / "forearm_organic_hub_left.stl")
    dplate = sheet.read_stl(fa_dir / "forearm_organic_drive_plate_left.stl")
    wplate = sheet.read_stl(fa_dir / "forearm_organic_wrist_plate_left.stl")
    sh_f = sheet.read_stl(fa_dir / "forearm_organic_shell_lower_front_left.stl")
    sh_b = sheet.read_stl(fa_dir / "forearm_organic_shell_lower_back_left.stl")

    # Place official 2026 RS00 on stub_ring (stator mount Z=-5.0 -> Y=y_ring_top, +Z -> +Y)
    rs00_raw = sheet.read_stl(rs00_stl)
    if (rs00_raw.max() - rs00_raw.min()) < 1.0:
        rs00_raw = rs00_raw * 1000.0
    # Rx(-90) maps +Z -> +Y, +Y -> -Z; translate so Z=-5.0 maps to Y=y_ring_top
    M_rs00 = np.eye(4)
    M_rs00[:3, :3] = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    M_rs00[:3, 3] = [HX, y_ring_top + 5.0, CZ]
    rs00 = A.transform_tris(rs00_raw, M_rs00)

    print("=== PHASE 4 AUDIT (Forearm + Official 2026 RS00 + Yaw Stack) ===", flush=True)
    print("\n1. Static pairwise solid clashes (0.25 mm inset):", flush=True)
    pairs = [
        ("cap_inboard <-> shell_inboard", cin, inb),
        ("cap_inboard <-> cheek_inboard", cin, din),
        ("shell_inboard <-> cheek_inboard", inb, din),
        ("shell_outboard <-> cheek_outboard", outb, dout),
        ("cap_outboard <-> cheek_outboard", cout, dout),
        ("shell_inboard <-> RS00(2026)", inb, rs00),
        ("shell_outboard <-> RS00(2026)", outb, rs00),
        ("stub_ring <-> RS00(2026)", sring, rs00),
        ("stub_ring <-> stub_nut", sring, snut),
        ("stub_nut <-> drive_shaft", snut, shaft),
        ("stub_nut <-> drive_plate", snut, dplate),
        ("stub_ring <-> drive_shaft", sring, shaft),
        ("stub_ring <-> hub", sring, hub),
        ("drive_shaft <-> hub", shaft, hub),
        ("hub <-> drive_plate", hub, dplate),
        ("drive_shaft <-> drive_plate", shaft, dplate),
        ("shell_lower_f <-> hub", sh_f, hub),
        ("shell_lower_f <-> wrist_plate", sh_f, wplate),
        ("shell_lower_b <-> wrist_plate", sh_b, wplate),
    ]
    for nm, ma, mb in pairs:
        r = A.check_solid_clash(ma, mb, inset=0.25)
        print(f"  {nm:36s}: clash={r['clash']} hits={r['hits']}", flush=True)

    print("\n2. Inboard cap wire-pinch & drop-slot check (>= 4.9 mm pocket x 14.0 mm drop for braided loom):", flush=True)
    # Rev 2: cap lip ends X=126.6, pocket floor X=131.5 -> 4.9 mm clear coil height; drop slot Z=CZ+-7.0 (14.0 mm wide)
    xs = np.linspace(126.9, 131.2, 5)
    ys = np.linspace(162.0, 176.0, 6)
    zs = np.linspace(CZ - 6.3, CZ + 6.3, 6)
    grid = np.array([(x, y, z) for x in xs for y in ys for z in zs])
    h_inb = int(sheet.inside(inb, grid).sum())
    h_din = int(sheet.inside(din, grid).sum())
    h_cin = int(sheet.inside(cin, grid).sum())
    print(f"  Drop slot (4.3x12.6 mm loom core probe): shell={h_inb}, disc={h_din}, cap={h_cin} (all 0 = PASS)", flush=True)

    print("\n3. Thin-wall scans (< 1.2 mm):", flush=True)
    for nm, m_ in (("shell_in", inb), ("cheek_in", din), ("cap_in", cin), ("stub_ring", sring), ("drive_shaft", shaft), ("hub", hub), ("wrist_plate", wplate)):
        tw_r = A.scan_thin_walls(m_, min_wall_mm=1.2, n_samples=3000)
        print(f"  {nm:12s}: min={tw_r['min_wall_mm']} mm, thin_count={tw_r['thin_count']}", flush=True)
    return 0


if __name__ == "__main__":
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "cad" / "exports" / "forearm"
    raise SystemExit(run_audit(d))

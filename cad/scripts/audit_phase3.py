#!/usr/bin/env python3
"""Automated 3D geometry, clash, swept-clearance, and wall audit for Phase 3 (Hub E2, Upper Arm R1g/R1h + Keystone 3568, Elbow RS02 Ring)."""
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

RX, YZ, HUB_DROP = 170.49, 5.99, 3.0


def run_audit(hub_stl: Path, ua_dir: Path) -> int:
    hub = sheet.read_stl(hub_stl)
    ua_f = sheet.read_stl(ua_dir / "upper_arm_organic_front_left.stl")
    ua_b = sheet.read_stl(ua_dir / "upper_arm_organic_back_left.stl")
    ring = sheet.read_stl(ua_dir / "upper_arm_organic_rs02_ring_left.stl")
    ret_path = ua_dir / "upper_arm_elbow_stub_retainer_left.stl"
    ret = sheet.read_stl(ret_path) if ret_path.exists() else None

    # Translate upper arm by -HUB_DROP in Y if exported in arm frame (Y_top ~ 302 -> 299)
    M_drop = np.eye(4)
    if ua_f.reshape(-1, 3)[:, 1].max() > 300.5:
        M_drop[1, 3] = -HUB_DROP
        print(f"Note: translating upper-arm STLs by -{HUB_DROP} mm in Y to match Hub E2 assembly frame", flush=True)
    ua_f_a = A.transform_tris(ua_f, M_drop)
    ua_b_a = A.transform_tris(ua_b, M_drop)
    ring_a = A.transform_tris(ring, M_drop)
    ret_a = A.transform_tris(ret, M_drop) if ret is not None else None

    print("=== PHASE 3 AUDIT (Hub E2 + Upper Arm + Elbow Ring + Stub Retainer) ===", flush=True)
    print("\n1. Static pairwise solid clashes (0.25 mm inset):", flush=True)
    pairs = [
        ("Hub E2 <-> UA front", hub, ua_f_a),
        ("Hub E2 <-> UA back", hub, ua_b_a),
        ("UA front <-> UA back", ua_f_a, ua_b_a),
        ("UA front <-> Elbow RS02 ring", ua_f_a, ring_a),
        ("UA back  <-> Elbow RS02 ring", ua_b_a, ring_a),
    ]
    if ret_a is not None:
        pairs += [
            ("UA front <-> Stub retainer", ua_f_a, ret_a),
            ("UA back  <-> Stub retainer", ua_b_a, ret_a),
        ]
    for nm, ma, mb in pairs:
        r = A.check_solid_clash(ma, mb, inset=0.25)
        print(f"  {nm:30s}: clash={r['clash']} hits={r['hits']}", flush=True)

    print("\n2. Hub E2 P12 loom tunnel throat check (6.2 x 14.5 mm nominal, checking 5.4 x 13.4 mm clear):", flush=True)
    tw = math.radians(68.0)
    u = np.array([math.cos(tw), 0.0, math.sin(tw)])
    v = np.array([-math.sin(tw), 0.0, math.cos(tw)])
    mouth_pts = []
    for al in np.linspace(26.8, 32.0, 6):
        for ac in np.linspace(-6.6, 6.6, 11):
            for y_ in np.linspace(309.0, 315.0, 5):
                p = np.array([RX, y_, YZ]) + al * u + ac * v
                mouth_pts.append(p)
    mouth_pts = np.array(mouth_pts)
    hits = int(sheet.inside(hub, mouth_pts).sum())
    print(f"  P12 vertical mouth clear (5.2 x 13.2 mm probe): {hits}/{len(mouth_pts)} hits (0 = PASS)", flush=True)

    # Diagonal dog-leg check from bore wall r=23..28 at 50 deg slope (in assembly frame Y = Y_arm - 3.0)
    c50, s50 = math.cos(math.radians(50.0)), math.sin(math.radians(50.0))
    diag_pts = []
    for s_along in np.linspace(0.0, 9.0, 10):
        al0 = 22.5 + s_along * c50
        y0 = 302.5 + s_along * s50
        for dn in np.linspace(-2.4, 2.4, 5):
            al = al0 - dn * s50
            y_ = y0 + dn * c50
            for ac in np.linspace(-6.4, 6.4, 9):
                diag_pts.append(np.array([RX, y_, YZ]) + al * u + ac * v)
    diag_pts = np.array(diag_pts)
    dhits = int(sheet.inside(hub, diag_pts).sum())
    print(f"  P12 dog-leg bore clear (4.8 x 12.8 mm probe):   {dhits}/{len(diag_pts)} hits (0 = PASS)", flush=True)

    if ret is not None:
        print("\n2b. Elbow stub_retainer OTS 25 mm Amazon silicone grommet seat check (Ø25.0 hole + Ø31.2x2.5 mm relief):", flush=True)
        cy_e = 209.860668
        g_open = np.array([
            [x, cy_e + r * math.cos(t), YZ + r * math.sin(t)]
            for x in (131.8, 132.75, 133.7)
            for r in (0.0, 6.0, 11.8)
            for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)
        ])
        g_wall = np.array([
            [132.75, cy_e + 13.5 * math.cos(t), YZ + 13.5 * math.sin(t)]
            for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)
        ])
        r_rel = np.array([
            [135.2, cy_e + 15.1 * math.cos(t), YZ + 15.1 * math.sin(t)]
            for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)
        ])
        print(f"  Grommet bore open (Ø23.6 probe in retainer): {int(sheet.inside(ret, g_open).sum())}/{len(g_open)} hits (0 = PASS)", flush=True)
        print(f"  Grommet collar solid (r=13.5 in retainer):   {int(sheet.inside(ret, g_wall).sum())}/{len(g_wall)} solid ({len(g_wall)} = PASS)", flush=True)
        print(f"  Stub inner relief open (Ø30.2 at X=135.2):   front={int(sheet.inside(ua_f, r_rel).sum())} back={int(sheet.inside(ua_b, r_rel).sum())} (0 = PASS)", flush=True)

    print("\n3. Thin-wall scans (< 1.2 mm):", flush=True)
    for nm, m_ in (("hub_E2", hub), ("ua_front", ua_f), ("ua_back", ua_b), ("rs02_ring", ring)):
        tw_r = A.scan_thin_walls(m_, min_wall_mm=1.2, n_samples=3500)
        print(f"  {nm:10s}: min={tw_r['min_wall_mm']} mm, thin_count={tw_r['thin_count']}, top3={tw_r['worst'][:3]}", flush=True)
    return 0


if __name__ == "__main__":
    W = REPO / "cad" / "_wip"
    h = Path(sys.argv[1]) if len(sys.argv) > 1 else W / "shoulder-pass1" / "stl_look_hub_E2" / "hub.stl"
    u = Path(sys.argv[2]) if len(sys.argv) > 2 else W / "phase3_arm" / "exports"
    raise SystemExit(run_audit(h, u))

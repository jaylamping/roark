#!/usr/bin/env python3
"""Render pure-numpy color-coded cross-section Before vs Rev 2 comparison diagrams for Phase 3 (Hub E2, Upper Arm R1g/R1h + Keystone 3568, Elbow RS02 Ring Rev 2)."""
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
from render_section_compare import write_png_rgb, _inside_slice  # noqa: E402
from render_phase2_compare import panel_rgb  # noqa: E402

RX, YZ, CY = 170.49, 5.99, 209.860668


def slice_xy(tris: np.ndarray, z_val: float, x0: float, x1: float, y0: float, y1: float, nx: int, ny: int) -> np.ndarray:
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel(), np.full(XX.size, z_val)])
    return _inside_slice(tris, pts).reshape(ny, nx)


def slice_xr(tris: np.ndarray, ang_deg: float, x0: float, x1: float, r0: float, r1: float, nx: int, nr: int) -> np.ndarray:
    f = math.radians(ang_deg)
    xs = np.linspace(x0, x1, nx)
    rs = np.linspace(r0, r1, nr)
    XX, RR = np.meshgrid(xs, rs)
    pts = np.column_stack([XX.ravel(), CY + RR.ravel() * math.cos(f), YZ - RR.ravel() * math.sin(f)])
    return _inside_slice(tris, pts).reshape(nr, nx)


def slice_p12(tris: np.ndarray, al0: float, al1: float, y0: float, y1: float, na: int, ny: int) -> np.ndarray:
    tw = math.radians(68.0)
    u = np.array([math.cos(tw), 0.0, math.sin(tw)])
    als = np.linspace(al0, al1, na)
    ys = np.linspace(y0, y1, ny)
    AA, YY = np.meshgrid(als, ys)
    pts = np.column_stack([RX + AA.ravel() * u[0], YY.ravel(), YZ + AA.ravel() * u[2]])
    return _inside_slice(tris, pts).reshape(ny, na)


def main() -> int:
    out_path = Path(sys.argv[1])
    W = REPO / "cad" / "_wip"
    hub_old = sheet.read_stl(REPO / "cad" / "exports" / "shoulder" / "shoulder_hub_left.STL")
    hub_new = sheet.read_stl(W / "shoulder-pass1" / "stl_look_hub_E2" / "hub.stl")
    ring_old = sheet.read_stl(REPO / "cad" / "exports" / "upper-arm" / "upper_arm_organic_rs02_ring_left.STL")
    ring_new = sheet.read_stl(W / "phase3_arm" / "exports" / "upper_arm_organic_rs02_ring_left.stl")
    ua_b_new = sheet.read_stl(W / "phase3_arm" / "exports" / "upper_arm_organic_back_left.stl")
    ua_f_new = sheet.read_stl(W / "phase3_arm" / "exports" / "upper_arm_organic_front_left.stl")

    # 1. Hub P12 cable tunnel (68 deg vertical plane): along [14..38], Y [294..320]
    m_p12_old = slice_p12(hub_old, 14.0, 38.0, 294.0, 320.0, 280, 220)
    m_p12_new = slice_p12(hub_new, 14.0, 38.0, 294.0, 320.0, 280, 220)

    # 2. Elbow RS02 Ring CB section (phi = 60 deg screw): X [145..168], r [27..43]
    m_rng_old = slice_xr(ring_old, 60.0, 145.0, 168.0, 27.0, 43.0, 280, 220)
    m_rng_new = slice_xr(ring_new, 60.0, 145.0, 168.0, 27.0, 43.0, 280, 220)

    # 3. Hub E2 <-> Upper Arm R1g/R1h lug pocket (Z = 6.0 plane, translated -3 mm for UA) + Keystone 3568 fuse cradle (Z = -4.0 plane)
    ua_f_drop = ua_f_new.copy(); ua_f_drop[:, :, 1] -= 3.0
    ua_b_drop = ua_b_new.copy(); ua_b_drop[:, :, 1] -= 3.0
    m_hub_lug = slice_xy(hub_new, 8.5, 130.0, 211.0, 280.0, 304.0, 280, 220)
    m_ua_lug = slice_xy(ua_f_drop, 8.5, 130.0, 211.0, 280.0, 304.0, 280, 220)
    m_fuse = slice_xy(ua_b_new, -2.0, 140.0, 200.0, 250.0, 292.0, 280, 220)

    panels = [
        panel_rgb(m_p12_old, None, "BEFORE HUB E1 P12", "4.5X10.8MM + 0.8MM BULGE"),
        panel_rgb(m_p12_new, None, "HUB E2 P12 TUNNEL", "6.2X14.5MM LOOM DOG-LEG"),
        panel_rgb(m_rng_old, None, "BEFORE ELBOW RING", "0.65MM BORE WALL + CB CUT"),
        panel_rgb(m_rng_new, None, "REV 2 ELBOW RING", "3.70MM WALL + M3X20 + WSHR"),
        panel_rgb(m_hub_lug, m_ua_lug, "HUB E2 + UA R1G/R1H", "ZERO LUG CLASH (0.6MM SHIM)"),
        panel_rgb(m_fuse, None, "KEYSTONE 3568 CRADLE", "10A ATO FUSE IN BACK NECK"),
    ]

    ph, pw, _ = panels[0].shape
    gap = 10
    grid = np.full((ph * 3 + gap * 4, pw * 2 + gap * 3, 3), 215, dtype=np.uint8)
    for idx, im in enumerate(panels):
        r_i, c_i = divmod(idx, 2)
        y0 = gap + r_i * (ph + gap)
        x0 = gap + c_i * (pw + gap)
        grid[y0 : y0 + ph, x0 : x0 + pw] = im
    write_png_rgb(out_path, grid)
    print(f"WROTE {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

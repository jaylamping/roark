#!/usr/bin/env python3
"""Render pure-numpy color-coded cross-section Before vs Rev 2 comparison diagrams for Phase 4 (Forearm inboard cap/pocket, RS00 belly, wide-spaced 6808 yaw stack)."""
from __future__ import annotations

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
from render_section_compare import write_png_rgb, _inside_slice  # noqa: E402
from render_phase2_compare import panel_rgb  # noqa: E402

HX, CY, CZ = 170.49, 209.860668, 5.985875


def slice_xy(tris: np.ndarray, z_val: float, x0: float, x1: float, y0: float, y1: float, nx: int, ny: int) -> np.ndarray:
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel(), np.full(XX.size, z_val)])
    return _inside_slice(tris, pts).reshape(ny, nx)


def slice_yz(tris: np.ndarray, x_val: float, z0: float, z1: float, y0: float, y1: float, nz: int, ny: int) -> np.ndarray:
    zs = np.linspace(z0, z1, nz)
    ys = np.linspace(y0, y1, ny)
    ZZ, YY = np.meshgrid(zs, ys)
    pts = np.column_stack([np.full(ZZ.size, x_val), YY.ravel(), ZZ.ravel()])
    return _inside_slice(tris, pts).reshape(ny, nz)


def main() -> int:
    out_path = Path(sys.argv[1])
    OLD = REPO / "cad" / "exports" / "forearm"
    NEW = REPO / "cad" / "_wip" / "phase4_arm" / "exports"

    inb_o = sheet.read_stl(OLD / "forearm_organic_shell_inboard_left.STL")
    cin_o = sheet.read_stl(OLD / "forearm_organic_cap_inboard_left.STL")
    din_o = sheet.read_stl(OLD / "forearm_organic_cheek_inboard_left.STL")
    sring_o = sheet.read_stl(OLD / "forearm_organic_stub_ring_left.STL")
    shaft_o = sheet.read_stl(OLD / "forearm_organic_drive_shaft_left.STL")
    hub_o = sheet.read_stl(OLD / "forearm_organic_hub_left.STL")
    dplate_o = sheet.read_stl(OLD / "forearm_organic_drive_plate_left.STL")

    inb_n = sheet.read_stl(NEW / "forearm_organic_shell_inboard_left.stl")
    cin_n = sheet.read_stl(NEW / "forearm_organic_cap_inboard_left.stl")
    din_n = sheet.read_stl(NEW / "forearm_organic_cheek_inboard_left.stl")
    sring_n = sheet.read_stl(NEW / "forearm_organic_stub_ring_left.stl")
    snut_n = sheet.read_stl(NEW / "forearm_organic_stub_nut_left.stl")
    shaft_n = sheet.read_stl(NEW / "forearm_organic_drive_shaft_left.stl")
    hub_n = sheet.read_stl(NEW / "forearm_organic_hub_left.stl")
    dplate_n = sheet.read_stl(NEW / "forearm_organic_drive_plate_left.stl")

    rs00_raw = sheet.read_stl(CAD_DADDY / "_wip" / "robstride_info" / "_measured" / "rs00_official_2026.stl")
    if (rs00_raw.max() - rs00_raw.min()) < 1.0:
        rs00_raw = rs00_raw * 1000.0
    M_rs00 = np.eye(4)
    M_rs00[:3, :3] = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    M_rs00[:3, 3] = [HX, 98.3 + 5.0, CZ]
    rs00 = A.transform_tris(rs00_raw, M_rs00)

    # 1. Inboard cap + cheek + shell coil pocket (Z = CZ, X [122..142], Y [165..220])
    m_in_o = slice_xy(inb_o, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220) | slice_xy(din_o, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220)
    m_cap_o = slice_xy(cin_o, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220)
    m_in_n = slice_xy(inb_n, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220) | slice_xy(din_n, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220)
    m_cap_n = slice_xy(cin_n, CZ, 122.0, 142.0, 165.0, 220.0, 280, 220)

    # 2. Official 2026 RS00 inside forearm belly (X = HX - 2, Z [-42..+42], Y [95..165])
    m_fa_o = slice_yz(inb_o, HX - 2.0, CZ - 46.0, CZ + 40.0, 95.0, 166.0, 280, 220)
    m_rs_o = slice_yz(rs00, HX - 2.0, CZ - 46.0, CZ + 40.0, 95.0, 166.0, 280, 220)
    m_fa_n = slice_yz(inb_n, HX - 2.0, CZ - 46.0, CZ + 40.0, 95.0, 166.0, 280, 220)

    # 3. Forearm Yaw Stack cross-section (Z = CZ, X [HX-36..HX+36], Y [45..100])
    m_st_o = slice_xy(sring_o, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220) | slice_xy(shaft_o, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220)
    m_rt_o = slice_xy(hub_o, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220) | slice_xy(dplate_o, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220)
    m_st_n = slice_xy(sring_n, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220) | slice_xy(snut_n, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220) | slice_xy(shaft_n, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220)
    m_rt_n = slice_xy(hub_n, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220) | slice_xy(dplate_n, CZ, HX - 36.0, HX + 36.0, 45.0, 100.0, 280, 220)

    panels = [
        panel_rgb(m_in_o, m_cap_o, "BEFORE INBOARD CAP", "RED CLASH + 1.2MM PINCH"),
        panel_rgb(m_in_n, m_cap_n, "REV 2 INBOARD CAP", "0 CLASH + 4.9MM LOOM ROOM"),
        panel_rgb(m_fa_o, m_rs_o, "BEFORE BELLY + RS00", "POST CLASH + TIGHT SOCKET"),
        panel_rgb(m_fa_n, m_rs_o, "REV 2 BELLY + RS00", "POST Y156.5 + 5MM RELIEF"),
        panel_rgb(m_st_o, m_rt_o, "BEFORE YAW STACK", "7MM SPAN + 3X2.4MM DOGS"),
        panel_rgb(m_st_n, m_rt_n, "REV 2 YAW STACK", "18MM SPAN + 6-TOOTH SPLINE"),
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

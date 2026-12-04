#!/usr/bin/env python3
"""Render pure-numpy color-coded cross-section Before vs Rev C comparison diagrams for Phase 2 (Drum, Rear Cap, Flange Ring)."""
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

RX, RY, PZ = 170.49, 424.86, -0.014

# Compact 5x7 uppercase + digit + symbol pixel font (avoids missing glyphs in sheet._label)
_FONT5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "/": ["00001", "00010", "00100", "00100", "01000", "10000", "00000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text_rgb(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 1, color=(28, 34, 42)) -> None:
    h, w, _ = img.shape
    cx = x0
    for ch in text.upper():
        g = _FONT5X7.get(ch, _FONT5X7[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    yy0, yy1 = y0 + r * scale, y0 + (r + 1) * scale
                    xx0, xx1 = cx + c * scale, cx + (c + 1) * scale
                    if 0 <= yy0 and yy1 <= h and 0 <= xx0 and xx1 <= w:
                        img[yy0:yy1, xx0:xx1] = color
        cx += 6 * scale


def slice_rad_z(tris: np.ndarray, ang_deg: float, r0: float, r1: float, z0: float, z1: float, nr: int, nz: int) -> np.ndarray:
    t = math.radians(ang_deg)
    c, s = math.cos(t), math.sin(t)
    rs = np.linspace(r0, r1, nr)
    zs = np.linspace(z0, z1, nz)
    RR, ZZ = np.meshgrid(rs, zs)
    pts = np.column_stack([RX + RR.ravel() * c, RY + RR.ravel() * s, ZZ.ravel()])
    return _inside_slice(tris, pts).reshape(nz, nr)


def panel_rgb(mask_a: np.ndarray, mask_b: np.ndarray | None, title: str, subtitle: str,
              col_a=(118, 152, 186), col_b=(104, 174, 134), col_ov=(220, 65, 55)) -> np.ndarray:
    h, w = mask_a.shape
    bg = np.full((h, w, 3), 246, dtype=np.uint8)
    bg[::20, :, :] = 232
    bg[:, ::20, :] = 232
    bg[mask_a] = col_a
    if mask_b is not None:
        bg[mask_b] = col_b
        bg[mask_a & mask_b] = col_ov
    bg = np.flipud(bg)
    hdr = 42
    out = np.full((h + hdr, w, 3), 240, dtype=np.uint8)
    out[hdr:, :, :] = bg
    out[hdr - 1, :, :] = 195
    # Render crisp pixel text into header
    draw_text_rgb(out, title, 8, 6, scale=2, color=(22, 28, 36))
    draw_text_rgb(out, subtitle, 8, 26, scale=1, color=(60, 70, 84))
    return out


def main() -> int:
    out_path = Path(sys.argv[1])
    tag = sys.argv[2] if len(sys.argv) > 2 else "phase2_revC"
    W = REPO / "cad" / "_wip" / "shoulder-pass1" / f"stl_look_{tag}"
    EXP = REPO / "cad" / "exports" / "shoulder"

    drum_old = sheet.read_stl(EXP / "shoulder_roll_drum_left.STL")
    cap_old = sheet.read_stl(EXP / "shoulder_roll_cap_left.STL")
    ring_old = sheet.read_stl(EXP / "shoulder_pitch_flange_ring_left.STL")

    drum_new = sheet.read_stl(W / "drum.stl")
    cap_new = sheet.read_stl(W / "cap.stl")
    ring_new = sheet.read_stl(W / "ring.stl")

    # 1. Meridional slice through front lip bolt (22.5 deg): r [40, 60], Z [22, 39]
    m_lip_old = slice_rad_z(drum_old, 22.5, 40.0, 60.0, 22.0, 39.0, 280, 220)
    m_lip_new = slice_rad_z(drum_new, 22.5, 40.0, 60.0, 22.0, 39.0, 280, 220)

    # 2. Meridional slice through rear cap screw/collar (0 deg): r [44, 60], Z [-41, -18]
    m_cap_d_old = slice_rad_z(drum_old, 0.0, 44.0, 60.0, -41.0, -18.0, 280, 220)
    m_cap_c_old = slice_rad_z(cap_old, 0.0, 44.0, 60.0, -41.0, -18.0, 280, 220)
    m_cap_d_new = slice_rad_z(drum_new, 0.0, 44.0, 60.0, -41.0, -18.0, 280, 220)
    m_cap_c_new = slice_rad_z(cap_new, 0.0, 44.0, 60.0, -41.0, -18.0, 280, 220)

    # 3. Spoke + Flange Ring CSK screw section at spoke angle 108 deg (pitch axis)
    a_sp = math.radians(108.0)
    xs = np.linspace(95.0, 110.0, 280)
    rs = np.linspace(38.0, 54.0, 220)
    XX, RR = np.meshgrid(xs, rs)
    pts_sp = np.column_stack([XX.ravel(), RY + RR.ravel() * math.cos(a_sp), PZ + RR.ravel() * math.sin(a_sp)])
    m_sp_d_old = _inside_slice(drum_old, pts_sp).reshape(220, 280)
    m_sp_r_old = _inside_slice(ring_old, pts_sp).reshape(220, 280)
    m_sp_d_new = _inside_slice(drum_new, pts_sp).reshape(220, 280)
    m_sp_r_new = _inside_slice(ring_new, pts_sp).reshape(220, 280)

    panels = [
        panel_rgb(m_lip_old, None, "BEFORE DRUM LIP", "0.2MM RIM + 3.5MM BRIDGE"),
        panel_rgb(m_lip_new, None, "REV C DRUM LIP", "2.25MM RIM + 4.2MM BRIDGE"),
        panel_rgb(m_cap_d_old, m_cap_c_old, "BEFORE REAR CAP", "0.8MM COLLAR WALL + BOSS BUMP"),
        panel_rgb(m_cap_d_new, m_cap_c_new, "REV 2 REAR CAP", "2.40MM RIM WALL + FLUSH BOSS"),
        panel_rgb(m_sp_d_old, m_sp_r_old, "BEFORE SPOKE RING", "0.2MM FLOOR + PROUD M3 HEAD"),
        panel_rgb(m_sp_d_new, m_sp_r_new, "REV 2 CSK RING", "2.0MM FLOOR + FLUSH M3X6 CSK"),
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

#!/usr/bin/env python3
"""Render crisp color-coded 2D engineering cross-section PNGs (pure numpy + zlib) from watertight STLs.

Produces side-by-side before/after comparison slices showing PETG solid, real actuator geometry,
fasteners/inserts, plug envelopes, and wire channels at exact mm scale.
"""
from __future__ import annotations

import math
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "cad"))
from cad_daddy import find_cad_daddy_root  # noqa: E402

sys.path.insert(0, str(find_cad_daddy_root() / "solidworks"))
import sheet  # noqa: E402


def write_png_rgb(path: Path, rgb: np.ndarray) -> None:
    """Write an (H, W, 3) uint8 array to PNG using stdlib zlib."""
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _inside_slice(tris: np.ndarray, pts_3d: np.ndarray) -> np.ndarray:
    """Fast sheet.inside() pre-filtered to slice XY bounds."""
    lo, hi = pts_3d.min(axis=0) - 0.5, pts_3d.max(axis=0) + 0.5
    tlo, thi = tris.min(axis=1), tris.max(axis=1)
    keep = (
        (thi[:, 0] >= lo[0]) & (tlo[:, 0] <= hi[0])
        & (thi[:, 1] >= lo[1]) & (tlo[:, 1] <= hi[1])
        & (thi[:, 2] >= lo[2])
    )
    sub = tris[keep]
    if len(sub) == 0:
        return np.zeros(len(pts_3d), dtype=bool)
    return sheet.inside(sub, pts_3d, chunk=400)


# Tiny 5x7 bitmap font for crisp panel titles (uppercase + digits + punctuation)
_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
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
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
}


def draw_text(img: np.ndarray, x: int, y: int, text: str, color=(25, 25, 30), scale: int = 2) -> None:
    cx = x
    for ch in text.upper():
        bm = _FONT.get(ch, _FONT[" "])
        for ry, row in enumerate(bm):
            for rx, bit in enumerate(row):
                if bit == "1":
                    y0, y1 = y + ry * scale, y + (ry + 1) * scale
                    x0, x1 = cx + rx * scale, cx + (rx + 1) * scale
                    if 0 <= y0 and y1 <= img.shape[0] and 0 <= x0 and x1 <= img.shape[1]:
                        img[y0:y1, x0:x1] = color
        cx += 6 * scale


def render_fork_y_slice(
    ff_path: Path,
    fr_path: Path,
    rs02_path: Path,
    clk_deg: float,
    title: str,
    subtitle: str,
    y_slice: float = 357.5,
    plug_angle_deg: float = 268.0,
    joint_pts: list[tuple[float, float]] | None = None,
    w: int = 440,
    h: int = 480,
) -> np.ndarray:
    """Render a horizontal X-Z cross-section at Y = y_slice showing Fork Front, Fork Rear, RS02, plug & screws."""
    RX, YZ, RS02_UNDER = 170.49, 5.99, 323.86
    x0, x1 = RX - 56.0, RX + 56.0
    z0, z1 = -66.0, 56.0  # world Z: rear at bottom/top

    img = np.full((h, w, 3), 248, dtype=np.uint8)
    # Draw 10 mm faint grid
    margin_top = 48
    plot_h = h - margin_top
    xs = np.linspace(x0, x1, w)
    zs = np.linspace(z1, z0, plot_h)  # +Z (front) at top, -Z (rear) at bottom
    gx, gz = np.meshgrid(xs, zs)
    pts = np.column_stack([gx.ravel(), np.full(gx.size, y_slice), gz.ravel()])

    # Faint 10 mm gridlines
    for x_g in range(int(math.ceil((x0 - RX) / 10)) * 10, int(x1 - RX), 10):
        px = int((RX + x_g - x0) / (x1 - x0) * (w - 1))
        img[margin_top:, px] = (232, 234, 238)
    for z_g in range(int(math.ceil(z0 / 10)) * 10, int(z1), 10):
        py = margin_top + int((z1 - z_g) / (z1 - z0) * (plot_h - 1))
        img[py, :] = (232, 234, 238)

    ff = sheet.read_stl(ff_path)
    fr = sheet.read_stl(fr_path)
    rs02 = sheet.read_stl(rs02_path) * 1000.0
    c, s = math.cos(math.radians(clk_deg)), math.sin(math.radians(clk_deg))
    R = np.array([[c, -s, 0], [0, 0, -1], [s, c, 0]])
    rs02_w = (rs02.reshape(-1, 3) @ R.T + np.array([RX, RS02_UNDER, YZ])).reshape(-1, 3, 3)

    in_ff = _inside_slice(ff, pts).reshape(plot_h, w)
    in_fr = _inside_slice(fr, pts).reshape(plot_h, w)
    in_m = _inside_slice(rs02_w, pts).reshape(plot_h, w)

    canvas = img[margin_top:]
    # Fork front = steel blue-gray, Fork rear = slate teal, RS02 = dark charcoal
    canvas[in_ff] = (140, 170, 205)
    canvas[in_fr] = (130, 185, 165)
    # Overlap warning in bright magenta!
    canvas[in_ff & in_fr] = (235, 30, 180)
    canvas[in_m] = (55, 60, 70)
    canvas[in_m & (in_ff | in_fr)] = (240, 30, 30)

    # Overlay nominal XT30(2+2)-F plug body (12.3 mm long x 11.8 mm wide) protruding radially from r=36.0 to r=48.3
    tr = math.radians(plug_angle_deg)
    u = np.array([math.cos(tr), math.sin(tr)])
    v = np.array([-math.sin(tr), math.cos(tr)])
    dx = gx - RX
    dz = gz - YZ
    pu = dx * u[0] + dz * u[1]
    pv = dx * v[0] + dz * v[1]
    in_plug = (pu >= 36.0) & (pu <= 48.3) & (np.abs(pv) <= 5.9)
    # Orange translucent overlay; red if colliding with plastic!
    canvas[in_plug] = (canvas[in_plug] * 0.35 + np.array([255, 145, 25]) * 0.65).astype(np.uint8)
    canvas[in_plug & (in_ff | in_fr)] = (225, 25, 25)

    # Overlay M4 button-head screws / inserts (r=2.25 shank, r=3.8 head) in bright green / red on channel breach
    if joint_pts:
        for jx, jy in joint_pts:
            if abs(jy - y_slice) > 3.5:
                continue
            # Shank across JZ0 (-51.4 to -36.7)
            in_shank = (np.abs(gx - (RX + jx)) <= 2.0) & (gz >= -51.4) & (gz <= -36.7)
            # Button head behind zf_ (-53.6 to -51.4 for inner, -51.6 to -49.4 for outer)
            zf = -51.4 if abs(jx) < 25 else -49.4
            in_head = (np.abs(gx - (RX + jx)) <= 3.8) & (gz >= zf - 2.2) & (gz <= zf)
            canvas[in_shank] = (45, 175, 75)
            canvas[in_head] = (30, 140, 55)

    # Crisp joint plane dashed line at Z = -45.9
    py_j = int((z1 - (-45.9)) / (z1 - z0) * (plot_h - 1))
    if 0 <= py_j < plot_h:
        for px in range(0, w, 6):
            canvas[py_j, px : px + 3] = (40, 40, 40)

    # Header bar
    img[:margin_top] = (238, 240, 245)
    img[margin_top - 1, :] = (180, 185, 195)
    draw_text(img, 10, 8, title, color=(20, 25, 35), scale=2)
    draw_text(img, 10, 28, subtitle, color=(70, 75, 90), scale=1)
    return img


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (REPO / "cad" / "_wip" / "renders")
    out_dir.mkdir(parents=True, exist_ok=True)
    rs02 = CAD_DADDY / "_wip" / "robstride_info" / "_measured" / "rs02_roark_vendor.stl"
    exp_s = REPO / "cad" / "exports" / "shoulder"
    wip = REPO / "cad" / "_wip" / "shoulder-pass1"

    old_pts = [(-17.0, 356.9), (17.0, 356.9), (-27.0, 356.9), (26.0, 356.9)]
    new_pts = [(-21.2, 357.5), (19.6, 357.5), (-30.8, 357.5), (29.2, 357.5)]

    p_old = render_fork_y_slice(
        exp_s / "shoulder_fork_front_left.STL",
        exp_s / "shoulder_fork_rear_left.STL",
        rs02,
        138.0,
        "BEFORE (CURRENT)",
        "PLUG TRAPPED + INNER M4 IN CHANNELS",
        y_slice=356.9,
        plug_angle_deg=228.0,
        joint_pts=old_pts,
    )
    p_a = render_fork_y_slice(
        wip / "stl_look_fork_optA" / "fork_front.STL",
        wip / "stl_look_fork_optA" / "fork_rear.STL",
        rs02,
        138.0,
        "OPTION A (228 DEG)",
        "OPEN TOP BUT PLUG HITS OUTER INSERT",
        y_slice=357.5,
        plug_angle_deg=228.0,
        joint_pts=new_pts,
    )
    p_c = render_fork_y_slice(
        wip / "stl_look_fork_optC" / "fork_front.STL",
        wip / "stl_look_fork_optC" / "fork_rear.STL",
        rs02,
        178.0,
        "OPTION C (268 DEG)",
        "STRAIGHT REAR BAY + 2.4MM CH WALLS",
        y_slice=357.5,
        plug_angle_deg=264.2,
        joint_pts=new_pts,
    )
    sep = np.full((p_old.shape[0], 6, 3), 210, dtype=np.uint8)
    strip = np.hstack([p_old, sep, p_a, sep, p_c])
    dst = out_dir / "fork_section_y357_compare.png"
    write_png_rgb(dst, strip)
    print("WROTE", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

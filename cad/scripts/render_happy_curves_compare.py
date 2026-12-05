#!/usr/bin/env python3
"""Render Before vs Happy Curves internal cable-highway cross-sections (Drum 3D Bezier trunks, arc branches, Cap OTS 25mm grommet seat + Fork Rear R24 exit)."""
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
from render_section_compare import write_png_rgb, _inside_slice  # noqa: E402
from render_phase2_compare import panel_rgb  # noqa: E402

RX, RY, PZ = 170.49, 424.86, -0.014


def slice_xz(tris: np.ndarray, y: float, x0: float, x1: float, z0: float, z1: float, nx: int, nz: int) -> np.ndarray:
    xs = np.linspace(x0, x1, nx)
    zs = np.linspace(z0, z1, nz)
    XX, ZZ = np.meshgrid(xs, zs)
    pts = np.column_stack([XX.ravel(), np.full(XX.size, y), ZZ.ravel()])
    return _inside_slice(tris, pts).reshape(nz, nx)


def slice_xy(tris: np.ndarray, z: float, x0: float, x1: float, y0: float, y1: float, nx: int, ny: int) -> np.ndarray:
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel(), np.full(XX.size, z)])
    return _inside_slice(tris, pts).reshape(ny, nx)


def slice_yz(tris: np.ndarray, x: float, z0: float, z1: float, y0: float, y1: float, nz: int, ny: int) -> np.ndarray:
    zs = np.linspace(z0, z1, nz)
    ys = np.linspace(y0, y1, ny)
    ZZ, YY = np.meshgrid(zs, ys)
    pts = np.column_stack([np.full(ZZ.size, x), YY.ravel(), ZZ.ravel()])
    return _inside_slice(tris, pts).reshape(ny, nz)


def main() -> int:
    out_path = Path(sys.argv[1])
    tag = sys.argv[2] if len(sys.argv) > 2 else "phase2_revC"
    W = REPO / "cad" / "_wip" / "shoulder-pass1" / f"stl_look_{tag}"
    EXP = REPO / "cad" / "exports" / "shoulder"

    drum_old = sheet.read_stl(EXP / "shoulder_roll_drum_left.STL")
    cap_old = sheet.read_stl(EXP / "shoulder_roll_cap_left.STL")
    fr_old = sheet.read_stl(EXP / "shoulder_fork_rear_left.STL")
    ff_old = sheet.read_stl(EXP / "shoulder_fork_front_left.STL")

    drum_new = sheet.read_stl(W / "drum.stl")
    cap_new = sheet.read_stl(W / "cap.stl")
    fr_new = sheet.read_stl(W / "fork_rear.stl")
    ff_new = sheet.read_stl(W / "fork_front.stl")

    # 1. Drum trunk XZ slice at Y=466.5 (cuts right through BOTH Power & Signal 90-deg turns!)
    p1_old = slice_xz(drum_old, 466.5, 98.0, 152.0, -32.0, 26.0, 300, 240)
    p1_new = slice_xz(drum_new, 466.5, 98.0, 152.0, -32.0, 26.0, 300, 240)

    # 2. Drum branch XY slice at Z=-21.0 (cuts through Power branch + trunk entry around roll bore!)
    p2_old = slice_xy(drum_old, -21.0, 114.0, 186.0, 444.0, 492.0, 300, 240)
    p2_new = slice_xy(drum_new, -21.0, 114.0, 186.0, 444.0, 492.0, 300, 240)

    # 3. Rear Cap + Fork Rear + Fork Front YZ slice at X = RX - 6.8 (Power channel center, roll bore -> R24 yaw exit!)
    xc_p = RX - 6.8
    c3_old = slice_yz(cap_old, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240)
    f3_old = slice_yz(fr_old, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240) | slice_yz(ff_old, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240)

    c3_new = slice_yz(cap_new, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240)
    f3_new = slice_yz(fr_new, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240) | slice_yz(ff_new, xc_p, -62.0, -24.0, 312.0, 446.0, 300, 240)

    panels = [
        panel_rgb(p1_old, None, "BEFORE TRUNK XZ Y=466.5", "90 DEG WALL + 0.04MM RAZOR FIN"),
        panel_rgb(p1_new, None, "HAPPY CURVES XZ Y=466.5", "3D BEZIER SWEPT + 2.0MM WALL"),
        panel_rgb(p2_old, None, "BEFORE BRANCH XY Z=-21", "CHORD BOX + SHARP V SPIKES"),
        panel_rgb(p2_new, None, "HAPPY CURVES XY Z=-21", "CIRCULAR ARC R52.7 + 2MM WALL"),
        panel_rgb(c3_old, f3_old, "BEFORE BORE+EXIT YZ", "SHARP 90 EDGE + 6MM CHANNEL"),
        panel_rgb(c3_new, f3_new, "HAPPY CURVES + 25MM SEAT", "OTS 25MM GROMMET + 8MM + R24"),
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

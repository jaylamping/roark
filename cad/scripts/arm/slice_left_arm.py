"""Slice complete Left Arm Rev C + Pitch-Rotor Spacer into ready-to-print Bambu Studio .3mf plates
for the Bambu Lab P2S using Polymaker Fiberon PET-GF15 (Black + Dark Grey 1 kg spools).

Print recipe (Polymaker Fiberon PET-GF15, hardened 0.4 mm steel nozzle, Textured PEI Plate):
  - Nozzle:  295 C (290-300 C Polymaker spec; hardened steel nozzle required for 15% glass fiber)
  - Bed:     Textured PEI Plate @ 75 C (DO NOT use Cool Plate SuperTack with PET-GF15)
  - Cooling: Fan OFF / minimal (0% min, 20% max, 30% overhang, 0% aux) for max Z-layer weld
  - Flow:    10 mm^3/s max volumetric speed, density 1.43 g/cm^3
  - Walls:   6 walls on ALL structural parts (F-23)
  - Infill:  100% zig-zag on shoulder/ring/retainer/spacer/yaw-stack; 50% zig-zag on upper-arm/forearm shells
  - Support: Tree Slim (1-wall trunks, 0.45 mm width, 80 mm/s support, 60 mm/s interface,
             35 deg max lean, 5 mm trunk, 0.26 mm top/bottom Z gap, 0.65 mm XY release, 0.50 mm interface spacing)

Outputs (cad/_wip/prints/left-arm/):
  - 00_fit_coupons_black.3mf              (6808 fit rings 52.0/52.1/52.2 + 40.0 stub + 2.50 mm rotor spacer)
  - 01_shoulder_drum_black.3mf            (drum Rev C closed dome)
  - 02a_shoulder_cap_hub_spacer_black.3mf (rear cap + Hub E2 + 2.50 mm rotor spacer)
  - 02b_shoulder_ring_caps_black.3mf      (flange ring + cover ring + port_cap + top_port_cap; flat, 0 support)
  - 03_shoulder_fork_darkgrey.3mf         (fixed optC fork_front + fork_rear)
  - 04_upper_arm_shells_darkgrey.3mf      (R1e/R1g upper_arm front + back)
  - 05a_arm_internals_caps_black.3mf      (elbow RS02 ring + stub_retainer + forearm inboard/outboard caps)
  - 05b_r1e_shim_rings_A_black.3mf        (0.10 mm layers, 0.20 first: 0.30..1.10 mm hub shim rings)
  - 05c_r1e_shim_rings_B_black.3mf        (0.10 mm layers, 0.15 first: 0.35..1.05 mm hub shim rings)
  - 05d_r1g_lug_shims_A_black.3mf         (0.10 mm layers, 0.25 first: 0.25..0.75 mm x4 lug shims)
  - 05e_r1g_lug_shims_B_black.3mf         (0.10 mm layers, 0.20 first: 0.30..0.70 mm x4 lug shims)
  - 06a_forearm_shells_darkgrey.3mf       (forearm inboard + outboard shells)
  - 06b_forearm_cheeks_pins_darkgrey.3mf  (forearm inboard + outboard cheeks + 3x output pins)
  - 07_forearm_yaw_stack_black.3mf        (stub_ring, stub_nut, brg_spacers, drive_shaft, hub, drive/wrist plates)
  - 08_forearm_lower_shells_darkgrey.3mf  (forearm lower front + back shells)

NOTE: shoulder_pitch_loop_cover_left is intentionally EXCLUDED (deprecated X=113 placeholder; Stage 1 torso is X=108).
"""
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
EXP_SH = REPO / 'cad' / 'exports' / 'shoulder'
EXP_UA = REPO / 'cad' / 'exports' / 'upper-arm'
EXP_FA = REPO / 'cad' / 'exports' / 'forearm'
EXP_TO = REPO / 'cad' / 'exports' / 'torso'
WIP_TO = REPO / 'cad' / '_wip' / 'torso_frame'
OUT_DIR = REPO / 'cad' / '_wip' / 'prints' / 'left-arm'
EXE = Path(os.environ.get('BAMBU_STUDIO_EXE', r'C:\Program Files\Bambu Studio\bambu-studio.exe'))
BED = 256.0


def _resolve_seed() -> Path:
    env = os.environ.get('P2S_SEED_3MF')
    if env and Path(env).exists():
        return Path(env)
    candidates = [
        REPO / 'cad' / '_wip' / 'prints' / 'upper-arm' / 'upper_arm_organic_ring.3mf',
        REPO / 'cad' / 'prints' / 'upper-arm' / 'upper_arm_organic_ring.3mf',
        Path(r'Z:\.t3\worktrees\roark\torso-redesign-4de1abcfc8905607\cad\_wip\prints\upper-arm\upper_arm_organic_ring.3mf'
             if os.name == 'nt' else
             '/Users/joseph/.t3/worktrees/roark/torso-redesign-4de1abcfc8905607/cad/_wip/prints/upper-arm/upper_arm_organic_ring.3mf'),
        Path(r'Z:\code\roark-wt-left-arm\cad\_wip\prints\upper-arm\upper_arm_organic_ring.3mf'
             if os.name == 'nt' else
             '/Users/joseph/code/roark-wt-left-arm/cad/_wip/prints/upper-arm/upper_arm_organic_ring.3mf'),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(f'P2S seed 3MF not found; checked: {candidates}')


def _rotor_spacer_stl() -> Path:
    for p in (EXP_TO / 'torso_rotor_spacer.STL', EXP_SH / 'torso_rotor_spacer.STL', WIP_TO / 'torso_rotor_spacer.STL'):
        if p.exists():
            return p
    raise FileNotFoundError('torso_rotor_spacer.STL not found')


# Proper right-handed rotation matrices (det = +1) mapping CAD (X, Y, Z) -> plate (X, Y, Z_up)
R_Z_UP = np.eye(3, dtype=float)
R_Z_DOWN = np.diag([1.0, -1.0, -1.0])
R_Z_DOWN_FLIPX = np.diag([-1.0, 1.0, -1.0])  # upper arm back: seam +Z -> -Z_plate
R_Y_UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
R_Y_DOWN = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
R_X_UP = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
R_X_DOWN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)

# Base Polymaker Fiberon PET-GF15 filament & hardened Tree Hybrid process settings
FILAMENT_PET_GF15 = {
    'filament_type': ['PET-CF'],
    'filament_vendor': ['Polymaker'],
    'filament_settings_id': ['Polymaker Fiberon PET-GF15 @BBL P2S'],
    'filament_density': ['1.43'],
    'nozzle_temperature': ['295', '295'],
    'nozzle_temperature_initial_layer': ['295', '295'],
    'textured_plate_temp': ['75'],
    'textured_plate_temp_initial_layer': ['75'],
    'filament_max_volumetric_speed': ['10', '10'],
    'fan_min_speed': ['0'],
    'fan_max_speed': ['20'],
    'overhang_fan_speed': ['30'],
    'additional_cooling_fan_speed': ['0'],
    'temperature_vitrification': ['80'],
}

PROCESS_BASE = {
    'curr_bed_type': 'Textured PEI Plate',
    'layer_height': '0.2',
    'initial_layer_print_height': '0.2',
    'wall_loops': '6',
    'sparse_infill_density': '100%',
    'sparse_infill_pattern': 'zig-zag',
    'brim_type': 'no_brim',
    'brim_width': '5',
    'enable_support': '1',
    'support_type': 'tree(auto)',
    'support_style': 'tree_slim',
    'tree_support_wall_count': '1',
    'support_line_width': '0.45',
    'support_speed': ['80', '80', '80'],
    'support_interface_speed': ['60', '60', '60'],
    'tree_support_branch_angle': '35',
    'tree_support_branch_diameter': '5',
    'tree_support_tip_diameter': '0.8',
    'support_top_z_distance': '0.26',
    'support_bottom_z_distance': '0.26',
    'support_object_xy_distance': '0.65',
    'support_interface_top_layers': '2',
    'support_interface_spacing': '0.5',
    'support_threshold_angle': '30',
    'support_on_build_plate_only': '0',
}


def read_binary_stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    raw = Path(path).read_bytes()
    n = struct.unpack('<I', raw[80:84])[0]
    dt = np.dtype([('n', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
    tris = np.frombuffer(raw[84:84 + 50 * n], dtype=dt)['v'].astype(np.float64)
    flat = tris.reshape(-1, 3)
    keys = np.round(flat * 1e4).astype(np.int64)
    _, idx, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    return flat[idx], inv.reshape(-1, 3)


def _extrude_poly(poly, height: float, z0: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Watertight prism extrusion of a Shapely Polygon/MultiPolygon without requiring mapbox_earcut."""
    from shapely.geometry import Point as _SPt
    from shapely.geometry.polygon import orient as _orient
    from scipy.spatial import Delaunay

    polys = list(poly.geoms) if poly.geom_type == 'MultiPolygon' else [poly]
    all_v, all_f = [], []
    v_off = 0
    for pg in polys:
        pg = _orient(pg, sign=1.0)  # exterior CCW, interiors CW
        ext = np.asarray(pg.exterior.coords[:-1], dtype=np.float64)
        holes = [np.asarray(r.coords[:-1], dtype=np.float64) for r in pg.interiors]
        rings = [ext] + holes
        pts2 = np.vstack(rings)
        n = len(pts2)

        # Triangulate 2D face via shapely constrained_delaunay_triangles if available, else scipy Delaunay filtered by contains
        tris2 = []
        try:
            from shapely import constrained_delaunay_triangles as _cdt
            gc = _cdt(pg)
            # Map triangle vertices back to pts2 indices
            keys = {(round(float(x), 4), round(float(y), 4)): idx for idx, (x, y) in enumerate(pts2)}
            for tri in gc.geoms:
                cs = list(tri.exterior.coords[:-1])
                if len(cs) != 3:
                    continue
                idxs = [keys.get((round(float(x), 4), round(float(y), 4))) for x, y in cs]
                if any(i is None for i in idxs):
                    continue
                # Ensure CCW winding for +Z top cap
                a, b, c = pts2[idxs[0]], pts2[idxs[1]], pts2[idxs[2]]
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                    idxs = [idxs[0], idxs[2], idxs[1]]
                tris2.append(idxs)
        except Exception:
            tri = Delaunay(pts2)
            for s in tri.simplices:
                a, b, c = pts2[s[0]], pts2[s[1]], pts2[s[2]]
                cx, cy = (a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0
                if pg.contains(_SPt(cx, cy)):
                    idxs = list(s)
                    if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
                        idxs = [idxs[0], idxs[2], idxs[1]]
                    tris2.append(idxs)

        bot = np.column_stack([pts2, np.full(n, z0)])
        top = np.column_stack([pts2, np.full(n, z0 + height)])
        verts = np.vstack([bot, top])
        faces = []
        # Bottom (-Z normal -> reversed winding) and top (+Z normal)
        for a, b, c in tris2:
            faces.append([a, c, b])
            faces.append([n + a, n + b, n + c])
        # Side walls along exterior (CCW -> outward) and holes (CW -> inward toward hole)
        off = 0
        for r in rings:
            m = len(r)
            for i in range(m):
                i0, i1 = off + i, off + (i + 1) % m
                faces.append([i0, i1, n + i1])
                faces.append([i0, n + i1, n + i0])
            off += m

        all_v.append(verts)
        all_f.append(np.asarray(faces, dtype=np.int64) + v_off)
        v_off += len(verts)
    return np.vstack(all_v), np.vstack(all_f)


def _concat_vf(items: list[tuple[np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray]:
    vs, fs = [], []
    off = 0
    for v, f in items:
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    return np.vstack(vs), np.vstack(fs)


def make_fit_coupons_mesh() -> tuple[np.ndarray, np.ndarray]:
    """Generate Plate 0 test coupons: 3x 6808 housing rings (ID 52.0, 52.1, 52.2), 1x 40.0 stub ring, and 2.50 mm rotor spacer."""
    from shapely.geometry import Point, box
    from shapely.affinity import rotate

    items = []
    # 3x 6808-2RS outer-race fit test rings (ID 52.0 / 52.1 / 52.2, OD 62.0, H 9.0, 1/2/3 outer notches)
    for k, dia in enumerate((52.0, 52.1, 52.2)):
        ring = Point(0, 0).buffer(31.0, 64).difference(Point(0, 0).buffer(dia / 2.0, 64))
        for j in range(k + 1):
            nb = rotate(box(29.8, -0.6, 31.5, 0.6), j * 10.0, origin=(0, 0))
            ring = ring.difference(nb)
        v, f = _extrude_poly(ring, 9.0)
        v = v + np.array([(k - 1) * 72.0, 42.0, 0.0])
        items.append((v, f))

    # 1x 6808-2RS inner-race stub fit coupon (OD 40.0, ID 28.0, H 9.0)
    stub_poly = Point(0, 0).buffer(20.0, 64).difference(Point(0, 0).buffer(14.0, 64))
    v_st, f_st = _extrude_poly(stub_poly, 9.0)
    items.append((v_st + np.array([-42.0, -34.0, 0.0]), f_st))

    # 1x 2.50 mm torso_rotor_spacer (validates M4 & Ø4.02 dowel fit in PET-GF15 before printing main plates)
    vs, fs = read_binary_stl(_rotor_spacer_stl())
    vs = vs @ R_X_UP.T
    vs -= np.array([(vs[:, 0].min() + vs[:, 0].max()) / 2.0, (vs[:, 1].min() + vs[:, 1].max()) / 2.0, vs[:, 2].min()])
    items.append((vs + np.array([42.0, -34.0, 0.0]), fs))

    return _concat_vf(items)


def make_r1e_shims_mesh(plate_key: str) -> tuple[np.ndarray, np.ndarray]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import shim_print as SP
    _, ts = SP.PLATES[plate_key]
    items = []
    pitch = 80.0
    for i, t in enumerate(ts):
        cx, cy = (i % 3 - 1) * pitch, (i // 3 - 1) * pitch
        poly, _ = SP.ring_outline(t)
        v, f = _extrude_poly(poly, t)
        items.append((v + np.array([cx, cy, 0.0]), f))
    return _concat_vf(items)


def make_r1g_lug_shims_mesh(plate_key: str) -> tuple[np.ndarray, np.ndarray]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import lug_shim_print as LP
    _, ts = LP.PLATES[plate_key]
    items = []
    for i, t in enumerate(ts):
        cx, cy = (i % 4) * 22.0, (i // 4) * 15.0
        p, lip, _ = LP.outline(t)
        vp, fp = _extrude_poly(p, t, z0=0.0)
        items.append((vp + np.array([cx - 18.9, cy - 287.2, 0.0]), fp))
        vl, fl = _extrude_poly(lip, 1.2, z0=t)
        items.append((vl + np.array([cx - 18.9, cy - 287.2, 0.0]), fl))
    return _concat_vf(items)


def pack_parts(items: list[tuple[np.ndarray, np.ndarray]], gap: float = 10.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Shelf-pack rotated part meshes onto Z=0 plane, centered inside 256 x 256 bed."""
    # Sort largest XY footprint first for compact shelf packing
    prepped = []
    for verts, faces in items:
        v = verts.copy()
        lo, hi = v.min(axis=0), v.max(axis=0)
        v -= np.array([lo[0], lo[1], lo[2]])
        sz = hi - lo
        prepped.append((sz[1], sz[0], v, faces, sz))
    prepped.sort(key=lambda t: (-t[0], -t[1]))

    max_w = BED - 16.0
    x_cur, y_cur, row_h = 0.0, 0.0, 0.0
    placed_v, placed_f = [], []
    v_off = 0
    for _, _, v, f, sz in prepped:
        if x_cur > 0.0 and x_cur + sz[0] > max_w:
            x_cur = 0.0
            y_cur += row_h + gap
            row_h = 0.0
        vv = v + np.array([x_cur, y_cur, 0.0])
        placed_v.append(vv)
        placed_f.append(f + v_off)
        v_off += len(vv)
        x_cur += sz[0] + gap
        row_h = max(row_h, sz[1])

    V = np.vstack(placed_v)
    F = np.vstack(placed_f)
    lo, hi = V.min(axis=0), V.max(axis=0)
    size = hi - lo
    if size[0] > BED - 6.0 or size[1] > BED - 6.0 or size[2] > BED - 2.0:
        raise RuntimeError(f'Plate exceeds P2S 256 mm bed: {size.round(1)}')
    # Center in XY, sit bottom at Z = 0
    V[:, 0] -= (lo[0] + hi[0]) / 2.0
    V[:, 1] -= (lo[1] + hi[1]) / 2.0
    V[:, 2] -= lo[2]
    return V, F, size


def build_plate_items(spec: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if 'builder' in spec:
        v, f = spec['builder']()
        lo, hi = v.min(axis=0), v.max(axis=0)
        size = hi - lo
        v = v.copy()
        v[:, 0] -= (lo[0] + hi[0]) / 2.0
        v[:, 1] -= (lo[1] + hi[1]) / 2.0
        v[:, 2] -= lo[2]
        return v, f, size
    items = []
    for stl_path, rot, qty in spec['parts']:
        v0, f0 = read_binary_stl(stl_path)
        vr = v0 @ rot.T
        for _ in range(qty):
            items.append((vr, f0))
    return pack_parts(items, gap=spec.get('gap', 10.0))


def build_input_3mf(name: str, spec: dict, seed: Path, work_dir: Path) -> tuple[Path, np.ndarray, int]:
    verts, faces, size = build_plate_items(spec)
    # Center Z about 0 in object local coords, then lift by h = size[2]/2 in transform (matches Bambu seed)
    h = float(size[2] / 2.0)
    v_loc = verts.copy()
    v_loc[:, 2] -= h

    vs = '\n'.join(f'     <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in v_loc)
    ts = '\n'.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)

    colour = '#1E1E1E' if spec['color'] == 'black' else '#4A4D52'
    proc_overrides = dict(PROCESS_BASE, **spec.get('process', {}))
    fil_overrides = dict(FILAMENT_PET_GF15, filament_colour=[colour])

    with zipfile.ZipFile(seed) as z:
        obj = z.read('3D/Objects/object_1.model').decode('utf-8')
        head = obj[:obj.index('<object id="1"')]
        tail = obj[obj.index('</resources>'):]
        new_obj = (
            head
            + '<object id="1" p:UUID="00010000-81cb-4c03-9d28-80fed5dfa1dc" type="model">\n'
            + '   <mesh>\n    <vertices>\n' + vs + '\n    </vertices>\n    <triangles>\n' + ts
            + '\n    </triangles>\n   </mesh>\n  </object>\n  '
            + tail
        )

        mdl = z.read('3D/3dmodel.model').decode('utf-8')
        mdl = re.sub(r'(<item objectid="2"[^>]*transform=")[^"]*"',
                     rf'\g<1>1 0 0 0 1 0 0 0 1 128 128 {h:.5f}"', mdl)

        cfg = z.read('Metadata/model_settings.config').decode('utf-8')
        cfg = cfg.replace('upper_arm_organic_ring', name)
        cfg = re.sub(r'face_count="\d+"', f'face_count="{len(faces)}"', cfg)
        cfg = re.sub(r'(key="matrix" value=")[^"]*"',
                     rf'\g<1>1 0 0 0 0 1 0 0 0 0 1 {h:.5f} 0 0 0 1"', cfg)
        cfg = re.sub(r'(key="source_offset_z" value=")[^"]*"', rf'\g<1>{h:.5f}"', cfg)

        ps = json.loads(z.read('Metadata/project_settings.config').decode('utf-8'))
        ps.update(proc_overrides)
        ps.update(fil_overrides)
        diff = list(ps.get('different_settings_to_system') or ['', '', ''])
        while len(diff) < 3:
            diff.append('')
        diff[0] = ';'.join(sorted(set(k for k in diff[0].split(';') if k) | set(proc_overrides.keys())))
        diff[1] = ';'.join(sorted(set(k for k in diff[1].split(';') if k) | set(fil_overrides.keys())))
        ps['different_settings_to_system'] = diff

        src = work_dir / f'{name}_input.3mf'
        drop = {'Metadata/plate_1.gcode', 'Metadata/plate_1.gcode.md5', 'Metadata/slice_info.config', 'Metadata/plate_1.json'}
        with zipfile.ZipFile(src, 'w', zipfile.ZIP_DEFLATED) as o:
            for info in z.infolist():
                if info.filename in drop or info.filename.endswith('.png'):
                    continue
                data = z.read(info.filename)
                if info.filename == '3D/Objects/object_1.model':
                    data = new_obj.encode('utf-8')
                elif info.filename == '3D/3dmodel.model':
                    data = mdl.encode('utf-8')
                elif info.filename == 'Metadata/model_settings.config':
                    data = cfg.encode('utf-8')
                elif info.filename == 'Metadata/project_settings.config':
                    data = json.dumps(ps, indent=4).encode('utf-8')
                o.writestr(info, data)
    return src, size, len(faces)


def get_plates() -> dict[str, dict]:
    sp_stl = _rotor_spacer_stl()
    return {
        '00_fit_coupons_black': dict(
            color='black',
            builder=make_fit_coupons_mesh,
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '01_shoulder_drum_black': dict(
            color='black',
            parts=[
                (EXP_SH / 'shoulder_roll_drum_left.STL', R_Z_DOWN, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', support_threshold_angle='30', brim_type='outer_only', brim_width='5'),
        ),
        '02a_shoulder_cap_hub_spacer_black': dict(
            color='black',
            parts=[
                (EXP_SH / 'shoulder_roll_cap_left.STL', R_Z_DOWN, 1),
                (EXP_SH / 'shoulder_hub_left.STL', R_Y_DOWN, 1),
                (sp_stl, R_X_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', brim_type='no_brim'),
        ),
        '02b_shoulder_ring_caps_black': dict(
            color='black',
            gap=6.0,
            parts=[
                (EXP_SH / 'shoulder_pitch_flange_ring_left.STL', R_X_UP, 1),
                (EXP_SH / 'shoulder_roll_cover_ring_left.STL', R_Z_DOWN, 1),
                (EXP_SH / 'shoulder_roll_drum_port_cap_left.STL', R_X_UP, 1),
                (EXP_SH / 'shoulder_roll_drum_top_port_cap_left.STL', R_Y_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '03_shoulder_fork_darkgrey': dict(
            color='darkgrey',
            parts=[
                (EXP_SH / 'shoulder_fork_front_left.STL', R_Y_UP, 1),
                (EXP_SH / 'shoulder_fork_rear_left.STL', R_Y_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', support_threshold_angle='30', brim_type='outer_only', brim_width='5'),
        ),
        '04_upper_arm_shells_darkgrey': dict(
            color='darkgrey',
            parts=[
                (EXP_UA / 'upper_arm_organic_front_left.STL', R_Z_UP, 1),
                (EXP_UA / 'upper_arm_organic_back_left.STL', R_Z_DOWN_FLIPX, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='50%', enable_support='1', support_threshold_angle='30', brim_type='outer_only', brim_width='5'),
        ),
        '05a_arm_internals_caps_black': dict(
            color='black',
            parts=[
                (EXP_UA / 'upper_arm_organic_rs02_ring_left.STL', R_X_DOWN, 1),
                (EXP_UA / 'upper_arm_elbow_stub_retainer_left.STL', R_X_UP, 1),
                (EXP_FA / 'forearm_organic_cap_inboard_left.STL', R_X_UP, 1),
                (EXP_FA / 'forearm_organic_cap_outboard_left.STL', R_X_DOWN, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '05b_r1e_shim_rings_A_black': dict(
            color='black',
            builder=lambda: make_r1e_shims_mesh('A'),
            process=dict(layer_height='0.1', initial_layer_print_height='0.20', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '05c_r1e_shim_rings_B_black': dict(
            color='black',
            builder=lambda: make_r1e_shims_mesh('B'),
            process=dict(layer_height='0.1', initial_layer_print_height='0.15', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '05d_r1g_lug_shims_A_black': dict(
            color='black',
            builder=lambda: make_r1g_lug_shims_mesh('A'),
            process=dict(layer_height='0.1', initial_layer_print_height='0.25', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '05e_r1g_lug_shims_B_black': dict(
            color='black',
            builder=lambda: make_r1g_lug_shims_mesh('B'),
            process=dict(layer_height='0.1', initial_layer_print_height='0.20', sparse_infill_density='100%', enable_support='0', brim_type='no_brim'),
        ),
        '06a_forearm_shells_darkgrey': dict(
            color='darkgrey',
            parts=[
                (EXP_FA / 'forearm_organic_shell_inboard_left.STL', R_X_DOWN, 1),
                (EXP_FA / 'forearm_organic_shell_outboard_left.STL', R_X_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='50%', enable_support='1', support_threshold_angle='30', brim_type='outer_only', brim_width='5'),
        ),
        '06b_forearm_cheeks_pins_darkgrey': dict(
            color='darkgrey',
            parts=[
                (EXP_FA / 'forearm_organic_cheek_inboard_left.STL', R_X_DOWN, 1),
                (EXP_FA / 'forearm_organic_cheek_outboard_left.STL', R_X_UP, 1),
                (EXP_FA / 'forearm_organic_output_pin.STL', R_Z_UP, 3),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', brim_type='no_brim'),
        ),
        '07_forearm_yaw_stack_black': dict(
            color='black',
            parts=[
                (EXP_FA / 'forearm_organic_stub_ring_left.STL', R_Y_DOWN, 1),
                (EXP_FA / 'forearm_organic_stub_nut_left.STL', R_Y_UP, 1),
                (EXP_FA / 'forearm_organic_brg_spacer_in_left.STL', R_Y_UP, 1),
                (EXP_FA / 'forearm_organic_brg_spacer_out_left.STL', R_Y_UP, 1),
                (EXP_FA / 'forearm_organic_drive_shaft_left.STL', R_Y_DOWN, 1),
                (EXP_FA / 'forearm_organic_hub_left.STL', R_Y_DOWN, 1),
                (EXP_FA / 'forearm_organic_drive_plate_left.STL', R_Y_UP, 1),
                (EXP_FA / 'forearm_organic_wrist_plate_left.STL', R_Y_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', brim_type='no_brim'),
        ),
        '08_forearm_lower_shells_darkgrey': dict(
            color='darkgrey',
            parts=[
                (EXP_FA / 'forearm_organic_shell_lower_front_left.STL', R_Y_UP, 1),
                (EXP_FA / 'forearm_organic_shell_lower_back_left.STL', R_Y_UP, 1),
            ],
            process=dict(wall_loops='6', sparse_infill_density='100%', enable_support='1', brim_type='outer_only', brim_width='5'),
        ),
    }


def slice_one(name: str, spec: dict, seed: Path) -> dict:
    # Stage Bambu CLI profile & scratch strictly in local VM %TEMP%, always cleaned in finally:
    wdir = Path(tempfile.mkdtemp(prefix=f'bambu_{name}_'))
    (wdir / 'profile').mkdir(parents=True)
    final_name = f'{name}.3mf'
    out_3mf = OUT_DIR / final_name

    try:
        src, size, nfaces = build_input_3mf(name, spec, seed, wdir)
        if not EXE.exists():
            shutil.copy2(src, out_3mf)
            return dict(name=name, color=spec['color'], sliced=False, size_mm=[round(float(v), 1) for v in size], faces=nfaces, file=str(out_3mf))

        local_out = wdir / 'out'
        local_out.mkdir(parents=True)
        cmd = [
            str(EXE), '--datadir', str(wdir / 'profile'),
            '--debug', '1', '--slice', '0',
            '--export-3mf', final_name,
            '--outputdir', str(local_out),
            str(src),
        ]
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, creationflags=flags)

        local_3mf = local_out / final_name
        if local_3mf.exists():
            shutil.copy2(local_3mf, out_3mf)

        res = dict(
            name=name, color=spec['color'], exit=r.returncode, sliced=out_3mf.exists(),
            size_mm=[round(float(v), 1) for v in size], faces=nfaces, file=str(out_3mf),
        )
        if out_3mf.exists():
            with zipfile.ZipFile(out_3mf) as z:
                if 'Metadata/slice_info.config' in z.namelist():
                    s = z.read('Metadata/slice_info.config').decode('utf-8', errors='replace')
                    info = dict(re.findall(r'key="(prediction|weight)" value="([^"]*)"', s))
                    res['prediction_s'] = int(float(info['prediction'])) if 'prediction' in info else None
                    res['weight_g'] = round(float(info['weight']), 1) if 'weight' in info else None
                    res['warnings'] = re.findall(r'<warning[^>]*>', s)
                gcodes = [n for n in z.namelist() if n.endswith('.gcode')]
                if gcodes:
                    txt = z.read(gcodes[0]).decode('utf-8', errors='replace')
                    for key in ('total filament weight', 'model printing time', 'total estimated time'):
                        mt = re.search(rf'^; {key}[^:\n]*: (.+)$', txt, re.M)
                        if mt:
                            res[key] = mt.group(1).strip()
        if res.get('weight_g') and res['weight_g'] > 950.0:
            raise RuntimeError(f'{name} exceeds 1 kg spool limit: {res["weight_g"]} g')
        print(json.dumps(res), flush=True)
        return res
    finally:
        shutil.rmtree(wdir, ignore_errors=True)
        stray = OUT_DIR / 'plate_1.gcode'
        if stray.exists():
            stray.unlink(missing_ok=True)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seed = _resolve_seed()
    plates = get_plates()
    names = sys.argv[1:] or list(plates.keys())
    summary_path = OUT_DIR / 'slice_summary.json'
    results = json.loads(summary_path.read_text()) if (sys.argv[1:] and summary_path.exists()) else {}
    for name in names:
        results[name] = slice_one(name, plates[name], seed)
    summary_path.write_text(json.dumps(results, indent=2))

    # Print spool totals
    totals = {'black': 0.0, 'darkgrey': 0.0}
    total_s = 0
    for k, r in results.items():
        w = r.get('weight_g') or 0.0
        totals[r.get('color', 'black')] = round(totals.get(r.get('color', 'black'), 0.0) + w, 1)
        total_s += r.get('prediction_s') or 0
    print(f'\nSLICE COMPLETE: {len(results)} plates -> {OUT_DIR}', flush=True)
    print(f'SPOOL TOTALS (PET-GF15): Black={totals["black"]:.1f} g / 1000 g | Dark Grey={totals["darkgrey"]:.1f} g / 1000 g | Total time={total_s/3600:.1f} h', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

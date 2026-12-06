"""Slice Phase 1A Print-First Inner Torso Frame STLs into ready-to-print Bambu Studio .3mf projects
for the Bambu Lab P2S (0.4 mm High Flow nozzle, Cool Plate SuperTack 70 C, Generic PETG / PETG-HF).

Uses the accepted in-repo P2S seed project (cad/prints/upper-arm/upper_arm_organic_ring.3mf), preserves
all changed settings in different_settings_to_system so Bambu Studio never resets walls/infill on open,
and runs Bambu Studio CLI (--slice 0 --export-3mf) on joey-vm to verify times, weights, and zero warnings.

Outputs (cad/_wip/torso_frame/prints/):
  - torso_upper_core.3mf      (upright, 4 walls, 15% gyroid, Tree Hybrid 0.20 mm sync layers, 8 mm outer brim)
  - torso_lower_truss.3mf     (upright, 4 walls, 15% gyroid, Tree Hybrid 0.20 mm sync layers, 8 mm outer brim)
  - torso_pitch_cup_left.3mf  (flat flange down, 6 walls, 100% solid, Tree Hybrid 0.20 mm sync layers, no brim)
  - torso_pitch_cup_right.3mf (flat flange down, 6 walls, 100% solid, Tree Hybrid 0.20 mm sync layers, no brim)
  - torso_bench_pedestal.3mf  (upright, 3 walls, 15% gyroid, Tree Hybrid 0.20 mm sync layers, 8 mm outer brim)
"""
import json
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
SRC_DIR = REPO / 'cad' / '_wip' / 'torso_frame'
OUT_DIR = SRC_DIR / 'prints'


def _resolve_seed():
    env = os.environ.get('P2S_SEED_3MF')
    if env:
        return Path(env)
    candidates = [
        REPO / 'cad' / '_wip' / 'prints' / 'upper-arm' / 'upper_arm_organic_ring.3mf',
        REPO / 'cad' / 'prints' / 'upper-arm' / 'upper_arm_organic_ring.3mf',
        Path(r'Z:\code\roark-wt-left-arm\cad\_wip\prints\upper-arm\upper_arm_organic_ring.3mf'
             if os.name == 'nt' else '/Users/joseph/code/roark-wt-left-arm/cad/_wip/prints/upper-arm/upper_arm_organic_ring.3mf'),
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


SEED = _resolve_seed()
EXE = Path(os.environ.get('BAMBU_STUDIO_EXE', r'C:\Program Files\Bambu Studio\bambu-studio.exe'))
BED = 256.0

# Proper right-handed rotation matrices (det = +1) mapping CAD (X, Y, Z) -> Bambu plate (X, Y, Z_up)
R_Y_UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)       # +Y up -> +Z plate up
R_X_POS_UP = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)    # +X up -> +Z plate up (left cup flange down)
R_X_NEG_UP = np.array([[0, 1, 0], [0, 0, -1], [-1, 0, 0]], float)  # -X up -> +Z plate up (right cup flange down)

# Minimal-diff PETG / PETG-HF support & Layer-1 fixes on top of Bambu's tuned P2S stock preset:
#   1. independent_support_layer_height='0' -> forces 0.20 mm support layers (kills 0.279 mm Layer-2 jump/delamination)
#   2. raft_first_layer_density='100%' + raft_first_layer_expansion='5' -> solid fused tree base pad (no loose 90% zigzag)
#   3. Slow Layer 1 (25/30 mm/s, 1500 accel), 500 mm/s travel, 0.6 mm Normal Lift Z-hop -> zero base peel/snag
#   4. Keep Bambu stock Tree Hybrid, Auto support wall loops, 0.20 mm Top Z & 0.50 mm interface spacing (zero roof droop),
#      stock support speeds & branch sizes; 15 deg threshold on tall frames supports flat horizontal roofs only.
PETG_FIRST_LAYER_SAFE = dict(
    independent_support_layer_height='0',
    raft_first_layer_density='100%',
    raft_first_layer_expansion='5',
    initial_layer_speed=['25', '25', '25'],
    initial_layer_infill_speed=['30', '30', '30'],
    initial_layer_travel_acceleration=['1500', '1500', '1500'],
    travel_speed=['500', '500', '500'],
    z_hop=['0.6', '0.6', '0.6'],
    z_hop_types=['Normal Lift', 'Normal Lift', 'Normal Lift'],
)

PETG_TREE_TALL = dict(
    **PETG_FIRST_LAYER_SAFE,
    enable_support='1',
    support_type='tree(auto)',
    support_style='tree_hybrid',
    support_threshold_angle='15',
    support_on_build_plate_only='1',
    support_top_z_distance='0.2',
    support_object_xy_distance='0.5',
)

PETG_TREE_SUPPORTS = dict(
    **PETG_FIRST_LAYER_SAFE,
    enable_support='1',
    support_type='tree(auto)',
    support_style='tree_hybrid',
    support_threshold_angle='45',
    support_on_build_plate_only='1',
    support_top_z_distance='0.2',
    support_object_xy_distance='0.5',
)

PARTS = {
    'torso_upper_core': dict(
        stl='torso_upper_core.STL', rot=R_Y_UP,
        settings=dict(wall_loops='4', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
                      brim_type='outer_only', brim_width='8', **PETG_TREE_TALL),
    ),
    'torso_lower_truss': dict(
        stl='torso_lower_truss.STL', rot=R_Y_UP,
        settings=dict(wall_loops='4', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
                      brim_type='outer_only', brim_width='8', **PETG_TREE_TALL),
    ),
    'torso_pitch_cup_left': dict(
        stl='torso_pitch_cup_left.STL', rot=R_X_POS_UP,
        settings=dict(wall_loops='6', sparse_infill_density='100%', sparse_infill_pattern='zig-zag',
                      brim_type='no_brim', **PETG_TREE_SUPPORTS),
    ),
    'torso_pitch_cup_right': dict(
        stl='torso_pitch_cup_right.STL', rot=R_X_NEG_UP,
        settings=dict(wall_loops='6', sparse_infill_density='100%', sparse_infill_pattern='zig-zag',
                      brim_type='no_brim', **PETG_TREE_SUPPORTS),
    ),
    'torso_bench_pedestal': dict(
        stl='torso_bench_pedestal.STL', rot=R_Y_UP,
        settings=dict(wall_loops='3', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
                      brim_type='outer_only', brim_width='8', **PETG_TREE_TALL),
    ),
}


def read_binary_stl(path):
    """Return deduplicated (verts (V,3), faces (F,3)) from binary STL."""
    raw = Path(path).read_bytes()
    n = struct.unpack('<I', raw[80:84])[0]
    dt = np.dtype([('n', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
    tris = np.frombuffer(raw[84:84 + 50 * n], dtype=dt)['v'].astype(np.float64)
    flat = tris.reshape(-1, 3)
    # Deduplicate vertices to 1e-4 mm so 3MF XML stays compact and watertight
    keys = np.round(flat * 1e4).astype(np.int64)
    _, idx, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    verts = flat[idx]
    faces = inv.reshape(-1, 3)
    return verts, faces


def build_input_3mf(name, spec, work_dir):
    verts, faces = read_binary_stl(SRC_DIR / spec['stl'])
    verts = verts @ spec['rot'].T
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    size = hi - lo
    if size[0] > BED - 6 or size[1] > BED - 6 or size[2] > BED - 2:
        raise RuntimeError(f'{name} exceeds P2S bed: {size.round(2)}')
    # Center mesh about local origin; place bottom on Z=0 via object transform at (128, 128, size[2]/2)
    center = (lo + hi) / 2.0
    v_loc = verts - center
    h = float(size[2] / 2.0)

    vs = '\n'.join(f'     <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in v_loc)
    ts = '\n'.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)

    with zipfile.ZipFile(SEED) as z:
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
        ps.update(spec['settings'])
        # Route every key we touched into the right different_settings_to_system slot (0=process, 1=filament, 2=printer)
        diff = list(ps.get('different_settings_to_system') or ['', '', ''])
        printer_keys = {'z_hop', 'z_hop_types'}
        proc_keys = set(spec['settings'].keys()) - printer_keys
        prn_keys = set(spec['settings'].keys()) & printer_keys
        diff[0] = ';'.join(sorted(set(k for k in diff[0].split(';') if k) | proc_keys))
        diff[2] = ';'.join(sorted(set(k for k in diff[2].split(';') if k) | prn_keys))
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


def slice_one(name, spec):
    # Stage Bambu profile & input 3MF on local VM NVMe (%TEMP%) instead of Parallels host share, and always clean up.
    wdir = Path(tempfile.mkdtemp(prefix=f'bambu_{name}_'))
    (wdir / 'profile').mkdir(parents=True)
    final_name = f'{name}.3mf'
    out_3mf = OUT_DIR / final_name

    try:
        src, size, nfaces = build_input_3mf(name, spec, wdir)

        if not EXE.exists():
            shutil.copy2(src, out_3mf)
            return dict(name=name, sliced=False, size_mm=[round(float(v), 1) for v in size], faces=nfaces, file=str(out_3mf))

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

        res = dict(name=name, exit=r.returncode, sliced=out_3mf.exists(),
                   size_mm=[round(float(v), 1) for v in size], faces=nfaces, file=str(out_3mf))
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
        print(json.dumps(res), flush=True)
        return res
    finally:
        shutil.rmtree(wdir, ignore_errors=True)
        stray_gcode = OUT_DIR / 'plate_1.gcode'
        if stray_gcode.exists():
            stray_gcode.unlink(missing_ok=True)
        old_work = OUT_DIR / '_work'
        if old_work.exists():
            shutil.rmtree(old_work, ignore_errors=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = OUT_DIR / 'slice_summary.json'
    names = sys.argv[1:] or list(PARTS.keys())
    results = json.loads(summary_path.read_text()) if (sys.argv[1:] and summary_path.exists()) else {}
    for name in names:
        results[name] = slice_one(name, PARTS[name])
    summary_path.write_text(json.dumps(results, indent=2))
    print('SLICE COMPLETE:', len(results), '3MF files written to', OUT_DIR)


if __name__ == '__main__':
    main()

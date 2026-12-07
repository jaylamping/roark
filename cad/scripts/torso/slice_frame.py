"""Slice Phase 1A Print-First Inner Torso Frame STLs into ready-to-print Bambu Studio .3mf projects
for the Bambu Lab P2S (0.4 mm High Flow nozzle, Textured PEI Plate 80->75 C, PETG-HF 245 C / PETG 255 C).

Uses a P2S seed project (P2S_SEED_3MF env override, else cad/_wip/prints/upper-arm/upper_arm_organic_ring.3mf or
cad/prints/upper-arm/upper_arm_organic_ring.3mf), registers all changed keys in the matching
different_settings_to_system slots ([0] process, [1..N] filaments, [N+1] printer) so Bambu Studio never resets
walls/infill/temps/Z-hop on open, and runs Bambu Studio CLI (--slice 0 --export-3mf) on joey-vm while
verifying Layer 1-4 G-code, nozzle/bed temps, aux fan state, and zero warnings.

Outputs (cad/_wip/torso_frame/prints/):
  - torso_upper_core.3mf      (upright, 4 walls, 15% gyroid, Textured PEI 80->75 C, 0.24 mm L1, Tree Hybrid 15 deg, 8 mm brim)
  - torso_lower_truss.3mf     (upright, 4 walls, 15% gyroid, Textured PEI 80->75 C, 0.24 mm L1, Tree Hybrid 15 deg, 8 mm brim)
  - torso_pitch_cup_left.3mf  (flat flange down, 6 walls, 100% solid, Textured PEI 80->75 C, 0.24 mm L1, Tree Hybrid 45 deg, no brim)
  - torso_pitch_cup_right.3mf (flat flange down, 6 walls, 100% solid, Textured PEI 80->75 C, 0.24 mm L1, Tree Hybrid 45 deg, no brim)
  - torso_bench_pedestal.3mf  (upright, 3 walls, 15% gyroid, Textured PEI 80->75 C, 0.24 mm L1, Tree Hybrid 15 deg, 8 mm brim)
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

# Proven P2S Textured PEI + PETG / PETG-HF support & Layer-1 recipe (minimal diff from Bambu stock):
#   1. Textured PEI Plate (G29.1 Z0.01 vs SuperTack +0.03), 80 C Layer 1 / 75 C body, 0.24 mm initial layer squish
#   2. independent_support_layer_height='0' -> forces 0.20 mm support layers (kills 0.279 mm Layer-2 jump/delamination)
#   3. raft_first_layer_density='100%' + raft_first_layer_expansion='5' -> solid fused tree base pad (no loose 90% zigzag)
#   4. Slow Layer 1 (25/30 mm/s, 1500 accel), 500 mm/s travel, 0.6 mm Normal Lift Z-hop,
#      reduce_infill_retraction_mode='Disabled' (Bambu Studio 2.09), raft_layers='0'
#   5. Keep Bambu stock Tree Hybrid, Auto support wall loops, 0.20 mm Top Z & 0.50 mm interface spacing (zero roof droop),
#      stock support speeds & branch sizes; 15 deg threshold on tall frames supports flat horizontal roofs only.
PETG_FIRST_LAYER_SAFE = dict(
    curr_bed_type='Textured PEI Plate',
    initial_layer_print_height='0.24',
    raft_layers='0',
    independent_support_layer_height='0',
    raft_first_layer_density='100%',
    raft_first_layer_expansion='5',
    reduce_infill_retraction_mode='Disabled',
    initial_layer_speed=['25', '25', '25'],
    initial_layer_infill_speed=['30', '30', '30'],
    initial_layer_travel_acceleration=['1500', '1500', '1500'],
    travel_speed=['500', '500', '500'],
    z_hop=['0.6', '0.6', '0.6'],
    z_hop_types=['Normal Lift', 'Normal Lift', 'Normal Lift'],
    retraction_minimum_travel=['1', '1', '1'],
)

PETG_TREE_TALL = dict(
    **PETG_FIRST_LAYER_SAFE,
    enable_support='1',
    support_type='tree(auto)',
    support_style='tree_hybrid',
    support_threshold_angle='15',
    support_on_build_plate_only='1',
    support_interface_top_layers='2',
    support_interface_spacing='0.5',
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
    support_interface_top_layers='2',
    support_interface_spacing='0.5',
    support_top_z_distance='0.2',
    support_object_xy_distance='0.5',
)

PARTS = {
    'torso_upper_core': dict(
        stl='torso_upper_core.STL', rot=R_Y_UP,
        settings=dict(wall_loops='4', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
                      brim_type='outer_only', brim_width='8', **{**PETG_TREE_TALL, 'support_threshold_angle': '25'}),
    ),
    'torso_lower_truss': dict(
        stl='torso_lower_truss.STL', rot=R_Y_UP,
        settings=dict(wall_loops='4', sparse_infill_density='15%', sparse_infill_pattern='gyroid',
                      brim_type='outer_only', brim_width='8', **PETG_TREE_TALL),
    ),
    'torso_pitch_cup_left': dict(
        stl='torso_pitch_cup_left.STL', rot=R_X_POS_UP, prefer_petg_slot=True,
        settings=dict(wall_loops='6', sparse_infill_density='100%', sparse_infill_pattern='zig-zag',
                      brim_type='no_brim', **PETG_TREE_SUPPORTS),
    ),
    'torso_pitch_cup_right': dict(
        stl='torso_pitch_cup_right.STL', rot=R_X_NEG_UP, prefer_petg_slot=True,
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


def _sub_required(pattern, repl, text, label):
    out, count = re.subn(pattern, repl, text)
    if count == 0:
        raise RuntimeError(f'Seed XML missing expected {label} pattern: {pattern}')
    return out


def _clean_diff_tokens(entry):
    return {k for k in entry.split(';') if k and re.fullmatch(r'[a-z][a-z0-9_]*', k)}


def _pick_extruder_slot(ftypes, fids, prefer_standard_petg):
    """Return 1-based filament slot index for PETG-HF (default) or standard PETG (pitch cups)."""
    petg_slots = [i for i, ft in enumerate(ftypes) if str(ft).upper().startswith('PETG')]
    if not petg_slots:
        return 1
    if prefer_standard_petg:
        for i in petg_slots:
            fid = fids[i] if i < len(fids) else ''
            if 'HF' not in fid.upper():
                return i + 1
    else:
        for i in petg_slots:
            fid = fids[i] if i < len(fids) else ''
            if 'HF' in fid.upper():
                return i + 1
    return petg_slots[0] + 1


def _pad_list(values, length, default):
    out = list(values) if values else []
    while len(out) < length:
        out.append(out[-1] if out else default)
    return out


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
        mdl = _sub_required(r'(<item objectid="2"[^>]*transform=")[^"]*"',
                            rf'\g<1>1 0 0 0 1 0 0 0 1 128 128 {h:.5f}"', mdl, '3dmodel item transform')

        cfg = z.read('Metadata/model_settings.config').decode('utf-8')
        cfg = _sub_required(r'(key="(?:name|source_file)" value=")[^"]*"', rf'\g<1>{name}"', cfg, 'model name')
        cfg = _sub_required(r'face_count="\d+"', f'face_count="{len(faces)}"', cfg, 'face_count')
        cfg = _sub_required(r'(key="matrix" value=")[^"]*"',
                            rf'\g<1>1 0 0 0 0 1 0 0 0 0 1 {h:.5f} 0 0 0 1"', cfg, 'part matrix')
        cfg = _sub_required(r'(key="source_offset_z" value=")[^"]*"', rf'\g<1>{h:.5f}"', cfg, 'source_offset_z')
        cfg = re.sub(r'(<assemble_item object_id="2" instance_id="0" transform=")[^"]*"',
                     rf'\g<1>1 0 0 0 1 0 0 0 1 128 128 {h:.5f}"', cfg)
        # Drop any per-plate curr_bed_type metadata that would override project_settings.config
        cfg = re.sub(r'\s*<metadata key="curr_bed_type"[^/]*/>\n?', '\n', cfg)

        ps = json.loads(z.read('Metadata/project_settings.config').decode('utf-8'))
        ftypes = list(ps.get('filament_type') or ['PETG'])
        fids = list(ps.get('filament_settings_id') or [])
        n_fil = len(ftypes)

        slot = _pick_extruder_slot(ftypes, fids, bool(spec.get('prefer_petg_slot')))
        if re.search(r'key="extruder" value="\d+"', cfg):
            cfg = re.sub(r'(key="extruder" value=")\d+"', rf'\g<1>{slot}"', cfg, count=1)
        else:
            cfg = _sub_required(r'(<object id="2">\s*\n)',
                                rf'\g<1>    <metadata key="extruder" value="{slot}"/>\n', cfg, 'object extruder')

        ps.update(spec['settings'])
        # Remove deprecated 2.08 key if inherited from an older seed
        ps.pop('reduce_infill_retraction', None)

        # Enforce Textured PEI bed temps (80->75 C), 0% aux fan, and >=245 C nozzle floor on every PETG slot
        t_bed = _pad_list(ps.get('textured_plate_temp'), n_fil, '75')
        t_bed0 = _pad_list(ps.get('textured_plate_temp_initial_layer'), n_fil, '80')
        aux_fan = _pad_list(ps.get('additional_cooling_fan_speed'), n_fil, '0')
        t_noz = list(ps.get('nozzle_temperature') or [])
        t_noz0 = list(ps.get('nozzle_temperature_initial_layer') or [])
        per_noz = max(1, len(t_noz) // max(1, n_fil)) if t_noz else 0
        per_noz0 = max(1, len(t_noz0) // max(1, n_fil)) if t_noz0 else 0

        touched_fil_keys = {}
        for i, ft in enumerate(ftypes):
            if not str(ft).upper().startswith('PETG'):
                continue
            fk = {'textured_plate_temp', 'textured_plate_temp_initial_layer', 'additional_cooling_fan_speed'}
            t_bed[i] = '75'
            t_bed0[i] = '80'
            aux_fan[i] = '0'
            if per_noz:
                for j in range(i * per_noz, min((i + 1) * per_noz, len(t_noz))):
                    if int(float(t_noz[j])) < 245:
                        t_noz[j] = '245'
                        fk.add('nozzle_temperature')
            if per_noz0:
                for j in range(i * per_noz0, min((i + 1) * per_noz0, len(t_noz0))):
                    if int(float(t_noz0[j])) < 245:
                        t_noz0[j] = '245'
                        fk.add('nozzle_temperature_initial_layer')
            touched_fil_keys[i] = fk

        ps['textured_plate_temp'] = t_bed
        ps['textured_plate_temp_initial_layer'] = t_bed0
        ps['additional_cooling_fan_speed'] = aux_fan
        if t_noz:
            ps['nozzle_temperature'] = t_noz
        if t_noz0:
            ps['nozzle_temperature_initial_layer'] = t_noz0

        # Bambu Studio different_settings_to_system layout: [0] Process, [1..n_fil] Filaments 1..N, [n_fil+1] Printer
        diff = list(ps.get('different_settings_to_system') or [])
        while len(diff) < n_fil + 2:
            diff.append('')
        printer_keys = {'z_hop', 'z_hop_types', 'retraction_minimum_travel'}
        skip_diff = {'curr_bed_type'}
        proc_keys = set(spec['settings'].keys()) - printer_keys - skip_diff
        prn_keys = set(spec['settings'].keys()) & printer_keys

        p0 = (_clean_diff_tokens(diff[0]) - {'reduce_infill_retraction'}) | proc_keys
        diff[0] = ';'.join(sorted(p0))
        for i in range(n_fil):
            fi = _clean_diff_tokens(diff[1 + i]) - printer_keys
            if i in touched_fil_keys:
                fi |= touched_fil_keys[i]
            diff[1 + i] = ';'.join(sorted(fi))
        diff[n_fil + 1] = ';'.join(sorted(_clean_diff_tokens(diff[n_fil + 1]) | prn_keys))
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


def verify_plate_gcode(gcode_text):
    """Verify Layer 1-4 support sync, Textured PEI Z-offset, temps, and zero aux fan in print body."""
    chunks = gcode_text.split('; CHANGE_LAYER')
    if len(chunks) < 5:
        raise RuntimeError(f'Unexpectedly short G-code ({len(chunks)} layer blocks)')
    start = chunks[0]
    pei_z = bool(re.search(r'^\s*G29\.1 Z0\.01\b', start, re.M))
    m190 = sorted(set(int(x) for x in re.findall(r'^\s*M190 S(\d+)', start, re.M)))
    m109 = sorted(set(int(x) for x in re.findall(r'^\s*M109 S(\d+)', start, re.M)))
    l1_m = re.search(r'; LAYER_HEIGHT: ([\d.]+)', chunks[1])
    l2_m = re.search(r'; LAYER_HEIGHT: ([\d.]+)', chunks[2])
    l1_lh = float(l1_m.group(1)) if l1_m else None
    l2_lh = float(l2_m.group(1)) if l2_m else None
    sup_l14 = [bool(re.search(r'; FEATURE: Support\b', chunks[i])) for i in range(1, 5)]
    body_aux = sorted(set(re.findall(r'^M106 P2 S(\d+)', '\n'.join(chunks[1:-1]), re.M)))

    issues = []
    if not pei_z:
        issues.append('missing G29.1 Z0.01 for Textured PEI')
    if 80 not in m190:
        issues.append(f'bed M190 {m190} missing 80 C')
    if not any(t >= 245 for t in m109):
        issues.append(f'nozzle M109 {m109} below 245 C')
    if l1_lh is None or abs(l1_lh - 0.24) > 0.01:
        issues.append(f'L1 layer height {l1_lh} != 0.24')
    if l2_lh is None or abs(l2_lh - 0.20) > 0.01:
        issues.append(f'L2 layer height {l2_lh} != 0.20')
    if not all(sup_l14):
        issues.append(f'L1-4 support missing: {sup_l14}')
    if body_aux:
        issues.append(f'aux fan M106 P2 active in body: {body_aux}')

    return dict(pei_z=pei_z, bed_m190=m190, nozzle_m109=m109, l1_lh=l1_lh, l2_lh=l2_lh,
                sup_l14=sup_l14, body_aux=body_aux, issues=issues)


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
        sliced_ok = r.returncode == 0 and local_3mf.exists()
        if not sliced_ok:
            raise RuntimeError(f'Bambu Studio slice failed for {name} (exit={r.returncode}): {r.stderr[-400:]}')

        shutil.copy2(local_3mf, out_3mf)

        res = dict(name=name, exit=r.returncode, sliced=True,
                   size_mm=[round(float(v), 1) for v in size], faces=nfaces, file=str(out_3mf))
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
                for pat, key in (
                    (r'^; total filament weight[^:\n]*:\s*([^\n;]+)', 'total filament weight'),
                    (r';\s*model printing time:\s*([^;\n]+)', 'model printing time'),
                    (r';\s*total estimated time:\s*([^;\n]+)', 'total estimated time'),
                ):
                    mt = re.search(pat, txt, re.M)
                    if mt:
                        res[key] = mt.group(1).strip()
                res['gcode_checks'] = verify_plate_gcode(txt)
        print(json.dumps(res), flush=True)
        if res.get('warnings'):
            raise RuntimeError(f'{name} sliced with warnings: {res["warnings"]}')
        if res.get('gcode_checks', {}).get('issues'):
            raise RuntimeError(f'{name} failed G-code verification: {res["gcode_checks"]["issues"]}')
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

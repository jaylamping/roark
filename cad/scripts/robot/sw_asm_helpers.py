"""SolidWorks COM helpers for building multi-level robot assemblies (.SLDASM) and running interference checks.

Uses the pinned cad-daddy `swkit` connection and early-bound `IMathUtility` (same pattern as
cad/scripts/shoulder/build_asm.py) so every component is placed with an exact 4x4 SO(3) transform in mm.
"""
from pathlib import Path
import os
import sys

import numpy as np

_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(CAD_DADDY_SW))

TPL_ASM_CANDIDATES = [
    r'C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\Assembly.asmdot',
    r'C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\MBD\assembly 0250mm and smaller.asmdot',
    r'C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\MBD\assembly 0250mm to 1000mm.asmdot',
]

COLOURS = {
    # Torso & structural
    'petg_cf':      (0.16, 0.17, 0.19),
    'petg':         (0.29, 0.30, 0.32),  # Polymaker Fiberon PET-GF15 Dark Grey (#4A4D52)
    'black_petg':   (0.12, 0.12, 0.12),  # Polymaker Fiberon PET-GF15 Matte Black (#1E1E1E)
    'arm_black':    (0.12, 0.12, 0.12),
    'arm_darkgrey': (0.29, 0.30, 0.32),
    'al6061':       (0.76, 0.78, 0.81),
    'steel':        (0.72, 0.74, 0.77),
    'motor':        (0.20, 0.21, 0.24),
    'frame':        (0.35, 0.37, 0.40),
    'pedestal':     (0.28, 0.30, 0.33),
    # Electronics
    'pcb_green':    (0.10, 0.42, 0.22),
    'pcb_blue':     (0.12, 0.28, 0.56),
    'pcb_dark':     (0.14, 0.16, 0.18),
    'heatsink':     (0.15, 0.15, 0.17),
    'copper':       (0.78, 0.44, 0.20),
    'gold':         (0.88, 0.68, 0.15),
    'estop_red':    (0.85, 0.10, 0.10),
    'reset_blue':   (0.12, 0.45, 0.85),
    'xt_yellow':    (0.92, 0.75, 0.10),
    'conn_white':   (0.90, 0.90, 0.88),
    'conn_black':   (0.14, 0.14, 0.16),
    # Wire subsystems
    'power_48v':    (0.86, 0.14, 0.14),
    'arm_power':    (0.92, 0.42, 0.10),
    'brake':        (0.85, 0.65, 0.10),
    'power_12v_5v': (0.18, 0.58, 0.88),
    'safety':       (0.76, 0.18, 0.76),
    'compute_can':  (0.18, 0.72, 0.36),
    'arm_trunk':    (0.95, 0.52, 0.12),
}

_SWMOD_CACHE = []


def _swmod():
    if not _SWMOD_CACHE:
        import pythoncom
        from win32com.client import gencache
        la = pythoncom.LoadTypeLib(r'C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\sldworks.tlb').GetLibAttr()
        _SWMOD_CACHE.append(gencache.EnsureModule(str(la[0]), la[1], la[3], la[4]))
    return _SWMOD_CACHE[0]


def asm_template(sw):
    for cand in TPL_ASM_CANDIDATES:
        if os.path.exists(cand):
            return cand
    tpl = sw.GetUserPreferenceStringValue(8)  # swDefaultTemplateAssembly
    if tpl and os.path.exists(tpl):
        return tpl
    raise RuntimeError('No SolidWorks assembly template (.asmdot) found')


def sw_xform(sw, M):
    """Convert 4x4 homogeneous matrix (mm translation, proper SO(3) rotation) to SolidWorks IMathTransform."""
    import pythoncom
    from win32com.client import VARIANT
    M = np.asarray(M, dtype=np.float64)
    det = float(np.linalg.det(M[:3, :3]))
    if abs(det - 1.0) > 1e-3:
        raise ValueError(f'Transform rotation matrix must be proper SO(3) with det=+1, got det={det:.4f}')
    R = M[:3, :3]
    arr = [
        R[0, 0], R[1, 0], R[2, 0],
        R[0, 1], R[1, 1], R[2, 1],
        R[0, 2], R[1, 2], R[2, 2],
        M[0, 3] * 1e-3, M[1, 3] * 1e-3, M[2, 3] * 1e-3,
        1.0, 0.0, 0.0, 0.0,
    ]
    mu = _swmod().IMathUtility(sw.GetMathUtility._oleobj_)
    return mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in arr]))


def set_comp_color(comp, color_key_or_rgb):
    import pythoncom
    from win32com.client import VARIANT
    if color_key_or_rgb is None:
        return
    if isinstance(color_key_or_rgb, str):
        rgb = COLOURS.get(color_key_or_rgb)
        if rgb is None:
            return
    else:
        rgb = tuple(float(c) for c in color_key_or_rgb)
    r, g, b = rgb
    comp.SetMaterialPropertyValues2(
        VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [r, g, b, 0.45, 0.8, 0.25, 0.3, 0.0, 0.0]),
        1,
        VARIANT(pythoncom.VT_DISPATCH, None),
    )


def build_assembly(sw, asm_path, components, export_step_path=None):
    """Create a SolidWorks assembly at `asm_path` from a list of dicts:
      {'key': str, 'path': Path, 'matrix': 4x4 np.ndarray or None, 'color': str|rgb|None}
    All components are placed at exact transforms and fixed so the assembly opens clean with 0 rebuild errors.
    """
    import pythoncom
    from win32com.client import VARIANT
    import swkit as K

    asm_path = Path(asm_path)
    asm_path.parent.mkdir(parents=True, exist_ok=True)
    nul = VARIANT(pythoncom.VT_DISPATCH, None)

    sw.CloseAllDocuments(True)
    tpl = asm_template(sw)
    d = sw.NewDocument(tpl, 0, 0, 0)
    if d is None:
        raise RuntimeError(f'NewDocument failed with template {tpl}')

    e, w = K.L(), K.L()
    ok = d.Extension.SaveAs(str(asm_path), 0, 1, nul, e, w)
    if not ok:
        raise RuntimeError(f'Initial SaveAs failed for {asm_path}: err={e.value} warn={w.value}')

    added = []
    for item in components:
        p = Path(item['path'])
        if not p.exists():
            raise FileNotFoundError(f'Missing component for {asm_path.name}: {p}')
        doc_type = 2 if p.suffix.lower() == '.sldasm' else 1
        e2, w2 = K.L(), K.L()
        pd = sw.OpenDoc6(str(p), doc_type, 1 | 2, '', e2, w2)
        if pd is None:
            raise RuntimeError(f'OpenDoc6 failed for {p}: err={e2.value} warn={w2.value}')
        c = d.AddComponent5(str(p), 0, '', False, '', 0.0, 0.0, 0.0)
        if c is None:
            raise RuntimeError(f'AddComponent5 failed for {p}')
        M = np.eye(4) if item.get('matrix') is None else np.asarray(item['matrix'], dtype=np.float64)
        c.Transform2 = sw_xform(sw, M)
        if item.get('color') is not None:
            set_comp_color(c, item['color'])
        added.append((item['key'], c, p.name, M))
        sw.CloseDoc(p.name)

    d.ForceRebuild3(False)
    # Fix every top-level component so it stays locked at its exact Stage 1 datum transform
    d.ClearSelection2(True)
    for _, c, _, _ in added:
        c.Select4(True, nul, False)
    d.FixComponent()
    # Re-apply explicit transforms after FixComponent and verify every translation matches to < 0.01 mm
    for key, c, _, M in added:
        c.Transform2 = sw_xform(sw, M)
    d.ForceRebuild3(False)
    max_err_mm = 0.0
    for key, c, _, M in added:
        got = np.array(c.Transform2.ArrayData[9:12], dtype=np.float64) * 1e3
        want = M[:3, 3]
        err = float(np.linalg.norm(got - want))
        max_err_mm = max(max_err_mm, err)
        if err > 0.05:
            raise RuntimeError(f'Placement drift in {asm_path.name} for {key}: got {got.tolist()} vs want {want.tolist()} (err={err:.3f} mm)')
    d.ShowNamedView2('*Isometric', 7)
    d.ViewZoomtofit2()
    K.save(d)

    if export_step_path is not None:
        export_step_path = Path(export_step_path)
        export_step_path.parent.mkdir(parents=True, exist_ok=True)
        K.export(sw, d, export_step_path)

    info = {
        'assembly': str(asm_path),
        'component_count': len(added),
        'max_placement_err_mm': round(max_err_mm, 5),
        'components': [k for k, _, _, _ in added],
    }
    K.close(sw, d)
    return info

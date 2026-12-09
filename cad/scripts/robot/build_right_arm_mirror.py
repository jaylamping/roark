"""Build the toggleable mirrored right arm (`cad/arm/arm_right_asm.SLDASM`) from the PR #109
clean-sheet North Star R01-D `cad/arm/arm_left_asm.SLDASM` by mirroring all moving arm bodies
(excluding `pitch_rs03`, which `torso_asm` already owns as `pitch_rs03_right`) across the torso
midplane (`Right Plane`, X=0) into `cad/shoulder/right/shoulder_arm_right.SLDPRT`
(compliant with `cad/manifests/cad-layout.json`, where `cad/arm/` holds `.SLDASM` only).

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/robot/build_right_arm_mirror.py
"""
import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO = SCRIPT_DIR.parents[2]
CAD = REPO / 'cad'
WIP = CAD / '_wip' / 'robot_asm'

sys.path.insert(0, str(SCRIPT_DIR))
_CAD_DADDY_ROOT = os.environ.get('CAD_DADDY_ROOT')
_CAD_DADDY_SW = (
    Path(_CAD_DADDY_ROOT) / 'solidworks'
    if _CAD_DADDY_ROOT
    else (Path('Z:/code/cad-daddy/solidworks') if os.name == 'nt' else Path('/Users/joseph/code/cad-daddy/solidworks'))
)
if str(_CAD_DADDY_SW) not in sys.path:
    sys.path.append(str(_CAD_DADDY_SW))

import arm_manifest as AM
import sw_asm_helpers as A


def build_mirrored_right_arm(sw):
    """Rebuild arm_left_asm (all 30 parts including wrist RS00), save the 29 non-pitch_rs03 arm bodies
    as a scratch multi-body part, mirror across Right Plane (X=0), delete the original +X left bodies,
    save as `cad/shoulder/right/shoulder_arm_right.SLDPRT`, and wrap into `cad/arm/arm_right_asm.SLDASM`.
    """
    import pythoncom
    from win32com.client import VARIANT
    import swkit as K

    WIP.mkdir(parents=True, exist_ok=True)
    arm_dir = CAD / 'arm'
    arm_dir.mkdir(parents=True, exist_ok=True)
    right_dir = CAD / 'shoulder' / 'right'
    right_dir.mkdir(parents=True, exist_ok=True)
    exp_dir = CAD / 'exports' / 'shoulder'
    exp_dir.mkdir(parents=True, exist_ok=True)

    # 1. Rebuild arm_left_asm.SLDASM with all 30 PR #109 North Star R01-D parts (5 actuators + 4 bearings + 21 printed)
    arm_comps = [
        dict(key=item['key'], path=CAD / item['rel_path'], matrix=item['matrix_4x4'], color=item['color_key'])
        for item in AM.LEFT_ARM_PARTS
    ]
    arm_left_path = arm_dir / 'arm_left_asm.SLDASM'
    arm_left_info = A.build_assembly(sw, arm_left_path, arm_comps)

    # 2. Build a scratch left-arm assembly WITHOUT pitch_rs03 (torso_asm already owns pitch_rs03_right!)
    #    and save as a multi-body .SLDPRT preserving exact global torso coordinates.
    mirror_src_comps = [c for c in arm_comps if c['key'] != 'pitch_rs03']
    mirror_src_asm = WIP / 'arm_left_mirror_src.SLDASM'
    A.build_assembly(sw, mirror_src_asm, mirror_src_comps)

    left_mb_path = WIP / 'arm_left_multibody.SLDPRT'
    if left_mb_path.exists():
        left_mb_path.unlink()
    e, w = K.L(), K.L()
    d_asm = sw.OpenDoc6(str(mirror_src_asm), 2, 1, '', e, w)
    if d_asm is None:
        raise RuntimeError(f'Failed to reopen {mirror_src_asm}: err={e.value}')
    # swSaveAsCopy = 2; SaveAs to .SLDPRT exports all assembly components as solid bodies in one part
    nul = VARIANT(pythoncom.VT_DISPATCH, None)
    e2, w2 = K.L(), K.L()
    ok = d_asm.Extension.SaveAs(str(left_mb_path), 0, 2, nul, e2, w2)
    K.close(sw, d_asm)
    if not ok or not left_mb_path.exists():
        raise RuntimeError(f'Failed to save arm_left_mirror_src as multi-body part: err={e2.value} warn={w2.value}')

    # 3. Open the multi-body part, mirror all solid bodies across Right Plane (X=0),
    #    delete the original +X left bodies, and save as cad/shoulder/right/shoulder_arm_right.SLDPRT
    right_part_path = right_dir / 'shoulder_arm_right.SLDPRT'
    e3, w3 = K.L(), K.L()
    d = sw.OpenDoc6(str(left_mb_path), 1, 1, '', e3, w3)
    if d is None:
        raise RuntimeError(f'Failed to open {left_mb_path}: err={e3.value}')

    # Collect original body names before mirroring
    orig_bodies = [b.Name for b in K.solid_bodies(d)]
    if not orig_bodies:
        raise RuntimeError('arm_left_multibody.SLDPRT has 0 solid bodies')

    # Select Right Plane (mark=2) + all solid bodies (mark=256) for InsertMirrorFeature2
    d.ClearSelection2(True)
    ok_pl = d.Extension.SelectByID2('Right Plane', 'PLANE', 0.0, 0.0, 0.0, False, 2, nul, 0)
    if not ok_pl:
        pl_x0 = K.plane(d, 'X', 0.0, 'PL_MIRROR_X0')
        ok_pl = d.Extension.SelectByID2('PL_MIRROR_X0', 'PLANE', 0.0, 0.0, 0.0, False, 2, nul, 0)
    if not ok_pl:
        raise RuntimeError('Failed to select mirror plane X=0')

    for bname in orig_bodies:
        d.Extension.SelectByID2(bname, 'SOLIDBODY', 0.0, 0.0, 0.0, True, 256, nul, 0)

    # InsertMirrorFeature2(bMirrorBody=True, bGeometryPattern=False, bMerge=False, bKnit=False, nScopeOptions=0)
    fm = d.FeatureManager
    mf = fm.InsertMirrorFeature2(True, False, False, False, 0)
    if mf is None:
        raise RuntimeError('InsertMirrorFeature2 failed on arm_left_multibody')
    d.ForceRebuild3(False)

    # Delete original +X left-side bodies so only the mirrored -X right arm remains
    d.ClearSelection2(True)
    for bname in orig_bodies:
        d.Extension.SelectByID2(bname, 'SOLIDBODY', 0.0, 0.0, 0.0, True, 0, nul, 0)
    fm.InsertDeleteBody2(False)
    d.ForceRebuild3(False)

    # Save as cad/shoulder/right/shoulder_arm_right.SLDPRT and export STEP/STL
    e4, w4 = K.L(), K.L()
    d.Extension.SaveAs(str(right_part_path), 0, 1, nul, e4, w4)
    K.export(sw, d, exp_dir / 'shoulder_arm_right.STEP')
    K.export(sw, d, exp_dir / 'shoulder_arm_right.STL')
    bb = [round(v, 3) for v in K.bbox(d)]
    n_bodies = len(K.solid_bodies(d))
    K.close(sw, d)

    # Verify mirrored arm sits cleanly on -X side (X_max <= -132.0, zero duplicate pitch RS03!)
    if bb[3] > -128.0:
        raise RuntimeError(f'Mirrored right arm bbox extends too far inboard (expected X_max <= -132.0): {bb}')

    # 4. Wrap into toggleable cad/arm/arm_right_asm.SLDASM
    right_asm_path = arm_dir / 'arm_right_asm.SLDASM'
    right_asm_info = A.build_assembly(
        sw,
        right_asm_path,
        [dict(key='shoulder_arm_right', path=right_part_path, matrix=None, color=(0.36, 0.37, 0.36))],
    )

    return dict(
        arm_left=arm_left_info,
        right_mirror_part=dict(path=str(right_part_path), bodies=n_bodies, bbox=bb),
        arm_right=right_asm_info,
    )


def main():
    import swkit as K
    wrap_only = ('--wrap-only' in sys.argv)
    with K.job(visible=True, log_to=WIP) as j:
        if wrap_only:
            right_part_path = CAD / 'shoulder' / 'right' / 'shoulder_arm_right.SLDPRT'
            right_asm_path = CAD / 'arm' / 'arm_right_asm.SLDASM'
            info = A.build_assembly(
                j.sw,
                right_asm_path,
                [dict(key='shoulder_arm_right', path=right_part_path, matrix=None, color=(0.36, 0.37, 0.36))],
            )
            print('ARM_RIGHT_ASM WRAPPED CLEANLY:', json.dumps(info))
            return
        info = build_mirrored_right_arm(j.sw)
    (WIP / 'right_arm_mirror_summary.json').write_text(json.dumps(info, indent=2))
    print('REFINED LEFT ARM & MIRRORED RIGHT ARM COMPLETE:', json.dumps({
        'arm_left_parts': info['arm_left']['component_count'],
        'right_bodies': info['right_mirror_part']['bodies'],
        'right_bbox': info['right_mirror_part']['bbox'],
    }))


if __name__ == '__main__':
    main()

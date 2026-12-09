"""Master Stage 1 full-robot SolidWorks assembly builder.

Assembles:
  1. cad/torso/torso_asm.SLDASM           (North Star v10.1 torso structure + right pitch RS03)
  2. cad/arm/arm_left_asm.SLDASM          (30-part PR #109 North Star left arm aligned at Stage 1 datums)
  3. cad/electronics/electronics_asm.SLDASM (14 detailed boards/connectors + 6 color-coded 3D harness bundles)
  4. cad/robot.SLDASM                     (root Stage 1 robot assembly combining all subassemblies)

Optional flags:
  --no-step      Skip exporting combined robot_stage1_combined.STEP
  --rebuild-all  Force rebuilding torso_asm and arm_left_asm even if already present

Run on joey-vm via cad-daddy:
  cad job submit --script cad/scripts/robot/build_robot.py
"""
import argparse
import json
import os
import shutil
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


TORSO_PARTS = [
    ('torso_upper_core',          CAD / 'torso' / 'torso_upper_core.SLDPRT',      None,                   'petg_cf'),
    ('torso_jetson_tray',         CAD / 'torso' / 'torso_jetson_tray.SLDPRT',     None,                   'petg_cf'),
    ('torso_pi_tray',             CAD / 'torso' / 'torso_pi_tray.SLDPRT',         None,                   'petg_cf'),
    ('torso_lower_truss',         CAD / 'torso' / 'torso_lower_truss.SLDPRT',     None,                   'petg_cf'),
    ('torso_pitch_cup_left',      CAD / 'torso' / 'torso_pitch_cup_left.SLDPRT',  None,                   'black_petg'),
    ('torso_pitch_cup_right',     CAD / 'torso' / 'torso_pitch_cup_right.SLDPRT', None,                   'black_petg'),
    ('torso_rotor_spacer',        CAD / 'torso' / 'torso_rotor_spacer.SLDPRT',    None,                   'al6061'),
    ('torso_rotor_spacer_right',  CAD / 'torso' / 'torso_rotor_spacer.SLDPRT',    AM.RIGHT_ROTOR_SPACER,  'al6061'),
    ('torso_hs50_plate',          CAD / 'torso' / 'torso_hs50_plate.SLDPRT',      None,                   'al6061'),
    ('torso_bench_pedestal',      CAD / 'torso' / 'torso_bench_pedestal.SLDPRT',  None,                   'pedestal'),
    ('torso_b5_adapter',          CAD / 'torso' / 'torso_b5_adapter.SLDPRT',      None,                   'petg_cf'),
    ('torso_imu_adapter',         CAD / 'torso' / 'torso_imu_adapter.SLDPRT',     None,                   'petg_cf'),
    ('pitch_rs03_right',          CAD / AM.RS03,                                  AM.RIGHT_PITCH_MOTOR,   'motor'),
]

ELECTRONICS_PARTS = [
    ('electronics_power_board',          CAD / 'electronics' / 'electronics_power_board.SLDPRT',          None, 'pcb_green'),
    ('electronics_buck12',               CAD / 'electronics' / 'electronics_buck12.SLDPRT',               None, 'pcb_blue'),
    ('electronics_pi5_nvme',             CAD / 'electronics' / 'electronics_pi5_nvme.SLDPRT',             None, 'pcb_green'),
    ('electronics_jetson_orin_nano',     CAD / 'electronics' / 'electronics_jetson_orin_nano.SLDPRT',     None, 'pcb_dark'),
    ('electronics_usb_can_stack',        CAD / 'electronics' / 'electronics_usb_can_stack.SLDPRT',        None, 'conn_black'),
    ('electronics_pi_buck5v',            CAD / 'electronics' / 'electronics_pi_buck5v.SLDPRT',            None, 'pcb_blue'),
    ('electronics_estop_reset',          CAD / 'electronics' / 'electronics_estop_reset.SLDPRT',          None, 'estop_red'),
    ('electronics_bno085_imu',           CAD / 'electronics' / 'electronics_bno085_imu.SLDPRT',           None, 'pcb_blue'),
    ('electronics_roof_fans',            CAD / 'electronics' / 'electronics_roof_fans.SLDPRT',            None, 'conn_black'),
    ('electronics_hs50_brakes',          CAD / 'electronics' / 'electronics_hs50_brakes.SLDPRT',          None, 'gold'),
    ('electronics_xt90s_inlet',          CAD / 'electronics' / 'electronics_xt90s_inlet.SLDPRT',          None, 'xt_yellow'),
    ('electronics_understep_left',       CAD / 'electronics' / 'electronics_understep_left.SLDPRT',       None, 'xt_yellow'),
    ('electronics_understep_right',      CAD / 'electronics' / 'electronics_understep_right.SLDPRT',      None, 'xt_yellow'),
    ('electronics_waist_fuse',           CAD / 'electronics' / 'electronics_waist_fuse.SLDPRT',           None, 'xt_yellow'),
    # 6 color-coded 3D routed harness subsystem bundles
    ('electronics_harness_power48v',     CAD / 'electronics' / 'electronics_harness_power48v.SLDPRT',     None, 'power_48v'),
    ('electronics_harness_arm_power',    CAD / 'electronics' / 'electronics_harness_arm_power.SLDPRT',    None, 'arm_power'),
    ('electronics_harness_brake',        CAD / 'electronics' / 'electronics_harness_brake.SLDPRT',        None, 'brake'),
    ('electronics_harness_power12v',     CAD / 'electronics' / 'electronics_harness_power12v.SLDPRT',     None, 'power_12v_5v'),
    ('electronics_harness_safety',       CAD / 'electronics' / 'electronics_harness_safety.SLDPRT',       None, 'safety'),
    ('electronics_harness_compute_can',  CAD / 'electronics' / 'electronics_harness_compute_can.SLDPRT',  None, 'compute_can'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-step', action='store_true', help='Skip exporting combined robot_stage1_combined.STEP')
    ap.add_argument('--rebuild-all', action='store_true', help='Force rebuilding torso_asm and arm_left_asm even if present')
    ap.add_argument('--allow-partial', action='store_true', help='Allow omitting missing arm_right_asm or shell_asm instead of failing')
    args = ap.parse_args()

    WIP.mkdir(parents=True, exist_ok=True)
    import swkit as K

    with K.job(visible=True, log_to=WIP) as j:
        sw = j.sw
        summary = {}

        torso_asm_p = CAD / 'torso' / 'torso_asm.SLDASM'
        arm_asm_p = CAD / 'arm' / 'arm_left_asm.SLDASM'
        if args.rebuild_all or not torso_asm_p.exists():
            torso_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in TORSO_PARTS]
            summary['torso'] = A.build_assembly(sw, torso_asm_p, torso_comps)
        if args.rebuild_all or not arm_asm_p.exists():
            arm_comps = [
                dict(key=item['key'], path=CAD / item['rel_path'], matrix=item['matrix_4x4'], color=item['color_key'])
                for item in AM.LEFT_ARM_PARTS
            ]
            summary['arm_left'] = A.build_assembly(sw, arm_asm_p, arm_comps)

        elec_comps = [dict(key=k, path=p, matrix=M, color=col) for k, p, M, col in ELECTRONICS_PARTS]
        summary['electronics'] = A.build_assembly(sw, CAD / 'electronics' / 'electronics_asm.SLDASM', elec_comps)

        robot_comps = [
            dict(key='torso_asm',       path=torso_asm_p,                                    matrix=None, color=None),
            dict(key='arm_left_asm',    path=arm_asm_p,                                      matrix=None, color=None),
        ]
        arm_right_p = CAD / 'arm' / 'arm_right_asm.SLDASM'
        if arm_right_p.exists():
            robot_comps.append(dict(key='arm_right_asm', path=arm_right_p, matrix=None, color=None))
        elif not args.allow_partial:
            raise FileNotFoundError(f'Missing required subassembly (run build_right_arm_mirror.py or pass --allow-partial): {arm_right_p}')
        robot_comps.append(dict(key='electronics_asm', path=CAD / 'electronics' / 'electronics_asm.SLDASM', matrix=None, color=None))
        shell_asm_p = CAD / 'shell' / 'shell_asm.SLDASM'
        if shell_asm_p.exists():
            robot_comps.append(dict(key='shell_asm', path=shell_asm_p, matrix=None, color=None))
        elif not args.allow_partial:
            raise FileNotFoundError(f'Missing required subassembly (run build_shell_cad.py or pass --allow-partial): {shell_asm_p}')
        step_out = None if args.no_step else (WIP / 'robot_stage1_combined.STEP')
        summary['robot'] = A.build_assembly(sw, CAD / 'robot.SLDASM', robot_comps, export_step_path=step_out)

    if step_out and step_out.exists():
        size_mb = step_out.stat().st_size / (1024.0 * 1024.0)
        summary['combined_step'] = dict(path=str(step_out), size_mb=round(size_mb, 2))

    (WIP / 'robot_asm_summary.json').write_text(json.dumps(summary, indent=2))
    print('FULL ROBOT ASSEMBLY COMPLETE:', json.dumps({k: v.get('component_count', v) for k, v in summary.items()}))


if __name__ == '__main__':
    main()

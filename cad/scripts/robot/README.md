# Full-Robot SolidWorks Assembly Pipeline (`cad/scripts/robot/`)

Builds and verifies the single top-level Stage 1 North Star v10 robot assembly (`cad/robot.SLDASM`) combining all 5 subassemblies:
1. `cad/torso/torso_asm.SLDASM` (10 parts: rigid v10 torso structure, `torso_b5_adapter`, L/R `torso_rotor_spacer`, right pitch `RS03`)
2. `cad/arm/arm_left_asm.SLDASM` (30 parts: PR #109 North Star R01-D left arm — 21 printed + all 5 RobStride actuators incl. `wrist_rs00` + 4 bearings)
3. `cad/arm/arm_right_asm.SLDASM` (clean mirrored right arm `cad/shoulder/right/shoulder_arm_right.SLDPRT`, excluding duplicate `pitch_rs03`)
4. `cad/electronics/electronics_asm.SLDASM` (20 parts: 14 boards/switches/fuses/connectors + 6 color-coded 3D swept wire harness subsystems, 30 routes)
5. `cad/shell/shell_asm.SLDASM` (10 single-body P2S-printable North Star v10 cosmetic panels including 2-piece split bolted shoulder collars)

## Rebuild Pipeline (on `joey-vm` via `cad-daddy`)

```bash
# 1. Rebuild torso skeleton parts (do not overwrite already-printed torso_lower_truss)
cad job submit --script cad/scripts/torso/build_frame.py

# 2. Rebuild 10-panel outer cosmetic shell + shell_asm.SLDASM
cad job submit --script cad/scripts/robot/build_shell_cad.py

# 3. Rebuild electronics & 30-route 3D wire harnesses
cad job submit --script cad/scripts/robot/build_electronics_cad.py
cad job submit --script cad/scripts/robot/build_harness_cad.py

# 4. Rebuild 30-part arm_left_asm + mirrored right arm
cad job submit --script cad/scripts/robot/build_right_arm_mirror.py

# 5. Rebuild torso_asm, electronics_asm, and master cad/robot.SLDASM
cad job submit --script cad/scripts/robot/build_robot.py --rebuild-all --no-step
```

## Verification (local macOS, no SolidWorks needed)

```bash
python3 cad/scripts/torso/dims.py
python3 cad/scripts/robot/harness_spec.py
/Users/joseph/code/cad-daddy/.venv/bin/python cad/scripts/robot/arm_manifest.py
/Users/joseph/code/cad-daddy/.venv/bin/python cad/scripts/robot/audit_all_collisions.py
python3 tools/cad/check_cad_layout.py --repo
```

## Depth Seams & Cut Hints

- **3D harness subsystem grouping:** 6 color-coded `.SLDPRT` files in `cad/electronics/electronics_harness_*.SLDPRT`. To hide wiring in SolidWorks, suppress those 6 parts inside `electronics_asm.SLDASM`.
- **Optional combined STEP export:** `build_robot.py` writes `cad/_wip/robot_asm/robot_stage1_combined.STEP` in scratch when run without `--no-step` (not tracked in git LFS to keep branch pushes well below the `300 MB` LFS budget).

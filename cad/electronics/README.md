# Stage 1 Torso Electronics & 3D Wire Harness CAD

True-to-mm SolidWorks models (`.SLDPRT`) and subassembly (`electronics_asm.SLDASM`) for all Stage 1 torso electronics, connectors, and 3D routed wire bundles in the global torso coordinate frame (mm, `+X` left, `+Y` up, `+Z` forward).

## Boards, Sensors, Switches & Connectors (14 parts)

| File | Description | Source of Truth |
|---|---|---|
| `electronics_power_board.SLDPRT` | Power Board rev B5 (`100 × 170 × 1.6 mm`, `Y=171..341, Z=63.0..64.6` seated flush on `8.0 mm` `torso_b5_adapter` w/ `3.5 mm` THT standoffs, exact 6 KiCad M3 holes `(±46, 175/266/337)`), Option D 10-fin heatsink (`Z=26.5..63.0`), Mini-Fit Jr `J3/J25` (`Z_max=86.6`), Micro-Fit 3.0 `J24` (`Z_max=80.6`), JST GH-8 `J20/J21`, 8 AWG `J1` & 16 AWG `J8–J13` pads | `dims.py`, `HARNESS_INTERFACE.md`, `harness_exits.csv` |
| `electronics_buck12.SLDPRT` | 12 V buck & distribution board (`60 × 85 × 20 mm`, `X=-49..11, Y=200..285, Z=-54.5..-34.5`) with Micro-Fit 3.0 `J1–J4` | `dims.py`, `HARNESS_INTERFACE.md` |
| `electronics_pi5_nvme.SLDPRT` | Raspberry Pi 5 (`4× Ø2.75 mm` `58 × 49 mm` mounting holes) + Active Cooler + official M.2 HAT+ NVMe + 40-pin GPIO + USB-A/Eth + USB-C seated on modular `torso_pi_tray` (`Y=365.6..399.6`) | `dims.py` |
| `electronics_jetson_orin_nano.SLDPRT` | Jetson Orin Nano 8 GB Dev Kit w/ `4.9 mm` factory black plastic base (`103 × 90.5 × 49.9 mm`, `92 × 58 mm` M2.5 pattern, front `+Z` I/O, `Y=416.1..466.0` on modular `torso_jetson_tray`) | `dims.py` |
| `electronics_usb_can_stack.SLDPRT` | 2× isolated USB-CAN adapters stacked on raised `torso_pi_tray` `+X` cradle wing (`X=58..73, Y=371..397, Z=-24..+24`, `+23.0 mm` open straight USB-A plug room from Pi 5) | `dims.py`, `HARNESS_INTERFACE.md` |
| `electronics_pi_buck5v.SLDPRT` | 12 V → 5 V 6 A Pi buck converter (`45 × 30 × 18 mm`, `X=20..50, Y=200..245, Z=-54..-36`) | `HARNESS_INTERFACE.md` |
| `electronics_estop_reset.SLDPRT` | Front bench-pedestal HB2-BS545 22 mm E-stop (`(-20, 22, +60)`, `Ø40` mushroom, `39×29×48` contact block) + 16 mm Reset button (`(+22, 22, +60)`) + `Y = 115` **6-pin (`2×3`) Molex Micro-Fit 3.0** torso-to-pedestal quick-disconnect (`11.8×26×9.9 mm`, `X=-5.9..+5.9, Y=96..122, Z=-12..-2.1`) | `dims.py` |
| `electronics_bno085_imu.SLDPRT` | 2-hole Teyleten GY-BNO085 IMU breakout (`25.4 × 15.2 × 5 mm`, `19.3 mm` C-C M2.5 at `X=0, Z=41.5, Y=497.6..502.6` seated on `torso_imu_adapter`, `+7.95 mm` clear of yoke) | `dims.py` |
| `electronics_roof_fans.SLDPRT` | 2× `40 × 40 × 10 mm` 12 V roof exhaust fans (`X=±56, Z=14, Y=495..505`, top-down `RX-M3` mounts) | `dims.py` |
| `electronics_hs50_brakes.SLDPRT` | 2× Arcol HS50 20 Ω brake resistors + 2× Airpax 67L120 TO-220 thermostats (`X=±21, Y=392.5..468.25, Z=-88.8..-74`) | `dims.py` |
| `electronics_xt90s_inlet.SLDPRT` | Rear 48 V bench PSU `XT90S` panel-mount inlet + mated plug (`Y=151..167, Z=-84..-45`) | `dims.py`, `HARNESS_INTERFACE.md` |
| `electronics_understep_left.SLDPRT` | Left under-step inline 58 V MINI 20 A fuse holder (`40×20×15`) + mated `XT30(2+2)` quick-disconnect (`X=77..92`) | `HARNESS_INTERFACE.md` |
| `electronics_understep_right.SLDPRT` | Right under-step inline 58 V MINI 20 A fuse holder (`40×20×15`) + mated `XT30(2+2)` quick-disconnect (`X=-92..-77`) | `HARNESS_INTERFACE.md` |
| `electronics_waist_fuse.SLDPRT` | `W5` waist reserve inline 58 V MINI 20 A fuse holder (`X=35..50, Y=172..212, Z=-4..+16`) + capped `XT30` reserve connector (`Y=148..168`) | `HARNESS_INTERFACE.md` |

## 3D Routed Wire Harness Bundles (6 subsystem parts, 30 swept wire bundles)

All 18 fitted Stage 1 circuits from `hardware/power-board/layout/harness_wires.csv` plus 12 loop-return, fuse-link, quick-disconnect, USB-CAN host, and L/R moving arm umbilical runs (`W3_LINK`, `W4_LINK`, `W5_LINK`, `W_L_ARM_S0`, `W_R_ARM_S0`, `W_PI_5V`, `W18_PED`, `W18_RET`, `W18_RST`, `W_USB_CAN_L`, `W_USB_CAN_R`, `W_IMU`) are modeled as single-centerline circular-profile 3D bundles (`bundle_od_mm`, `1.30×` spline bend-radius compensation) verified for **true inner-surface bend radius** (`R_centerline - bundle_od/2 >= 3 × wire_OD`, or `>= 15 mm` for 8 AWG), `W11` I2C trunk length (`253.4 mm ≤ 300 mm`), and **`0` clashes across all 16 full-robot collision audit categories** (including `harness ↔ left/right arm` and non-port `electronics ↔ harness`):

- `electronics_harness_power48v.SLDPRT` (red): `W1`, `W2` (paired 8 AWG pack bus), `W5` (waist 16 AWG to inline fuse), `W5_LINK` (fuse → capped XT30)
- `electronics_harness_arm_power.SLDPRT` (orange): `W3`, `W4` (16 AWG L/R arm pigtails, `bundle_od = 6.0 mm`), `W3_LINK`, `W4_LINK` (fuse → XT30 links), `W_L_ARM_S0`, `W_R_ARM_S0` (L/R moving arm umbilicals routed coaxially through the rear umbilical tunnels at `Z = -60.2`, exiting cleanly past the split pitch-collar bezel lip, and sweeping directly into the PR #109 `shoulder_roll_drum` `10×14 mm` cable port at `(±160, 458, -19.5)`)
- `electronics_harness_brake.SLDPRT` (gold): `W9`, `W10` (18 AWG brake pairs, `bundle_od = 4.6 mm`, separated by `3.40 mm` at `J3/J25` plugs and `6.72 mm` above `Y = 355`, climbing strictly in front of `torso_jetson_tray`, and wrapping outboard around `HS50_TABS`)
- `electronics_harness_power12v.SLDPRT` (blue): `W11` (12×18 AWG buck12 trunk routed outboard of the `-X` truss column, `253.4 mm ≤ 300 mm` I2C max, `bundle_od = 7.8 mm`, `0` intersections), `W12` (Jetson 12 V), `W13` (Pi 5 V buck in), `W_PI_5V` (Pi 5 USB-C), `W14` (fans 12 V trunk climbing behind the open roof rear flank), `W21` (roof fan branch)
- `electronics_harness_safety.SLDPRT` (magenta): closed NC safety loop `W18` (`J20 → Y=115 6-pin QD`) → `W18_PED` (`QD → E-stop`) → `W19` (`QD → THERM_L`) → `W20` (`THERM_L → THERM_R`) → `W18_RET` (`THERM_R → J20`), plus `W18_RST` (`QD → Reset`)
- `electronics_harness_compute_can.SLDPRT` (green): `W17` (Pi link GH-8 clear of `Buck12`), `W22`, `W23` (L/R arm 28 AWG CAN pairs), `W_USB_CAN_L`, `W_USB_CAN_R` (Pi 5 USB-A straight `+15 mm` plug exit → raised USB-CAN stack on `torso_pi_tray`), `W_IMU` (BNO085 I2C through `Ø26` `NECK_BOSS` bore)

Total routed wire length (`harness_spec.py`): **`7,178 mm`** across **59 ports**.

## Rebuild

```bash
cad job submit --script cad/scripts/robot/build_electronics_cad.py
cad job submit --script cad/scripts/robot/build_harness_cad.py
cad job submit --script cad/scripts/robot/build_robot.py -- --no-step
```

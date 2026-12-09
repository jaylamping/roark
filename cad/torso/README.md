# Stage 1 Torso CAD (`cad/torso/`)

North Star v10.1 Stage 1 torso structural parts and subassembly (`torso_asm.SLDASM`), built from `cad/scripts/torso/build_frame.py` and `cad/scripts/torso/dims.py` in the global torso frame (`+X` left, `+Y` up, `+Z` forward, mm).

## Parts (`torso_asm.SLDASM`: 13 components)

- `torso_upper_core.SLDPRT` — Rigid single-piece PET-GF15 upper chest core (`216.0 × 149.4 × 160.0 mm`, zero horizontal CF cross-tubes; FEA `SF ≥ 5.35` body / `6.98` cup under `2 × 60 N·m` stall), flat `ROOF_DECK` (`Z = -58..+58`), recessed `HS50_TABS`, coaxial L/R rear umbilical tunnels, and locked-print insert pilots (`Ø4.0` M3, `Ø5.6` M4, compatible with the standardized double-chevron brass insert kit `M3 d1 = 5.0` / `M4 d1 = 6.0`).
- `torso_jetson_tray.SLDPRT` — Removable slide-out Jetson Orin Nano compute tray (`144.4 × 10.0 × 153.0 mm`, `92 × 58 mm` pattern, `4× Ø3.20 × 6.0 mm` blind `M2.5 × L4` brass insert pilots).
- `torso_pi_tray.SLDPRT` — Removable Pi 5 + raised `+X` USB-CAN cradle tray (`127.5 × 11.4 × 79.0 mm`, `4× Ø3.20 mm` `M2.5 × L4` pilots, `23.0 mm` straight USB-A plug clearance).
- `torso_imu_adapter.SLDPRT` — Flat roof GY-BNO085 adapter plate (`54.0 × 2.6 × 14.0 mm`, `2× Ø3.40 mm` M3 thru at `(±22.0, 41.5)` + `2× Ø3.20 mm` `M2.5 × L2.5` pilots at `19.3 mm` C-to-C).
- `torso_lower_truss.SLDPRT` — Already-printed Rev 4 lower power spine truss (`150.0 × 242.6 × 160.0 mm`, B5 + buck12 carriers, rear `XT90S` inlet; first committed here from the unchanged builder matching the printed part; drill the 4 top corner M5 bores to `Ø6.3 mm` / `1/4"` for `M5 × L10` brass inserts on the bench; `8× Ø4.30 mm` shell-mount bores accept `M3 × L6` `d1 = 5.0 / d2 = 4.2` inserts).
- `torso_b5_adapter.SLDPRT` — `8.0 mm` PET-GF15 Power Board rev B5 mounting adapter (`102.0 × 172.0 × 8.0 mm`, `Z = 55..63`, rear-bolted to printed truss rails, `6× Ø8.2 × 3.5 mm` raised THT standoffs with `Ø4.20 mm` `M3 × L6` pilots matching exact KiCad `power_board_revb.kicad_pcb` holes).
- `torso_pitch_cup_left.SLDPRT` / `torso_pitch_cup_right.SLDPRT` — Keyed scalloped 7-rib pitch motor cups (`2.90 mm` stator flange for flush wafer-head **`M4 × 10` screws with head height `≤ 1.10 mm`**, giving `7.10 mm` thread engagement into the `7.92 mm` RS03 stator thread and `1.00 mm` nom / `0.40 mm` worst-case stall drum gap; `r = 55.8 mm` barrel, twin `0°/180°` collar indexing keys, coaxial rear umbilical slot).
- `torso_rotor_spacer.SLDPRT` — `2.50 mm` `6061-T6` pitch rotor spacer (`Ø44 OD / Ø22 ID`), instanced on **both** left (`X = +130.0..+132.5`) and right (`X = -132.5..-130.0`) pitch `RS03` rotors.
- `torso_hs50_plate.SLDPRT` — Rear `4 mm` `6061-T6` brake resistor mounting plate (`96 × 80 × 4 mm`).
- `torso_bench_pedestal.SLDPRT` — `180 mm` bench stand (`190 × 180 × 190 mm`) with `45°` support-free top flare/corbel, `4× Ø7.30 × 12.1 mm` blind `M6 × L10` brass insert pilots, IEC 22 mm keyed front E-stop + 16 mm Reset bores, and **`4× Ø8.6 mm` M8 bench anchor holes (`±78 mm`) — mandatory bench bolt-down before energizing arms** (`2 × 60 N·m` pitch reaction exceeds unbolted tip margin; keeps PR #109 wrist faces `49.86 mm` above tabletop `Y = -65.0`).
- `torso_asm.SLDASM` — Torso subassembly combining all 13 components above (the 11 part files above with `torso_rotor_spacer` instanced L/R, plus right shoulder pitch `RS03`).

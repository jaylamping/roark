# Stage 1 Torso CAD (`cad/torso/`)

North Star v10 Stage 1 torso structural parts and subassembly (`torso_asm.SLDASM`), built from `cad/scripts/torso/build_frame.py` and `cad/scripts/torso/dims.py` in the global torso frame (`+X` left, `+Y` up, `+Z` forward, mm).

## Parts (`torso_asm.SLDASM`: 10 components)

- `torso_upper_core.SLDPRT` — Rigid single-piece PET-GF15 upper chest core (`216.0 × 149.4 × 160.0 mm`, smooth 2-station corner bevels, flat `ROOF_DECK` w/ closed rear recirculation windows, `92 × 58 mm` Jetson shelf, flush `HS50` tabs w/ `45°` roof tie gussets, coaxial L/R rear umbilical tunnels, `RX-M4×8.1` & `RX-M3×5.7` insert pilots; zero horizontal CF cross-tubes)
- `torso_lower_truss.SLDPRT` — Already-printed Rev 4 lower power spine truss (`150.0 × 242.6 × 160.0 mm`, B5 + buck12 carriers, rear `XT90S` inlet)
- `torso_b5_adapter.SLDPRT` — `7.0 mm` PET-GF15 Power Board rev B5 mounting adapter (`102.0 × 172.0 × 7.0 mm`, `Z = 55..62`, rear-bolted to printed truss rails, `6× RX-M3×5.7` raised standoffs matching exact KiCad `power_board_revb.kicad_pcb` holes)
- `torso_pitch_cup_left.SLDPRT` / `torso_pitch_cup_right.SLDPRT` — Keyed scalloped 7-rib pitch motor cups (`2.90 mm` stator flange for ultra-low-head `M4×12`, `r = 55.8 mm` barrel, twin `0°/180°` collar indexing keys, coaxial rear umbilical slot)
- `torso_rotor_spacer.SLDPRT` — `2.50 mm` `6061-T6` pitch rotor spacer (`Ø44 OD / Ø22 ID`), instanced on **both** left (`X = +130.0..+132.5`) and right (`X = -132.5..-130.0`) pitch `RS03` rotors
- `torso_hs50_plate.SLDPRT` — Rear `4 mm` `6061-T6` brake resistor mounting plate (`96 × 80 × 4 mm`)
- `torso_bench_pedestal.SLDPRT` — `180 mm` bench stand (`190 × 180 × 190 mm`) with `45°` support-free top flare/corbel, `4× RX-M6×12.7` blind inserts, IEC 22 mm keyed front E-stop + 16 mm Reset bores, and `4× Ø8.6 mm` M8 bench anchor holes (keeps PR #109 wrist faces `49.86 mm` above tabletop `Y = -65.0`)
- `torso_asm.SLDASM` — Torso subassembly (`torso_upper_core`, `torso_lower_truss`, `torso_b5_adapter`, L/R `torso_pitch_cup`, L/R `torso_rotor_spacer`, `torso_hs50_plate`, `torso_bench_pedestal`, and right shoulder pitch `RS03`)

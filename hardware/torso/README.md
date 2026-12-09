# Torso redesign: Upper-Body Dimensional North Star

**Status:** Current Stage 1 production CAD is **North Star v10.1** (all 16 full-robot collision audit categories = `0` real clashes; all printed parts `1` body, `0` non-manifold edges, `≤ 250.0 mm` single-piece Bambu P2S fit). Supersedes the legacy marengo rev A 2020-extrusion torso frame (`X = ±113 mm`) and sternum-split body shell ([hardware/shell/README.md](../shell/README.md)).  
**Single source of truth for numbers:** [cad/scripts/torso/dims.py](../../cad/scripts/torso/dims.py) — run `python3 cad/scripts/torso/dims.py` to verify all packaging and Bambu P2S (`256 mm³`) invariants.

## North Star v10.1 Production Summary (Current CAD)

- **Rigid modular single-piece upper core (`torso_upper_core`):** Monolithic PET-GF15 upper core (`216.0 × 149.4 × 160.0 mm`, `0` horizontal CF tubes; SolidWorks tube-free PET-GF15 FEA verified `SF ≥ 5.35` body / `6.98` cup under full `2 × 60 N·m` stall) with 16 mm side load walls (`Ø140.5 × 8 mm` shear pockets, `8× M5` pitch-cup bolts fully enclosed: `4` in `|Z| = 52` corner gussets + `4` in upper/lower side load walls), flat `ROOF_DECK` (`Z = -58..+58`, rear thermal baffle to `Z = -65` across `|X| ≤ 48`), `2× Ø37.2` top-down roof fan mounts, `44 mm` roof accessory M3 bay (for `torso_imu_adapter`), recessed `HS50_TABS` (`Z = -65..-55` for `5 mm` thermal standoffs), coaxial L/R rear umbilical tunnels (`Y = 416..434, Z = -64.5..-55.0`), and brass heat-set insert pilots (`Ø4.0` M3 and `Ø5.6` M4 on `torso_upper_core`, compatible with the standardized double-chevron brass insert kit `M3 d1=5.0`, `M4 d1=6.0`).
- **Modular slide-out compute trays (`torso_jetson_tray`, `torso_pi_tray`) & roof IMU adapter (`torso_imu_adapter`):** Removable printed trays (`144.4 × 10.0 × 153.0 mm` and `127.5 × 11.4 × 79.0 mm`) mounting to `45°` corbelled M3 ledges (`(±66.5, ±71.0, Y = 411)`) and the universal `96 × 68 mm` M3 floor grid (`(±48, -46/+22, Y = 359.6)`). Both trays use **`Ø3.20 mm`** pilots for `M2.5 × L4` brass inserts (`d1 = 3.5, d2 = 3.1`): `torso_jetson_tray` supports the Jetson Orin Nano with its factory black plastic base (`92 × 58 mm`), and `torso_pi_tray` carries Raspberry Pi 5 + NVMe HAT (`58 × 49 mm`) plus a raised `+X` USB-CAN cradle wing (`X = 50.5..74.0, Y = 368..371`) placing the stacked adapters at `X = 58..73` with **`23.0 mm` open straight USB-A plug clearance** in front of Pi 5 (`X = 35.0`). `torso_imu_adapter` (`54.0 × 2.6 × 14.0 mm`) bolts into the `2× M3` roof accessory inserts at `(±22.0, 41.5)` and carries `2× Ø3.20 mm` bores (`19.3 mm` C-to-C) for flush `M2.5 × L2.5` inserts mounting the 2-hole GY-BNO085 (`+7.95 mm` yoke clearance).
- **Keyed reinforced pitch cups (`torso_pitch_cup_{left,right}`) & symmetric rotor spacers (`torso_rotor_spacer`):** `2.90 mm` front stator flange (`Ø8.4 × 1.1 mm` counterbore; **specify flush wafer-head `M4 × 10` screws with head height `≤ 1.10 mm`**, sitting flush inside the `1.10 mm` counterbore for `7.10 mm` thread engagement into the `7.92 mm` RS03 full-diameter stator thread and preserving the true `1.00 mm` nominal / `0.40 mm` worst-case stall gap to the committed PR #109 `shoulder_roll_drum` flat inboard face at `|X| = 132.5 mm`), `r = 55.8 mm` barrel, twin `0°/180°` indexing keys, and coaxial rear umbilical slot. RS03 pitch stators mount at `0°` (`0.000 mm` stator lug/bolt alignment; the free-spinning RS03 rotor indexes the symmetric `2.50 mm` `6061-T6` rotor spacer `r = 15.18, Z = 0.0`, `0.000 mm` dowel error, and drum identically on **both** left and right arms).
- **Power Board B5 adapter (`torso_b5_adapter`):** `8.0 mm` PET-GF15 window frame (`102 × 172 × 8.0 mm`, `Z = 55..63`) bridging already-printed `torso_lower_truss` rails (`M3×10` from rear `Z = 49`) to the exact 6 KiCad `power_board_revb.kicad_pcb` holes `(±46.0, 175/266/337)` on `Ø8.2 × 3.5 mm` raised THT standoff bosses (`Ø4.20 mm` pilots for `M3 × L6` brass inserts, `1.60 mm` radial wall around `d1 = 5.0`, `Z_back = 63.0`).
- **Bench pedestal (`torso_bench_pedestal`):** `190 × 180 × 190 mm` with `45°` support-free top flare/corbel, `4× Ø7.30 × 12.1 mm` blind pilots (`Y = 102.9..115.0`) for `M6 × L10` brass inserts (`d1 = 8.0, d2 = 7.1`) accepting top-down `M6×20` SHCS through printed `torso_lower_truss`, IEC 22 mm keyed front E-stop (`(-20, 22, +60)`) + 16 mm Reset (`(+22, 22, +60)`) via a `Y = 115` **6-pin (`2×3`) Molex Micro-Fit 3.0** quick-disconnect, and **`4× Ø8.6 mm` M8 bench anchor holes (`±78 mm`) — mandatory bolt-down before energizing arms** (`2 × 60 N·m` pitch reaction exceeds unbolted tip margin). *Tenet 0 note:* structurally, `torso_lower_truss` preserves the `8× M4` PCD `98 mm` waist-yaw RS03 flange and `Y = 115..180` bay height so Stage 2 waist/legs replace the pedestal without reprinting the torso frame; during Stage 1 bench bring-up only, `ESTOP_PEDESTAL_QD` (`Y = 96..122`), the `W18`/`W19` pedestal drops, and the capped `W5` waist-reserve XT30 (`X = 36..49, Y = 148..168`) occupy that lower bay and are removed/re-routed when the waist `RS03` is installed.
- **PR #109 Arms & 10-Panel Shell:** `230 / 210 mm` arms (`+49.86 mm` wrist clearance above tabletop `Y = -65.0`, physical roll stop `0°..155°`, centered `6808-2RS` bearings on both arms with `ELBOW_BEARING` at `X = 169.30` and `ROLL_BEARING` at the exact PR #109 `Z = -45.5` datum; `shoulder_arm_right.SLDPRT` is a mirrored right-arm fit-check proxy; bench-fit notes on locked PR #109 arm parts: `1.0 mm` M3 stator shim washers on `forearm_wrist_stub_ring` for wrist `RS00`, and lightly relieve `shoulder_roll_cap`'s `R1.50 mm` stub root fillet to `~R0.5` so the `6808-2RS` `R0.30` inner corner seats dead-flush), 30-route zero-clash harnesses (`7,178 mm` total, `W11 = 253.4 mm ≤ 300 mm` I2C limit with `+0.19 mm` full-bundle clearance past `-X` truss corner, `W9↔W10` `3.40 mm` at plugs / `6.72 mm` above `Y = 355`, `W4` `+3.17 mm` clear of seated front waist, `W5` inline 20 A fuse + both arm umbilicals routed cleanly to the PR #109 `shoulder_roll_drum` cable cavity at `(±160, 458, -19.5)`), and 10-panel `R01-D` cosmetic shell ([hardware/shell/README.md](../shell/README.md)).
- **Standardized double-chevron brass heat-set insert kit (`M2.5`–`M6`):**
  - *Already-printing `torso_upper_core` (locked):* `Ø4.0` M3 and `Ø5.6` M4 pilots (accept this kit's `M3 d1 = 5.0` and `M4 d1 = 6.0` brass inserts cleanly).
  - *Remaining unprinted parts:* `Ø3.2` (`M2.5 × L4 / L2.5`, `d1 = 3.5` on `torso_jetson_tray`, `torso_pi_tray`, `torso_imu_adapter`), `Ø4.2` (`M3 × L6`, `d1 = 5.0` on `torso_b5_adapter` `Ø8.2` bosses and `shell_pitch_collar_{left,right}_rear`), and `Ø7.3 × 12.1` blind (`M6 × L10`, `d1 = 8.0` on `torso_bench_pedestal`).
  - *Already-printed `torso_lower_truss`:* `8× Ø4.30 mm` shell-mount bores (`0.1 mm` over `d2 = 4.2`, biting cleanly into `d1 = 5.0` knurls for `M3 × L6`); drill the `4×` top corner `Ø5.3 mm` bores out to `Ø6.3 mm` (`1/4"`) on the bench for `M5 × L10` (`d1 = 7.0`) brass inserts.

---

*(Sections 1–5 below are preserved verbatim as the historical 2026-12-05 FEA trade study & dimensional design record; where numbers differ from North Star v10.1 above—such as the retired horizontal CF tubes, 1.00 mm cup-to-drum gap, 10-panel shell split, and 230/210 mm PR #109 arms—North Star v10.1 and [cad/scripts/torso/dims.py](../../cad/scripts/torso/dims.py) govern.)*

---

## 1. Locked Architectural Decisions (2026-12-05)

| Decision | Choice | Why |
| --- | --- | --- |
| **Full-body target scale** | **`5'0"` (`1,524 mm`)**, `380 mm` torso (`Y = 115 → 495`) | Keeps owned `RS04` (120 N·m) legs at ~2.5–3× walking torque margin, matches the locked `218 / 195 mm` 5-DOF arms proportionally, and keeps full-robot weight manageable (~35–42 kg) for a solo builder. |
| **Stage 1 lower interface** | **Flat bench stand at `Y = 115`**, reserving `65 mm` (`Y = 115..180`) for future `RS03` waist yaw | Upper body brings up and validates all electronics, CAN, E-stop, and both arms on the bench first; waist/legs bolt to `Y = 115` (or swap the lower module at `Y = 353.6`) with zero upper-torso rework. |
| **Stage 1 power** | **Tethered 48 V bench PSU** via recessed rear `XT90S` inlet (`Y = 148–170 mm`, onboard battery deferred) | Leaves the rear lower bay wide open for airflow, probing, and clean harness routing during bring-up; bay depth still accommodates a future pack. |
| **Structural architecture** | **Open Hybrid Inner Skeleton**: 2× `4 mm` `6061-T6` shoulder plates + 4× `Ø16×2` CF cross-tubes + 4× `Ø16×2` vertical CF spine columns + diagonal CF side truss struts + compact upper/lower `PETG-CF` clamping bulkheads + rear `96×80×4 mm` Al brake-resistor plate | Verified by 3-way SolidWorks FEA trade study (Section 4): 1.9×–2.6× stiffer than pure printed `PETG-CF`, real-2020-class stiffness (`0.209 mm` pitch / `0.138 mm` twist), lighter than 2020 w/ hardware, zero extrusion cutting/tapping, **+48% more internal cross-sectional area**, and 360° open bench access when the cosmetic panels are off. |
| **Shoulder width (`X_SIDE`)** | **`X = ±108 mm`** (`526.0 mm` outer shoulder crown span w/ `2.5 mm` `6061` rotor spacer; `~242 mm` chest body) | Sweet spot between Rev A (`±113`) and Compact (`±95`): keeps all 4 outer shell panels single-piece on Bambu P2S (`256 mm`), gives **`33 mm` under-step void** (no fuse/duct clash), gives **`21.9 mm/side` Jetson Orin Nano clearance**, and preserves `2.00 mm` nominal / `≥ 1.40 mm` worst-case stall gap to `Rev C` drum spokes (`X = ±133.5`). |
| **Outer shell (`R01-D`)** | **4 thin (`2.5–3 mm`) seamless P2S removable cosmetic panels** (`Front Chest`, `Rear Chest`, `Front Charcoal Waist`, `Rear Waist Hatch`) | Non-structural clip/fastener panels over the Open Hybrid Inner Skeleton. Zero vertical center sternum or spine seams; only two intentional parting lines (horizontal chest-to-waist overhang hiding heatsink intake + vertical `Z = 0` side flank seam). Matte titan-gray chest + deeper charcoal waist (3 flush angled cooling slits per flank) + matte-black recessed joints. |
| **CAD / FEA toolchain** | **`cad-daddy` CLI (`joey-vm`)**, native SolidWorks `.SLDPRT`/`.SLDASM` + `swkit.py` / `swfea.py` / `sheet.py` | Full 1:1 native SolidWorks compatibility with Joey's Windows workstation while running locally on the MacBook Pro Parallels VM. **Do not use SolidWorks on `joey-pc` or `holly-pc` while the MacBook is active.** |

---

## 2. Approved Visual North Star

All 7 reference renders are stored in [references/](references/):

- **Front Ortho (seamless flared chest socket at `X = ±108 mm`, true actuator scale):** [north_star_front_ortho.jpg](references/north_star_front_ortho.jpg)
- **3/4 Hero (seamless flared chest socket at `X = ±108 mm`, true actuator scale):** [north_star_hero_3q.jpg](references/north_star_hero_3q.jpg)
- **Rear 3/4 Service View (`D4` flush rear hatch, recessed `XT90S` inlet, upper-back E-stop, shoulder-blade exhaust):** [north_star_rear_d4.jpg](references/north_star_rear_d4.jpg)
- **True-to-MM Packaging & Wiring Cutaway (real 2026 RobStride STLs + B5 + compute + non-through-motor routing):** [north_star_xray_packaging.jpg](references/north_star_xray_packaging.jpg)
- **Front-Left 3/4 Isometric Exploded (Open Hybrid skeleton + 4 removable `R01-D` panels):** [north_star_exp_front_iso.jpg](references/north_star_exp_front_iso.jpg)
- **Naked Stage 1 Bench Rig (3/4, outer cosmetic panels removed):** [north_star_naked_bench_3q.jpg](references/north_star_naked_bench_3q.jpg)
- **Rear-Right 3/4 Isometric Exploded (upper-rear `2× HS50` plate, open truss, vertical-fin B5 heatsink):** [north_star_exp_rear_iso.jpg](references/north_star_exp_rear_iso.jpg)

*(Note: The `R01-D` torso interface at `X = ±108 mm` works identically with the unmodified exported `D5` arms today and with a future flush-cap / non-pinched arm shell polish.)*

---

## 3. Verified Actuator Ground Truth (RobStride 2026 STLs & Manuals)

Measured directly from the official 2026 STEP/STL models (`RobStride/Product_Information`) and CAN 2.0 user manuals (`260713` / `261013`):

| Actuator | Joints (`config/skeleton.yaml`) | Body OD × Axial | Max Swept OD (lugs) | Mounting / Output Bolts | Connector (radial, non-hollow) | Peak / Rated | Mass (manual) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **RS03** | Shoulder pitch & roll (×2/side), waist yaw, hip yaw/roll | `Ø93.0 × 56.6 mm` | **`Ø106.0 mm`** (`r 53.0`; reserve `Ø107.6`) | `8× M4` on `Ø98` / `6× M4` on `Ø30.36` | `XT30APW-M` + `GH1.25-2P` (separate, rear `14.6 mm`, `0°/180°`) | `60 / 20 N·m` | `880 ±20 g` *(README: 900 g)* |
| **RS02** | Upper-arm yaw, elbow pitch, ankle pitch/roll | **`Ø78.5 × 45.5 mm`** | `Ø78.6 mm` | `9× M3` on `Ø73` / `6× M4` on `Ø24` | `XT30PB(2+2)-M` (`180°` apart, to `r 36.2`) | `17 / 6 N·m` | `380 ±3 g` |
| **RS00** | Forearm yaw | **`Ø57.0 × 52.1 mm`** | `Ø58.0 mm` | `6× M3` on `Ø50` / `6× M3` on `Ø27` | `XT30PB(2+2)-M` (side pocket `5–9 mm` from rear) | `14 / 5 N·m` | `310 ±3 g` |
| **RS04** | Hip pitch, knee (future lower body) | **`Ø120.0 × 55.7 mm`** | `Ø120.5 mm` | `10× M4` on `Ø106` / `9× M5` | `XT30` + `GH1.25` | `120 / 40 N·m` | `1420 ±20 g` |

**Hard kinematic rules (no actuator is hollow):**
- Local shoulder offset from structural side face (`X_SIDE`) to roll/yaw axis is **`97.99 mm`** (`95.49 mm` Rev C stack + `2.50 mm` machined `6061-T6` pitch-rotor spacer; `75.99 mm` from pitch `RS03` rotor face). Sampled mesh checks at `-11°` roll give `4.52 mm` nominal clearance (`+2.5 mm` extra margin over unspaced `2.02 mm`).
- Pitch axis: along `X` at `Y = 424.86, Z = -0.014`. Roll axis: perpendicular along `Z` at `X = ±205.99, Y = 424.86`. Yaw axis: vertical along `Y` at `X = ±205.99, Z = 5.99`.
- Arm spans (hub rev E1): `218.0 mm` roll-to-elbow (`Y = 206.86`), `195.0 mm` elbow-to-wrist-face (`Y = 11.86`).

---

## 4. 3-Way Structural FEA Trade Study Summary

Run on `joey-vm` in native SolidWorks Simulation (18 converged static studies across `11 / 8 / 6 mm` meshes, exact `170.0 N` reaction, under `2 × 60 N·m` simultaneous pitch stall + `170 N` vertical + roll cantilever in both `SYMM_PEAK` and `ASYMM_TWIST`, judged via `swfea.judge()` with `need = 2.0`):

| Metric | 2020 Al Baseline *(idealized bonded)* | Pure PETG-CF *(8 mm walls)* | **Hybrid** *(5 mm PETG-CF + 4 mm Al plates + Ø16 tubes)* |
| --- | --- | --- | --- |
| **Core Mass** | `1.93 kg` rails+plates (`~2.33 kg` w/ gussets/T-nuts) | `2.48 kg` solid (`~1.7 kg` printed) | **`2.31 kg`** w/ CF tubes (`~1.8 kg` printed) |
| **Max Deflection (`SYMM_PEAK`)** | `0.055 mm` *(real bolted ~`0.10–0.20 mm`)* | `0.388 mm` | **`0.209 mm`** *(1.9× stiffer than pure)* |
| **Max Deflection (`ASYMM_TWIST`)** | `0.037 mm` | `0.357 mm` | **`0.138 mm`** *(2.6× stiffer in torsion)* |
| **PETG-CF Peak (vm / layer-T / layer-S)** | — | `5.88 / 4.37 / 2.48 MPa` | `7.86 / 4.85 / 3.73 MPa` |
| **Al/CF Bridge Peak** | `15.75 MPa` (`SF 17.5`) | — | `15.70 MPa` (`SF 17.6`) |
| **`swfea.judge()` Verdict** | **PASS** (`SF 17.52`) | `not shown` (`SYMM` PASS `SF 4.12`; step corner climbed in twist) | **PASS** on all 8 measures (`min SF 3.22`, `<1%` mesh-to-mesh) |
| **Usable Lower Cavity Area** | `~13,200 mm²` *(before gussets)* | `19,296 mm²` (**+46%**) | **`~19,600 mm²`** (**+48%**) |

---

## 5. Mandatory Packaging Gates for Stage 1 SolidWorks CAD

Every Stage 1 torso SolidWorks build must satisfy these 6 hard checks discovered during the 5-model audit:

1. **Scalloped 7-rib pitch cup + `2.50 mm` `6061-T6` pitch-rotor spacer (Phase 1A Rev 3 print-first inner frame, `~1.4 kg` finished, `SF 3.36–5.15`):** The `RS03` stator bolts **only** via `8× M4 ↓ 8 mm` on `PCD 98.0 mm` at its front stator face (`X = ±127.5 mm`, `2.5 mm` behind `PITCH_OUT_X = ±130.0 mm`). Each `100%` solid `PETG` scalloped pitch cup (`X = ±100..±131.5`, `Ø140 × 8 mm` circular shear pocket in `torso_upper_core` + `7× M4 × 35` axial compression bolts + `R3.5` root fillet + smooth `90°` boss relief) bolts to the `RS03` stator (`8× M4 × 10` CSK), while a `2.50 mm` machined `6061-T6` rotor spacer (`Ø44.0 OD × Ø22.0 ID`, `3× Ø4 × 16 mm` `ISO 2338` hardened dowels, `+2.5 mm` longer `6× M4` Class `12.9` bolts) translates the `Rev C` roll drum from `X = 131.0 → 133.5 mm`, holding `2.00 mm` nominal / `≥ 1.40 mm` worst-case full-stall clearance (`±0.10` RS03 + `±0.05` 6061 + `±0.15` print Z + `±0.05` bearing + `0.25` stall disp).
2. **Modular flared pitch socket clearance (`≥ 2.0 mm` axial & radial):** Chest panels stay `≤ 242 mm` wide (flat fit on Bambu P2S `256 mm`), while modular flared pitch collars (`X = ±121..±137.5`, `Ø159.0 mm` opening) enclose the fixed pitch cable cover (`X = 108..131.5`, `r = 55–75.9`) and leave a `2.5 mm` axial gap to the rotating `Ø155` Rev C pitch flange (`X = 140.0..142.2`).
3. **Under-step harness clearance (`33.0 mm` shelf per side):** Holds the inline `20 A` MINI fuse (`40×20×15`), `XT30(2+2)` break (`15×8×32`), and `32.8×10.8 mm` shoulder cable riser cleanly without overlap (`7.2 mm` X margin).
4. **Power Board B5 + Option D heatsink + `buck12` envelope:** Board `100 × 170 mm` (`Y = 175..345`, `Z = +55`), vertical-fin heatsink `69 × 120 × 36.5 mm` on `-Z` (channels along `Y`) with **mandatory `20 mm` clear Y-axis air keep-outs** at both fin ends. Front Mini-Fit Jr brake plugs + `R8` bends reach `Z ≈ 81.4 mm`, so front shell inner face stays at **`Z ≥ 84.0 mm`** (`~202 mm` outer chest depth). `buck12` (`60 × 85 × 20 mm`) mounts on a dedicated clash-free rear-side tray (`Y = 200..285`, `Z = -48..-28`).
5. **Dedicated `2× HS50` brake resistor plate & compute bay:** Mount both `HS50` resistors (`72.5 × 30 × 15 mm`) upright side-by-side (`Y = 395..467.5 mm`) on a rear `96 × 80 × 4 mm` 6061-T6 aluminum plate (`Y = 392..472 mm`) in the upper bay with airflow clear of `PETG-CF`. Keep the upper bay clear for the **Jetson Orin Nano** (`103 × 90.5 × 45 mm`, `21.9 mm/side` margin to pitch `RS03` backs) and **Raspberry Pi 5** + CAN FD HAT (`85 × 56 × 25 mm`).
6. **Skeleton-mounted E-stop & rear lower `XT90S` + Bambu P2S (`256 × 256 × 256 mm`) single-piece fit:** Mount **both** the E-stop (`Y = 460..490`) and the recessed 48 V bench-PSU `XT90S` inlet (`Y = 148..170`, never on the bench pedestal) directly to brackets on the Open Hybrid Inner Skeleton, with clearance apertures in the removable rear cosmetic panels so the naked bench rig is fully wired and E-stop-protected with skins off. Bench pedestal height is `180 mm` (`~77 mm` wrist clearance above tabletop). All printed parts fit single-piece on Bambu P2S:
   - `core_upper` (upper clamping bulkhead): `208 × 141.4 × 160 mm`
   - `core_lower` (lower base bulkhead & B5 spine carrier): `150 × 238.6 × 160 mm`
   - `shell_chest_front` / `shell_chest_rear`: `242 × 245 × 108 mm` (athletic North Star drop to `Y = 250`, zero sternum/spine split)
   - `shell_pitch_collar` (L/R): `166 × 166 × 28 mm` (modular flared socket collars to `X = ±135`)
   - `shell_waist_front` / `shell_waist_rear`: `172 × 175 × 96 mm` (arched `Y = 115..290`, quick-remove rear service hatch w/ `XT90S` bezel)

---

## 6. Related Interfaces

- Shoulder interface & pitch cable loop: [hardware/shoulder/study-20261111/concept-roll-fork/TORSO_INTERFACE.md](../shoulder/study-20261111/concept-roll-fork/TORSO_INTERFACE.md)
- Power board rev B5 & torso harness: [hardware/power-board/layout/HARNESS_INTERFACE.md](../power-board/layout/HARNESS_INTERFACE.md)
- Body shell manufacturing & print checks: [hardware/shell/README.md](../shell/README.md)
- Joint inventory & actuator assignments: [config/skeleton.yaml](../../config/skeleton.yaml)

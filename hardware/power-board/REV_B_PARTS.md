# Power board rev B: agreed parts list

2026-11-06 22:44Z, updated for rev B5 on 2026-11-07 (Opus round 5, Joey's go at 15:49Z: [REVB5_CHANGES.md](REVB5_CHANGES.md)).

These are Joey's answers to the clean sheet ([REV_B_CLEAN_SHEET.md](https://github.com/jaylamping/marengo/blob/main/hardware/electrical/pdb/REV_B_CLEAN_SHEET.md)). The rule: a part goes in only if leaving it out would hurt, and a cheap off-the-shelf part is preferred where one exists. Rev A stays in [marengo](https://github.com/jaylamping/marengo/tree/main/hardware/electrical) as a reference.

**Rating (rev B6.1 Upper-Body Power Board): 45 A continuous (XT90-matched), under 90 A peak, 4 ports (L arm, R arm, waist, aux DNP).** Legs move to a dedicated Lower-Body Power Board at Milestone 5.

## Off the board (bought)

| What | Choice | Notes |
| ---- | ------ | ----- |
| BMS | **JBD SP17S005, 60 A, 13S Li-ion, common port**, on the pack's rear face; Daly smart 13S 60 A as backup (rev B5: the JK-BD6A17S8P at about $100 was dropped on cost; pack plan section 3) | Bluetooth and UART, 102 × 65 × 10 mm, about $40–65. JBD sheet: charge OC 70 ± 5 A (7–13 s), discharge OC 70 ± 5 A (20–40 s) and 225 ± 45 A (200–800 ms), short circuit 900 ± 180 A (400–800 µs). The absorber close (345–590 A, 36–52 µs above 180 A) can't trip it; it is no reverse-polarity backstop. **No precharge** (the board's soft-start bank covers all bulk capacitance) and **no hardware remote-off** (it can't be the E-stop's second break). Settings: OVP 4.22 V, UVP 2.8 V, current levels left at the 60 A hardware table, charge 0–45 °C. The BMS's 70 A charge level doesn't protect the cells from regen: the host's 30 A braking cap and the 57.5 V clamp do. Charging uses an XT60 pigtail on the pack's P+/P−, so there is no charge port on the board. Software refuses drive Enable while BMS telemetry shows charge current, or while telemetry is stale (the Pi can't block reset). The robot's only ground is P−. |
| Pack connector | **XT90S (anti-spark) on the pack pigtail, XT90 on the board's soldered 8 AWG pair** (rev B5: 8 AWG fine-strand silicone, the heaviest run in the robot) | Keyed, so a plug-in can't be reversed. Amass XT90: 45 A continuous, enough for arms and waist. The AS150U (70–80 A) doesn't fit the pack corner (frame thread, 2026-11-07). **Open for legs (rev C): pack-corner redesign, e.g. a recessed vertical AS150 pocket.** Board side: the pair bends over the top edge at R15, 7.0 mm max OD at the carrier edge, flat, no sleeve |
| Pack fuse | Class T 60 A, on the pack | Buy the fuse from Sager. It does not clear a reversed pack before D1 fails (REVB5_CHANGES): the keyed plug and the polarity check carry that |
| E-stop button | **HB2-BS545**, 22 mm mushroom, twist to release, 1NC + 1NO | 660 V AC 10 A, control-rated only, so it breaks the small loop and never the motor current. NC in the loop. NO to the Pi as "E-stop pressed". |
| CAN | Isolated USB-CAN adapters at the Pi (gs_usb / SocketCAN), one per bus used | The board doesn't touch CAN. |
| BMS telemetry | **Isolated** USB-RS485 adapter or isolated CAN, to the Pi | The BMS port sits on B−, the robot on P−. A non-isolated adapter ties them together, so load current can use the comm cable when the BMS opens. About $25 to $40 plus software. |
| Brake resistor thermostats | **Two Sensata Airpax `67L085` (85 °C NC)**, one on each resistor's plate, wired in series in the `J20` NC loop (rev B6.1) | 6700 series, TO-220, open on rise ("L"), **85 ±5 °C** (protects PETG-CF torso gussets below ~80 °C HDT; replaces `67L120`), resets at ~55 °C. Contacts 0.5 A at 48 VDC; loop carries ~6 mA. Clamp to rear Al plate beside each HS50 with thermal compound |
| Brake resistors | **2 × Arcol `HS50 10R J`** (10 Ω each, `5 Ω` in parallel = `11.3 A / 640 W` burst at `56.7 V`; included in `kit-first-build.csv`) | One per side on rear Al plate (`ref_hs50_pair`), leads to Mini-Fit Jr headers `J3` (+X) and `J25` (−X) |
| Stage 1 bench tether guard | Inline **50 A fuse** + **50 A / 100 V ideal-diode or Schottky blocking module** in the Bosytro positive tether lead (Stage 1 only) | Protects unfused `BAT` ceramics/TVS when running without pack Class T fuse, and blocks `56.7 V` regen from tripping uncharacterized Bosytro OVP while keeping the board 100% pack-identical |
| Limb fuses | Littelfuse 997 58 V MINI blade fuses in inline holders in each pigtail: 20 A | Wire protection and backup for a shorted port FET. The port breaker clears faults first. **Operator rule: fit or remove limb fuses and connectors only with VBUS under 3 V** |
| 12 V converter and 12 V distribution | **Own 12 A buck board** (LM5146, [buck12](buck12)) on the -X rail, on the J24 pigtail. Since split S1 (2026-11-09) it also carries the 12 V meter, the SPARE_SW and SPARE_ON eFuses and the fused Jetson, Pi-buck and fan outputs. No drop-in fallback since split S1 (DVE note below) | See "12 V converter" below |
| Pi 5.1 V | **Commodity 12 → 5 V buck module rated at least 6 A continuous**, set to 5.1–5.2 V, at the Pi, on the fused +12V_PI output (buck board J3) (rev B5, 2026-11-08: the 5 A module ran at its limit) | **Under 100 mV drop at 5 A at the Pi input:** feed the Pi through a short, heavy USB-C pigtail, or through the GPIO 5 V pins (2 and 4, with GND on 6 and 9) if that keeps the drop in spec; measure it at bring-up. Pi settings: EEPROM `PSU_MAX_CURRENT=5000`, plus `usb_max_current_enable=1` in config.txt if the firmware still limits USB to 600 mA. Goal: no USB-CAN brown-outs. The 12 V budget keeps the Pi at 25.5 W (5 A, set by the Pi's firmware limit); the 6 A rating is headroom for drop and temperature, not load |
| Other rails | None (Joey: no other loads expected) | Add a small module at a load if one appears. USB-C PD was evaluated and rejected: the Jetson takes a barrel jack and nothing else needs PD |

## On the board (one board, 100 × 170 mm since option A, 2026-11-07)

| Block | Parts | Why it stays |
| ----- | ----- | ------------ |
| Battery in | One soldered 8 AWG pair, BAT and GND side by side on the top edge, to an XT90 | Keyed; lower pack-loop inductance than the old split studs |
| E-stop switch | Two FET banks in series, both from the E-stop latch. Bank B: hot-swap controller (soft start = precharge for all limbs). Bank A: second bank with its own TPS48100 driver, closes first, slow turn-off, own short-circuit trip. Reset latch (Joey: press reset at every power-up) | Safety, no software in the path. All bulk capacitance sits behind it, so the BMS never sees inrush. One shorted FET can't defeat the E-stop. |
| Heartbeat watchdog (rev B5) | TPS3431 in series with the latch's seal-in NPN, on its own 3.3 V rail from VCTL | A hung, crashed or unpowered Pi drops the motors within 270–355 ms; it can only drop the latch, never hold it |
| FET heatsink (rev B6.1 compact Option D) | **104 × 69 × 36 mm extruded aluminium heatsink** (trimmed from 120 × 69 × 36 mm), on a `0.51 mm` insulating gap pad (**Henkel Bergquist GAP PAD TGP 3000 / 3000S30**, >3000 Vac, cut in one piece); tied to GND through `100 kΩ` (`R139`) by a lug wire from `J27` under the **`HS2`** screw (`TP17` test point); 2 × M3 × 12 stainless + **M3 nylon washers** through `HS1 (0, 286)` and `HS2 (0, 214)` (`7.0 mm` & `79.0 mm` from bottom end `Y_fp = 207`) + mandatory 40 mm fan (`MF40101V1-1000U-A99`) | Under the back, `X −34.5..+34.5, Y_fp 207..311` (`≥ 8 mm` clear of `F2`, `≥ 11 mm` clear of `J21`, `≥ 25 mm` clear of `J20`; enforced by `verify_board.sh`). 8 bare B.Mask openings (`Q8, Q9, Q1, Q2, Q15–Q18`). [THERMAL_OPTION.md](THERMAL_OPTION.md) |
| Braking clamp | Comparator (`U3`/`U4`), `Q6`, `SK810L-TP` (`D4`), **two Arcol `HS50 10R J` in parallel (`5 Ω` total, `11.3 A / 640 W` burst)** on the rear 6061-T6 Al plate with thermal compound + `2 × 67L085` (85 °C NC) thermostats | A full pack, BMS trip, or Stage 1 Bosytro blocking diode during regen would push `VBUS` past the drives' 60 V fault. Clamp duty goes to the Pi through `U17`'s shunt input (`energy = duty × VBUS² / 5 Ω`) |
| Conformal coat (Joey chose coating, 2026-11-09; about $10) | Acrylic conformal coat (MG Chemicals 419D, 55 mL brush bottle) over the whole board after bring-up, connectors, test points, holes and the heatsink pad masked (PRODUCTION_RUN step 10) | The layout uses IPC-2221B's coated external spacing, 0.13 mm at 51–100 V (A5/A7, B4; 0.2 mm in the rules), instead of 0.6 mm bare (B2) and 0.5 mm for uncoated component terminations (A6). The E-stop 1.5 mm rule and the 2 mm heatsink-hole keep-outs don't change. Bring-up runs uncoated, at the bench supply, before the coat goes on |
| Bus capacitors | 5 × Panasonic EEH-ZC1K470P, 47 µF 80 V hybrid, 235 µF | The drives have their own. Active part line (the APZ 68 µF is obsolete) |
| Limb ports (arms, waist; aux and legs unfitted) | Per port: 2 mΩ shunt (Bourns CSS2H-2512K-2L00F, 5 W, on the split-pad Kelvin land; the Pi scales INA237 current for 2 mΩ), **TPS48111-Q1 breaker + IPB017 FET** (rev B5), INA237 meter, soldered + / return pigtail pair | A limb fault trips only its own port: 35–45 A in 1.6 µs, or 30 A for about 16 ms, latch-off until an E-stop cycle (schematic/tools/port_sim.py) |
| 12 V meter | One INA237 | Compute power in telemetry. |
| SPARE_SW 12 V output | TPS259541 eFuse, 3.87 to 4.42 A limit, soft start, INA237, 2 × 2 Micro-Fit (keyed apart from the 2-pin outputs), enabled by the E-stop latch | Generic switched output, off with the motors. First use: 3 STS3215 neck servos and the jaw servo, with servo current capped in firmware. |
| SPARE_ON 12 V output | TPS259541 eFuse, about 2 A limit, 2-pin output, unswitched | Generic always-on output that stays up through an E-stop. First use: head electronics. |
| Bank check meter | One INA237 reading MID, the node between the banks; its shunt input reads clamp duty | Pi startup self-test. VBUS alone can't show one shorted bank. |
| Pi link (`J21`, rev B6.1) | **Molex Micro-Fit 3.0 2×5 (`43045-1012`)**: `1 +3V3_PI, 2 SDA, 3 GND, 4 SCL, 5 GND, 6 ESTOP_PI_N, 7 WD_FEED, 8 PORT_FLT_N, 9 PWR_FAIL_N, 10 GND`. On-board `4.7 kΩ` I²C pull-ups, `BAT54S` ESD clamps on all signal lines, `1 kΩ` series on `PORT_FLT_N`, `SMAJ3.3A-TP` + `10 µF` on `+3V3_PI` | The Pi reads all meters (`100 kHz` I²C max!) and button, feeds the watchdog (`J21 pin 7`), and sees port trips (`pin 8`) and power-fail (`pin 9`). Exact pinout in [HARNESS_INTERFACE.md](layout/HARNESS_INTERFACE.md) |
| Power-fail warning (rev B5/B6.1) | `TLV1805` on `VCTL` with own `LM4040 2.5 V`, reading `BRK_IN` through `118k/10k + 220 nF`; `10k/499k` hysteresis; `2N7002` open drain, `100R + 1 nF`, `BAT54S` clamp; **`PWR_FAIL_N` on `J21 pin 9`**, pull-up on the Pi's 3.3 V | Trips at `31.4 V` falling, re-arms at `34.4 V`, above the buck's `27.2 V` UVLO-off, so the Pi syncs NVMe while compute is still up |

## 12 V converter (rev B5: own buck)

Budget:

| Load | Expected | Hard ceiling |
| ---- | -------- | ------------ |
| Jetson Orin Nano, 25 W (barrel jack, 9–20 V) | 2.1 A | 2.1 A |
| Pi buck, 25.5 W at about 90 % | 2.4 A | 2.4 A |
| 4 fans, about 0.15 A each (assumed) | 0.6 A | 0.6 A |
| SPARE_ON | 1.0 A | About 2.1 A |
| SPARE_SW | 3.0 A (servo cap; buck U3's minimum limit is 3.87 A) | 4.42 A |
| Total | **9.1 A, 109 W** | **11.6 A, 140 W** |

**Buck board** (separate small board on the -X rail, bolted with a thermal pad where the DVE sat):
- **Controller and power train:** LM5146 at 400 kHz, Q1 BSC070N10NS5, Q2 BSC040N10NS5, Coilcraft XAL1010-682 (6.8 µH, 8.9 mΩ, 21.8 A Isat), 5 × 22 µF out.
- **Input:** SK810L reverse crowbar, 1 µF, XAL7030 2.2 µH filter, 47 µF aluminium (Chemi-Con EMVH101ARA470MKE0S, 12.5 mm) damping, 5 × 2.2 µF hot-loop ceramics.
- **Valley current limit** at about 12–13 A hot. **UVLO** 30.2 V on, 27.2 V off: below the 30.5 V worst sag at 90 A from a 38 V pack.
- **Loss and efficiency:** about 4 W at 12 A (about 97 %).
- **Why separate:** heat goes to the frame, switching noise stays away from the meters and the latch, and the main board has no pour budget left.
- **12 V distribution (split S1, 2026-11-09):** RS1/U2 12 V meter (0x4D), U3 SPARE_SW eFuse with RS2/U4 meter (0x47), U5 SPARE_ON eFuse, fuses F1-F3 and the outputs J2 (Jetson), J3 (Pi buck), J4 (fans), J5 (SPARE_SW, 2 x 2) and J6 (SPARE_ON), 330 uF and SMBJ15A on +12V. +12 V never returns to the main board, so the main board needs no 12 A strip. About 60 x 85 mm.
- **SPARE_SW enable, fail-off:** RUN -> 100k -> D43 (BAV19W) on the main board -> J24 pin 9 -> 68k pull-down at U3's EN. RUN low, D43 open or the pigtail unplugged: EN low, SPARE_SW off. The diode keeps any buck-board fault off RUN. check.py and buck12/check_buck.py test both halves.
- **I2C and ground:** the Pi's I2C reaches the two buck-board meters through J24 (SCL pin 11, SDA pin 12). Rev B6.1 adds on-board 4.7 kΩ pull-ups (`R148`/`R149`) + `BAT54S` ESD clamps + 3× GND pins on `J21` (`22–24 AWG`), cleanly covering the ~0.9 m star bus at **mandatory 100 kHz Standard-mode I2C**. The two boards' grounds meet at J24 (5× GND pins) and again through the Pi (`J3` 12 V return and `J21` 3× GND). Check the J3 return crimp at assembly, and run the J21 cable beside the pigtail to keep the loop small.
- Pin 5 low = on (U7 PGD good). With pin 5 open the converter stays off.

Main-board side, unchanged:
- **F2** is a 20 A MINI blade fuse (0997020.WXN) in a Keystone 3568 holder at the board end.
- **U7** limits at 9.7–12.3 A and soft-starts the converter input.
- **Compensation with the 330 µF at the output (calculated 2026-11-10, not yet measured):** TI's type III network
  (21k / 1.5k, 100 Ω + 1 nF, 8.06k + 4.7 nF, 10 pF) with 6.8 µH, taking the modulator gain as 15 (ramp = VIN / 15) and
  an ideal error amplifier. With the five 22 µF alone the loop crosses at 28 kHz (nominal 110 µF) to 46 kHz (65 µF at
  12 V bias) with 69–76° of phase margin. With the 330 µF hybrid behind the 2 mΩ shunt the crossover drops to
  10–12 kHz and the margin is 49° at 10 mΩ ESR, 62° at 20 mΩ, 74° at 30 mΩ; cold (60 mΩ, −20 % capacitance) it is
  20 kHz and over 90°. So the loop stays stable but is about three times slower than TI's design; a load step sags
  further before the loop answers, with the 330 µF itself holding the rail. No part change is needed for stability.
  Measure the loop at the 0R injection point before loading, as planned.
- **Pigtail:** Molex Micro-Fit 3.0 43025-1200 plugs at both ends, 18 AWG, twisted in pairs, about 150 mm (300 mm at most for the I2C). Pin n faces pin n+6 across the rows (split S1 pinout, 2026-11-09):

| J24 pin | Net | Faces |
| --- | --- | --- |
| 1, 2 | +VIN (BRK_F, after F2) | 7, 8: GND. A short trips U7 |
| 3, 4 | GND | 9: SP_EN; 10: GND |
| 5 | ON/OFF, low = on | 11: SCL. A short stops I2C while the converter runs, or holds it off at power-up |
| 6 | +3V3_PI | 12: SDA. A short stops I2C |
| 7, 8 | GND | |
| 9 | SP_EN, between GND pins 8 and 10 | |
| 10 | GND | |
| 11, 12 | I2C SCL, SDA | |

The 54 V input faces and sits next to GND only, and so does SP_EN: a short between facing or neighbouring contacts trips U7 or turns SPARE_SW off. check.py tests both, and buck12/check_buck.py checks J1 against the same list. SDA and SCL lose a GND between them; at 100 kHz over 300 mm that's accepted.

**DVE: no longer a fallback (split S1).** The buck board now carries the 12 V distribution and has no 12 V input, and J24 carries I2C and SP_EN where the DVE's +VOUT pins were, so a DVE and its old adapter can't plug in. A fallback would need a 12 V input on the buck board and a new adapter pinout. For reference, the part: Murata DVE0125V2NBC, 25 A, input UVLO fixed at 32–36 V on and 30–34 V off. Its adapter board had:
- 47 µF 100 V Chemi-Con EMVH101ARA470MKE0S plus 1 µF on the input;
- SK810L reverse crowbar;
- 100 µF 25 V hybrid plus 10 µF and 1 µF on the output;
- a strain-relief clamp.

Sager stocked it at $70.99.

## Bring-up measurements (rev B6 safe sequence)

> **MANDATORY ORDER (rev B6 fix):** Always run **Step 15 (`J24` unplugged) → Step 16 (`J24` unplugged) → Step 3 (XT90 polarity) → Step 3a (40 mm heatsink fan running)** on the **Wanptek 0–60 V / 5 A CC/CV lab supply** BEFORE ever connecting the Bosytro 48 V PSU or battery pack! Wait to apply conformal coat until bring-up passes (and after swapping `U1` to `LM5069MM-1` if desired, or keep `-2` permanently with the mandatory 40 mm fan).

**Measured upper-body drive bus capacitance (2026-12-09, DMM bench measurement):** `RS03 = 456.8 µF` (×5 = `2.28 mF`), `RS02 = 307.6 µF` (×4 = `1.23 mF`), `RS00 = 101.2 µF` (×2 = `0.20 mF`) → **`3.72 mF` drives + `0.235 mF` board = `3.95 mF` nominal (`~5.0 mF` worst case)** vs `9.4 mF` Bank B DC SOA ceiling (**`1.9×` SOA margin**).

**U1 is fitted with LM5069MM-2/NOPB (auto-retry), a temporary fit decided 2026-11-10:** the latch-off LM5069-1 has no authorised stock ([SOURCING.md](SOURCING.md)); the design part stays LM5069MMX-1 and goes in when it is back. With the -2 fitted, after a U1 fault (a bus short upstream of the ports, or an overload past the timer) the bus comes back by itself about every 63 ms (44-117 ms) once the fault clears, with no reset press. **The heatsink fan (`MF40101V1-1000U-A99`) must be running whenever high-current power is connected:** through continuous retries into a hard short the bank B FETs keep a 19 % SOA margin with fan air and only 5 % without ([LM5069_RETRY.md](LM5069_RETRY.md)). E-stop, loop-open and watchdog behaviour is unchanged: RUN pulls U1's UVLO low and the -2 does not retry while UVLO is low.

1. **GATE: pack-lead inductance and pulse loop resistance.** If the pulse loop measures under 0.05 Ω, rerun schematic/tools/absorber_sim.py with the measured values before powering motors (0.03 Ω puts 8 cans at about 83 V). BAT to P−, with the real pack, BMS and leads. Measure resistance with a pulse (µs scale): the cells' AC resistance is half their DC value. Also measure the **DC pack resistance** for the software current budget. schematic/tools/absorber_sim.py worst corners give BAT 80–91 V with three cans and two D7 diodes; rerun it with the measured values. Over 90 V means more absorber or a faster trip.
2. **BMS close into the absorber.** About 345–395 A peak with the eight 47 µF 80 V cans, above 180 A for 36–52 µs (rev B5; absorber_sim close case). That is under the JBD's 720 A minimum short-circuit level and far shorter than its 200 ms over-current delay. Close the BMS onto a bare board 20 times: it must not trip. **Decided (Joey, 2026-11-07): 10b stays DNP, gated on this test.**
3. **Polarity at the plug** (rev B5). Before the first close, meter the XT90 on the pack harness and on the board pair: BAT on the + contact. Repeat after any harness work.
3a. **Fan running, before the first short-circuit test** (2026-11-10, U1 fitted with LM5069-2). Connect the heatsink fan (buck board J4), power the board, and confirm the fan spins and blows across the heatsink fins before step 4. Every short-circuit test (steps 4 and 13), and every connection of the pack from here on, runs with the fan running. If the fan is not running, disconnect the pack.
4. **Port short** (rev B5). At reduced pack voltage, behind a current-limited source, with drives on the other limbs: short one limb port behind its fuse. The port must latch off (PORT_FLT_N low, its output low), the banks must stay closed, and an E-stop cycle plus reset must clear it. Scope RS1 and the port shunt.
5. **Drive bus bleed.** After a stop, time VBUS from 54 V to 3 V with all drives connected. Over 30 s: fit the DNP VBUS bleeder (R63) at a value chosen from the measured capacitance.
6. **Converter start.** Scope U7's start into the buck board at `36 V / 1 A` (Wanptek CC/CV) and `54.6 V`: U7 must reach PGD inside its 4.7 ms (`100 nF` C19) timer, then `buck12` starts in FPWM (`SYNCIN = VCC`). Verify `VCC` (`TPV8`) sits at **`~9.8–10.8 V`** (`7.5 V` means `D2` or `R19` is open; continuously clamped `≤ 11.6 V` up to `19.9 V` back-feed by `100 Ω 0.75 W` `R19` `CRCW1206100RFKEAHP` + `11 V` `D6` `BZG03C11-M3-08`, keeping `D2 ≤ 83.5 mA`, `R19 ≤ 0.70 W`, `D6 ≤ 0.89 W`). Verified by `buck12/tools/bode_buck.py`: `PM ≥ 55.3°`, `GM ≥ 15.7 dB` across `0.1–12 A` (confirm with load step 1 → 5 A on bench). Steady load: FETs and inductor under 100 °C on the central `40 × 57 × 3 mm` Al heat spreader (`0.5 mm` TGP 3000 pad, mounted **J1 UP**).
7. **Servo back-feed.** Back-drive the neck and jaw servos by hand as fast as they go, with buck U3 on and then off, and scope +12V and SPARE_SW on the buck board. +12V must stay under 13 V. `D7` (on `U3`) and `D8` (on `U5`) shunt capacitive/inductive reverse discharge (`≤ 1 A` cont / `≤ 3 A` <10 ms; never attach external back-powering supplies to `J5`/`J6`).
8. **Brake resistor thermostats.** With the board running and motors enabled, heat each `67L085` thermostat with a heat gun. The loop must open at **80–90 °C**: RUN drops, both banks open, and the latch stays off until cooled (~55 °C) and reset is pressed.
9. **Brake heat test** (rev B5/B6.1). Run the clamp at 50 W total for 20 min with the real rear Al plate fitted, and log both plate and PETG-CF gusset temperatures. Set the software average cap so PETG-CF stays below 65 °C and plate below 75 °C.
10. **Watchdog** (rev B5/B6.1). **Day-1 bench bring-up requires a `WD_FEED` heartbeat on `J21 pin 7`** (toggle `0/3.3 V` every `≤ 50 ms` from Pi 5, RP2040/Pico, or 555 dongle — without it `U25` `TPS3431` will drop the latch within `310 ms`!). Stop the heartbeat: `RUN` must fall within `270–355 ms` and stay off until reset.
11. **Close order.** Scope RUN, U1 UVLO, FLT_A and GATE at reset (pads on the board). UVLO must not stay above 2.45 V longer than U1's insertion delay before FLT_A goes low.
12. **I²C levels (`100 kHz` max).** Scope SDA/SCL at an INA237 at `100 kHz` with motors and Jetson loaded: `VOL < 0.4 V`, rise time `< 1 µs`.
13. **Scope a 45 A E-stop** and a bus short behind a current-limited source, on BAT and MID, fan running (step 3a). With LM5069-2 in U1 the bus short shows U1 retrying about every 63 ms; remove the short and the bus must come back on its own within one retry period.
14. **Power-fail trip** (rev B5/B6.1). From the Wanptek bench supply into BAT, ramp down slowly and up again: `PWR_FAIL_N` must go low at `31.4 V ± 0.8 V` and release at `34.4 V ± 0.9 V`, measured at **`J21 pin 9`** with the Pi's pull-up fitted. Measure the Pi 5 V drop at 5 A (under 100 mV) at the same time.
15. **RUN FIRST — UVLO leakage, before the first reset (`J24` UNPLUGGED!)** (rev B6). After the flux wash (PRODUCTION_RUN step 5), with **`J24` unplugged** (so `U7`/`buck12` startup doesn't trip the 100 mA limit), connect the Wanptek CC/CV bench supply at **54.6 V / 100 mA limit** into BAT, latch off (no reset pressed): UVLO (`TP12`) must read **under 20 mV** on a 10 MΩ meter. Any reading above 20 mV means leakage under ~2.5 MΩ: wash again and re-test.
16. **RUN SECOND — Heatsink insulation, before the pack/Bosytro (`J24` UNPLUGGED!)** (rev B6). With the 104 mm heatsink fitted (with M3 nylon washers!), from the Wanptek supply at **54 V / 100 mA limit** into BAT, latch off: `TP17` must read **under 1 V** to GND. Over 1 V means a leak under ~5 MΩ from a bare FET pad into the heatsink: power off, lift the heatsink, find the burr, replace the gap pad.

Brake resistor harness (rev B6: `2 × Arcol HS50 10R J` in parallel = `5 Ω` / `11.3 A` / `640 W` burst for Bosytro 48 V regen):
- Each resistor gets its own twisted pair of **18 AWG** silicone wire (`5.7 A` peak per resistor, a few seconds at a time) into a Mini-Fit Jr 2-pin plug.
- +X pair to J3, −X pair to J25 (both on the top edge).
- Each `67L085` (85 °C NC) thermostat on the rear Al plate with 1 × M3, then a twisted 24 AWG pair in series in the `J20` NC loop (`43030-0007` 20–24 AWG crimps — zero splice!).
- Before first power and at each service, check that both resistors measure **10 Ω each, and 5 Ω across the pair**.

## Accepted risks and software requirements (rev B6.1)

| Item | Decision | Requirement |
| ---- | -------- | ----------- |
| E-stop control path is one channel. A loop short or RUN shorted to VCTL holds both banks on. | Accepted. The HB2-BS545 NC contact is positive-opening, so a welded contact is covered by the button's mechanism. | None on the board. Keep the loop harness protected. |
| **Heartbeat (rev B6.1)** | The watchdog drops the latch without a heartbeat | **Software: toggle `WD_FEED` (`J21 pin 7`) from the control loop itself, not a PWM peripheral, every 50–100 ms. A falling edge at least every 270 ms.** Stop toggling to drop the motors on purpose |
| **Drive timeout (rev B5)** | Covers a hung Pi between heartbeat edges and any drive that misses a command | **Software: write CanTimeout on every drive (50 ms or less) and read it back before every enable; refuse enable if any drive reads 0 or above the limit. Re-verify after every drive power cycle** |
| **Port faults (rev B6.1)** | A port latches off on its own | **Software: when `PORT_FLT_N` (`J21 pin 8`, `1 kΩ + BAT54S` guarded) goes low, name the port whose output meter reads low (U11 L arm, U13 waist; U12 reads the R arm port input, so the R arm is the one left when the other outputs are up), log it, and tell the operator to fix it before the E-stop cycle and reset that clears it** |
| **Clamp (`5 Ω` parallel, rev B6.1)** takes `11.3 A / 640 W` burst at `56.7 V` (`5.7 A / 320 W` per resistor) | Accepted with `2 × HS50 10R J` + `2 × 67L085` (85 °C NC) + `SK810L` `D4` + `≥ 3.0 mm` brake copper | **Software: cap braking regen and integrate clamp energy using `Energy = clamp duty × VBUS² / 5 Ω`** (with `duty = U17 shunt voltage / 120 mV`). Cap at 30–50 W rolling 60 s average (set from bench heat test) and 3 kJ per burst. On Stage 1 Bosytro tether, use the inline 50 A / 100 V blocking diode so regen stays on `VBUS` and never trips Bosytro OVP |
| **Compute brown-out (rev B5)** | Buck UVLO 27.2 V off, under the worst sag | **Software: total drive current budget = (V_rest − 35 V) / R_pack_measured, tapering as the pack falls. Shut compute down on min cell at or under 3.0 V, filtered pack at or under 38 V, or BMS telemetry lost for more than 5 s** |
| **Power-fail warning (rev B6.1)** | **`PWR_FAIL_N` (`J21 pin 9`)** goes low when `BRK_IN < 31.4 V`; re-arms at `34.4 V` | **Software: Pi GPIO input with a pull-up (10k to 3.3 V or internal), edge-triggered. On assert: stop motors, `sync`, remount read-only, then shut down.** |
| **Hold-up: not fitted (rev B5, 2026-11-08)** | Accepted risk: a sudden total loss (BMS fault trip, plug pulled) gives the Pi no time | Riding through about 250 ms of sync at about 15 W (3.75 J) would need about 69 mF at 12 V (12 V to 6 V), or 3.3 mF on a BAT-fed branch from a full pack down to the buck's 27.2 V UVLO (11 mF from a 38 V pack). The converter side has only about 60 µF, so on a sudden loss PWR_FAIL_N leads the converter dropout by about 70 µs: useless for sync. It's worth it only on a sagging pack. A sudden total loss happens only on a fault, and low battery is handled in software first; ext4 journaling covers the rest |
| Reset can't be blocked by the Pi. | Bank A's short-circuit trip covers a shorted bank B. | **Software: run the self-test before reset and tell the operator not to press reset on a failure.** |
| Pressed input is information only. | | **Software: debounce it.** Configure that GPIO with no pull, and treat it as invalid until configured |
| **Self-test (one window, rev B5)** | Hot FET leakage moves MID by up to about 4 V | **Software: test only with VBUS under 3 V (U12), banks open, at least 5 s after the last stop, and pack at 40 V or more from BMS telemetry. Correct MID for U17's input divider (÷ Rin / (Rin + 33k), Rin calibrated per board). Healthy: corrected MID 0.33 to 0.62 × pack. Within 2 V of pack: A shorted. Under 3 V: B shorted. Anything else fails.** |
| Servo back-feed into +12V | Buck U3 and U5 don't block reverse current; buck C24 and the compute loads take it | **Software: keep the neck and jaw servo current cap, and never back-drive them faster than their rated speed.** |
| Buck U3 is the only break for the neck and jaw servos | Accepted by Joey: the neck never moves fast | None |
| A Q4 or Q5 C–E short makes the latch re-arm on button release without a reset press | Accepted by Joey, alongside the single-channel E-stop path | **Bring-up and periodic test: press, release, and confirm the motors stay off until reset.** |
| Reset needs MID healthy and VBUS under 6–8.5 V | After a stop, reset is blocked until the drives' caps bleed down | **Software/operator: wait for VBUS under 3 V (U12) before pressing reset.** |
| Meters (rev B5: INA237) | Same addresses; 16-bit, no energy accumulator | **Software: L arm 0x40, R arm 0x41, aux 0x43, L leg 0x44, R leg 0x45, SPARE_SW 0x47, waist 0x4C, 12 V 0x4D, MID 0x4F. INA237 register map. Shunts: limbs 2 mΩ, 12 V 2 mΩ, SPARE_SW 5 mΩ (ADCRANGE 1). Dedicate one Pi I²C controller to the board** |
| U1 latches off after a bus peak over 97 A lasting 147–383 µs (with the temporary LM5069-2 it retries about every 63 ms instead) | Software can't see sub-ms peaks | **Drives: set each drive's current and power limits so the sum for everything that can move at once stays at or under 90 A; read them back at startup like CanTimeout** |
| Bus capacitance on the drives | U1 starts the bus at 100–220 V/s; a port starts its limb at about 1 kV/s | **Drive interface requirement: total drive bus capacitance at most 20 mF, and no drive load until the bus is above 45 V** |
| Neck and jaw servos | STS3215 comes in 7.4 V and 12 V versions | **Buy the 12 V version.** |

## Fault decode (rev B5)

| ESTOP_PI_N | PORT_FLT_N | MID (U17, corrected) | VBUS (U12) | Port outputs | Meaning | Action |
| --- | --- | --- | --- | --- | --- | --- |
| low | any | any | any | any | E-stop pressed | Release, then reset |
| high | low | ≈ pack | up | one low | That port tripped (short or overload) | Find the fault on that limb, then E-stop cycle and reset |
| high | high | ≈ pack | low | low | Bank B tripped (U1 latched) | E-stop cycle, then reset; check for a bus fault first. With the temporary LM5069-2, U1 retries by itself about every 63 ms: VBUS pulses until the fault clears |
| high | high | ≈ 0.47 × pack | low | low | Loop open (a thermostat or the harness), watchdog trip, or U8 tripped | The Pi knows if it stopped the heartbeat. Otherwise check both thermostats (wait for under 85 °C) and the loop harness, then reset |
| high | high | under 3 V | low | low | Bank B shorted | Don't reset. Repair |
| high | high | within 2 V of pack | low | low | Bank A shorted | Don't reset. Repair |

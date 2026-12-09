# Power system: production run (Upper-Body rev B6.1 + buck12 rev B6.1)

2026-12-09 (rev B6.1 pre-order audit update). Dedicated **Upper-Body Power Board (45 A continuous, 4 ports: L arm, R arm, waist, aux)**
plus **`buck12` 12 V / 12 A converter & distribution board**, **hand-assembled by Joey** on his **200 × 200 mm, 850 W**
reflow hot plate using **ENIG** bare boards and **`0.12 mm` frameless stencils** (0 DNP paste flashes, ~64% D²PAK tab paste) from JLCPCB. Lower-body / leg power
(100–150 A, AS150) is split onto a separate Lower-Body Power Board at Milestone 5.

## 1. Cost

**First build: one upper-body main board + one buck12 board, with critical spares, 4× cooling fans, 2× 67L085 thermostats, Type 4 paste, and brake resistors**
([kit-first-build.csv](kit-first-build.csv), 151 lines, checked by `bom_check.py`):

| Item | First build (rev B6.1) |
| --- | --- |
| DigiKey (parts + critical spares + Type 4 `TS391AX50` paste + `SMD291` flux + 4× Sunon 40 mm MagLev fans + 2× `67L085` thermostats + 2× `HS50 10R J` + `0440007.WR` 7 A 1206 fuses + soft-term `C1210X105K1RACTU` + Micro-Fit plugs/crimps + `BZG03C11-M3-08` + `CRCW1206100RFKEAHP` + `MBR0520LT1G` + `SMAJ3.3A-TP` + `SMCJ58A`) | ~$281 |
| Mouser (FETs, INA237, Coilcraft inductors, shunts + spares) | ~$136 |
| LCSC (TPS48111, LM5069-2, LM5146-Q1, TPS7A4001, 22 µF caps + spares, incl. duty) | ~$67 |
| **Parts + spares + 4× fans + 2× 67L085 + HS50 10R + paste/flux (`kit-first-build.csv`, 156 rows)** | **~$484** |
| JLCPCB bare boards (5× main `100×170` + 5× buck `60×85`, **6L 2 oz/0.5 oz, ENIG, epoxy-filled & capped vias**, + **2× `0.12 mm` frameless stencils**, shipping & duty) | ~$180–230 |
| Thermal kit (104 × 69 × 36.5 mm Option D heatsink + Bergquist GAP PAD TGP 3000 0.020" + **40 × 57 × 3 mm** central 6061 Al spreader for `buck12`, cut from same 0.5 mm pad sheet) | ~$85–95 |
| Bench power supplies + Stage 1 tether protection (Bosytro 48 V 1200 W PSU + **inline 50 A fuse & 50 A/100 V blocking diode** + Wanptek WPS605H 0–60 V 5 A CC/CV bring-up lab supply) | ~$140–165 |
| Off-board wire/hardware (XT90 pair, 8/16 AWG silicone, **UL1061 thin-wall 18 AWG PVC `OD ≤ 1.85 mm`** + 22 AWG wire, 3× inline MINI 20 A holders, HB2-BS545 E-stop, 16 mm Reset, M3×3.5 standoffs, M3 nylon insulating washers, Micro-Fit/Mini-Fit crimper, MG 419D coat) | ~$125–165 |

**Why ENIG instead of OSP (rev B6):** OSP degrades after ~6 months and multiple heat cycles (reflow + THT + rework + future `LM5069-1` swap). ENIG stays flat and solderable for years on all 5 boards.
**Why `0.12 mm` stencil + Type 4 paste (`TS391AX50`):** Gives area ratio `~0.71–0.74` on the `0.24–0.30 mm` WSON/VQFN/MSOP apertures with zero bridging and requires no refrigeration.

A second set later is about $200 in parts. The 22 AWG heatsink lead comes from wire on hand (the Alpha 3051 spool is $84),
and the conformal coat is bought when the board is ready for it.

**The two-set estimates below were wrong and are kept only as history.** They were made before any cart was priced. The
two-set kit with spares came to $550.37 at DigiKey alone on 2026-11-11, about $830 with the Mouser and LCSC orders and
shipping. No parts total goes in this file again without a per-line live price behind it.

### Two-set estimate of 2026-11-07 (superseded)

| Item | 2 sets |
| --- | --- |
| Board parts for 2 main + 2 buck, cheapest per line (mostly LCSC, the rest DigiKey or Mouser), with spares on cheap parts | about $200 |
| LCSC shipping (Global Direct or DHL) | about $20 |
| US duty on the LCSC share (China origin, about 37.5 %; LCSC ships duty-unpaid) | about $55 |
| Bare boards, JLCPCB: 5 main (100 × 170, 6 layers, 2 oz outer / 0.5 oz inner, OSP, filled thermal vias: **$82.80 quoted 2026-11-09**, 7–8 day build) + 5 buck (60 × 85, 6 layers, 2 oz outer / 0.5 oz inner, OSP, epoxy-filled and capped vias: to quote) | $82.80 + the buck quote |
| 2 frameless stencils (JLC) | about $16 |
| JLC shipping, DHL | about $25–45 |
| JLC prepaid duty (US DDP: 35 % on boards, 90 % on stencils) | about $51–57 |
| **Total, 2 sets** | **about $470–515** |
| Heatsink kit, thermal option D (chosen; [THERMAL_OPTION.md](THERMAL_OPTION.md)): 120 × 69 × 36 mm extruded heatsink (no cut), one 8 × 16 in sheet of Bergquist GAP PAD TGP 3000 0.020 in for both sets (about $60, to confirm in the cart; it replaces the unrated pad), 2 × M3, 2 sets ([THERMAL_OPTION.md](THERMAL_OPTION.md) "Parts": $20–28 + $60 + $1) | about $81–89 |
| Conformal coat (Joey chose coating, 2026-11-09): MG Chemicals 419D acrylic, 55 mL brush bottle, enough for both boards; Kapton tape for masking | about $10 |
| Tools (section 6), one-off | about $110–200 |

**Why this is above the $370–470 estimated earlier:** US duty adds about $105–115 across parts, boards and stencils. JLC's
free ENIG finish ended in July 2026, and 2 oz copper costs extra. Without duty the total is about $365–400. Since
2026-11-09 the main board is 6 layers with 2 oz outer copper (Joey picked it over 1 oz plus copper bars), about $14 under
the 4-layer 2 oz board (JLC quotes, qty 5: 4 layers 2 oz outer $96.47, 4 layers 1 oz $57.67, 6 layers 1 oz $44.00,
6 layers 2 oz outer $82.80).

**The other part-buying routes, 2 sets:**

| Route | Parts landed | vs cheapest |
| --- | --- | --- |
| (C) cheapest per line, LCSC first | about $275–300 | – |
| (B) LCSC for commodity parts + DigiKey for ICs | about $280–300 | about the same |
| (A) everything from DigiKey (one shipment, no duty, $8.49 shipping) | about $375 | **about $80–95 more**, and 6 IC lines are out of stock at DigiKey today (INA237, both LM5069, TPS7A4001, TPS3431, LM5146) |

**Recommendation: route B or C.** The split saves more than the $25 threshold, and DigiKey can't supply six of the ICs
right now anyway. Where both have stock, buy the ICs from DigiKey (no duty, genuine TI) and everything passive from LCSC.

**Levers settled in rev B6.1:**
- Both boards are **6 layers, 2 oz outer / 0.5 oz inner, ENIG** (switched from OSP in rev B6 for multi-year solderability and rework durability; epoxy-filled and capped vias are JLC's 6L default).
- PCBWay is about 1.5–2.5 × JLC for 4–6 layer 2 oz boards (estimate, section 5). JLC is the pick.

## 2. Boards in the run

| Board | Status | Size | Stackup | Parts per board |
| --- | --- | --- | --- | --- |
| **Main power board** ([power_board_revb](schematic)) | rev B6.1 upper-body (45 A, 4 ports): schematic ERC clean, 0 open, `verify_board.sh` PASS, order package (0 DNP paste flashes) + `iBOM` in [fab/](fab/README.md) | 100 × 170 mm | 6 layers, 1.6 mm, 2 oz outer / 0.5 oz inner, **ENIG**, **every via epoxy-filled and capped** (section 8, step 3) | [bom-rev-B.csv](bom-rev-B.csv) |
| **12 V buck and 12 V distribution** ([buck12](buck12), LM5146, 12 A; rev B6.1) | rev B6.1: FPWM (`SYNCIN=VCC`, Bode PM ≥ 55.3°), schematic ERC clean, `check_buck.py` PASS, `verify_buck.sh` PASS, order package (0 DNP paste flashes) + `iBOM` in [buck12/fab](buck12/fab/README.md) | 60 × 85 mm | 6 layers, 1.6 mm, 2 oz outer / 0.5 oz inner, **ENIG**, **every via epoxy-filled and capped** | [buck12/bom-buck12.csv](buck12/bom-buck12.csv) |

Not in the run:
- **DVE adapter:** dropped. Since split S1 the buck board carries the 12 V distribution and J24 carries I2C and SP_EN, so the DVE no longer drops in.
- **Pack sense board:** dropped; the BMS sits on the pack.
- **Rev A logic board:** its functions are all on the main board.
- **Arm junction boards:** ruled out.

Both boards are ordered as **two separate designs in one JLC order**, not one panel, so each can be re-spun alone.

## 3. Hand-assembly design rules (applied 2026-11-07)

- **No 0402 parts.** Every resistor and capacitor is 0603 or larger (78 parts moved up from 0402).
- **One part per value and size.** Capacitor value strings are consolidated, e.g. one 100 nF 50 V X7R 0603 line instead of
  four, so the kit has fewer lines.
- **Leadless packages that stay** (no leaded package exists in the family):

| Part | Package | Why it stays | Fit |
| --- | --- | --- | --- |
| TPS259541 (buck U3, U5) | WSON-8 2 × 2 mm, 0.5 mm pitch | the TPS2595 family is DSG-only | hot plate; the hardest part in the run, place it with tweezers under magnification |
| TPS3431S (U25) | VSON-8 3 × 3 mm, 0.65 mm | DRB is its only package | hot plate |
| LM5146 (buck U1) | VQFN-20 3.5 × 4.5 mm | RGY is its only package | hot plate; the buck board is the practice run |
| BSC040N10NS5 / BSC070N10NS5 | SuperSO8 (leads visible) | low-inductance power stage | hot plate |
| TPS7A4001 (U2) | HVSSOP-8 with exposed pad | leaded already | hot plate |

- **Fine-pitch leaded ICs are already in their most hand-friendly packages:** LM5069 (MSOP-10, its only package), INA237
  (VSSOP-10), TPS48100/TPS48111 (VSSOP-19). Inside the U1, U2 and U7 footprints the narrowest pad-to-pad gap is 0.2 mm
  (TI's land patterns, 2026-11-10); that is footprint geometry, not a package choice.
- **Probe pads added** on BAT, SW_D, ABS, CL_D, V_L1–V_L3, PORT_FLT_N, WDO_N and +3V3_PI, on top of the existing GATE,
  GATE_A, UVLO, FLT_A, VCTL, RUN, VBUS, BRK_IN and MID pads and the three GND loops.
- **Thermal relief:** solid connections only where current needs them (the power pads, the FET tabs, the pigtail and pack
  pads); every small-signal pad on a pour gets thermal relief, so it reflows and reworks normally.
- **Every SMD part survives a full hot-plate reflow.** The EEH-ZC/ZA hybrids, the Chemi-Con MVH can, the XAL inductors, and the shunts
  are all reflow-rated. All connectors (`J20`/`J21`/`J24`/`J1–J6` Micro-Fit 3.0 `43045-*12` and `J3`/`J25` Mini-Fit Jr vertical PTH headers), the Keystone
  3568 fuse holder, the pigtails, and the 8 AWG pack pair go on afterwards with the iron.

## 4. Kit list

The first build is bought from [kit-first-build.csv](kit-first-build.csv): one main + one buck board, **156 lines (~$484)**, with the
seller, the quantity to buy and the line cost (section 1). The two-set kit below stays as the reference for a second set.

[kit-2sets.csv](kit-2sets.csv) lists every fitted line for 2 main + 2 buck boards, plus the assembly parts (plugs, crimps,
the heatsink lug and its lead): **199 rows**, counting spares. Spares, for a first hand build:
- at least 4 on every 0603, 0805 and 1206 resistor and capacitor, small diode, SOT-23 part and 1206 fuse (the 0.1 %
  resistors keep 2);
- 2 on the 1210 capacitors, the 47 µF cans, the SK810L diodes, the F2 blade fuse, the GND test loops and the WSON eFuses
  (TPS259541, the hardest part to place);
- 1 on the other parts that are easy to damage or misplace and cost under $5 for the spare: D1, D4, the 2010 and 2512
  resistors, the 2 mΩ and 5 mΩ shunts, the buck cans C2 and C24, the SuperSO8 FETs, a Micro-Fit header, TLV1805, TPS3431S
  and TPS7A4001.

Six lines whose spare costs about $5 each carry spares too (2026-11-11): 2 IPB017 FETs, 2 INA237, and 1 each of
TPS48111, TPS48100, LM5069-2 and LM5146. The inductors, RS1 and the other connectors get none. The off-board parts (BMS, Class T fuse, brake resistors, thermostats, harness) are in the pack
plan and REVB5_CHANGES.

**Part numbers fixed** (2026-11-07, schematic and BOM updated):

| Was | Problem | Now |
| --- | --- | --- |
| TPS48111AQDGXRQ1 | not orderable | TPS48111**L**QDGXRQ1: TI's only orderable TPS48111-Q1 code (datasheet ordering addendum), the same device |
| TPS3431DRBR | doesn't exist | TPS3431**S**DRBR |
| WSK2512R0050FEA (5 mΩ) | wrong Vishay code | WSK2512**5L000**FEA |
| WSK25121L500FEA (1.5 mΩ, 6 ports) | not stocked, and WSK2512 is only 1 W (about 26 A continuous at 1.5 mΩ) | **Bourns CSS2H-2512K-2L00F, 2 mΩ, 5 W at 70 °C**, on the same split-pad Kelvin land. Thresholds kept: RISCP 3.4k → 4.64k (about 40 A short circuit), RIWRN 26.1k → 20k (30 A overload). port_sim: 0 bank trips; latch_sim 0 fails |
| CSS4J-4026R-L500F | it's a Bourns part | text only |
| XAL7030-222MEB | obsolete | XAL7030-222MEC |
| Mini-Fit "5566-02A" | series code | order Molex 39-28-1023 (footprint unchanged) |
| 0466xxx.NR fuses | LCSC carries .NRHF | either is fine |

Biggest lines (2 sets, cheapest source):
- 16 × IPB017N10N5LF: about $51 (LCSC/Rochester) vs $88 at DigiKey.
- 26 × EEH-ZC1K470P: about $13–16 (LCSC) vs about $25.
- 12 × INA237: about $22 (LCSC).
- TPS48111 × 6 + TPS48100 × 2: about $31 + $9.
- 2 × XAL1010-682: about $14 (Mouser).

## 5. Bare boards and stencils, fab comparison (qty 5 each, estimates)

| Fab | Main 100 × 170 (6L 2/0.5 oz OSP since 2026-11-09; this table was for 4L 2/1 oz ENIG) | Buck | Stencil | Shipping to US | Duty |
| --- | --- | --- | --- | --- | --- |
| **JLCPCB** | about $70–100 (2/2 oz on JLC3313: $90–130; 1/0.5 oz: $35–45) | about $45–65 | frameless about $7–9, framed $15–20 (+$15–30 shipping) | DHL about $25–45 | DDP prepaid: 35 % boards, 90 % stencils |
| PCBWay | about $120–180 | about $80–110 | frameless $15–20, framed $25–35 | DHL about $25–40 | duty on arrival |
| Elecrow / AllPCB | no published 4-layer pricing | | | | |

Sources: [JLC copper options](https://jlcpcb.com/help/article/jlcpcb-copper-weight),
[JLC US tariff FAQ](https://jlcpcb.com/help/article/us-tariff-policy-faq) (updated 2026-10-29),
[DigiKey shipping](https://www.digikey.com/en/help-support/delivery-information/delivery-time-and-cost),
[LCSC duties](https://lcsc.com/faqs/shipping-delivering/customs-duties-taxes). The tariff rates (37.5 % aggregate
Section 301 on China-origin goods, de minimis suspended) come from a secondary source; confirm them at checkout. JLC's
online quote tool couldn't be run from here, so run it before ordering.

**Stencils:** frameless, one per design. Tape the stencil down with the spare bare boards around the target board as
height shims.

## 6. Tools

Joey has a good iron with many tips and a low-power hot-air gun. To buy:

| Tool | Pick | About |
| --- | --- | --- |
| **Hot plate** (owned by Joey) | **200 × 200 mm, 850 W** reflow hot plate (easily fits both 100 × 170 mm main and 60 × 85 mm buck12) | owned |
| **Bench bring-up supply** (mandatory before pack/Bosytro) | **Wanptek WPS605H (0–60 V, 5 A CC/CV)** — current-limited to 0.1–0.5 A for safe first power-on | ~$55–65 |
| **Stage 1 main 48 V PSU + tether protection** | **Bosytro 48 V 1200 W (25 A)** + **inline 50 A ANL/MIDI fuse + 50 A / 100 V blocking diode** (e.g. MBR60100PT or 50 A ideal-diode module) in the XT90 lead — protects unfused BAT MLCCs and isolates the PSU from 56.6 V regen clamp pulses | ~$80–95 |
| **Day-1 `WD_FEED` heartbeat source** | **Raspberry Pi 5** (or temporary 3.3 V MCU / Pico / 555 dongle toggling **`J21 pin 7`** at `10–20 Hz`, falling edge `< 270 ms`) — required on Day 1 to close Bank B (`U25` `TPS3431` watchdog is live!) | owned / ~$5 |
| **Micro-Fit 3.0 & Mini-Fit Jr crimper** | **Engineer PA-09** or **IWISS IWS-2820M** (open-barrel crimper for Molex `0430300007`/`0430300038` + `39-00-0038`; pair with **UL1061 thin-wall 18 AWG PVC `OD ≤ 1.85 mm`** for `0430300038`) | ~$25–45 |
| **Solder paste** | **Chip Quik `TS391AX50` (Sn63/Pb37, no-clean, Type 4, thermally stable)** — melts 183 °C, peaks 210–225 °C | ~$19 |
| Gel flux | no-clean tacky gel flux (e.g. Amtech NC-559 class) | $10 |
| Tweezers | fine, straight and curved, ESD-safe | $10 |
| Kapton tape | 10–20 mm | $5 |
| Squeegee / old card, IPA, brush, magnifier or loupe | | $10 |
| Thermocouple multimeter probe (check the board top, not the plate setting) | | $10–15 |

**Paste: leaded Sn63/Pb37, not low-temperature SnBi.**
- SnBi (138 °C) would make reflow on a heavy board much easier.
- But SnBi joints are brittle and creep at elevated temperature, and this board's FET tabs and shunts run at 70–100 °C on a
  vibrating robot.
- Sn63/Pb37's 183 °C melt is still easy on a 200 × 200 mm hot plate.

## 7. Assembly procedure (per board)

Work on the buck board first; it's the practice run. Inspect and test between every step.

**A. Buck board (warm-up)**
1. Clean the bare board with IPA. Tape the stencil over it, with spare boards around it as shims. Print paste in one firm
   pass, then lift the stencil straight up. Check every pad has paste and none bridged; reprint if not.
2. Place parts with tweezers, smallest first: LM5146, the two TPS259541 eFuses and the two INA237 meters, then the
   resistors and capacitors, the SuperSO8 FETs, the diodes, the WSK2512 shunts, and the inductors and the cans last.
3. Reflow on the hot plate:
   - preheat at 150 °C for 90–120 s;
   - then set about 235–245 °C until the paste around the largest part goes shiny (the thermocouple on the board top
     should read 210–220 °C);
   - hold for about 30–45 s, then slide the board off onto a metal surface to cool.
   - Don't nudge anything while it's molten.
4. Inspect under magnification: bridges on the LM5146 and the INA237s, the WSON eFuses' side fillets, tombstoned 0603s. Fix with gel flux and the iron, or the
   hot-air gun for the QFN.
5. Hand-solder **J1–J6** (`43045-*12` vertical PTH Micro-Fit 3.0 headers — `1.02 mm` drill pins!) after the board has cooled, clamped in a PCB vise or elevated on M3 standoffs (**never flat on the hot plate once THT tails stick through the bottom**). Use a chisel tip at ~350 °C with flux.
6. Test `buck12` standalone on the **Wanptek 0–60 V CC/CV supply** before plugging into the main board:
   - meter for shorts VIN–GND and VOUT–GND;
   - **jumper J1 pin 5 (`ON/OFF`) to GND** (with pin 5 open the converter is held off by design);
   - set Wanptek to **32.0 V and 0.5 A current limit** (above the 30.2 V UVLO-on threshold and above the ~0.4–0.5 A soft-start peak), then ramp to **48.0 V** and **54.6 V**: verify `+12.0 V` out with no load and `VCC ≈ 9.8–10.8 V` on `TPV8` (`7.5 V` = `D2`/`R19` open; `100 Ω 0.75 W` `CRCW1206100RFKEAHP` + `BZG03C11-M3-08` 11 V SMA Zener);
   - step load 1 A → 5 A (check ripple `< 100 mV` and thermals with the **`40 × 57 × 3 mm` central Al spreader + `0.5 mm` TGP 3000 pad** attached — mounted **J1 UP**, clears all 24 `J1–J6` PTH tails by ≥ 4.1 mm).

**B. Main board**
1. Clean, print paste with the main stencil (rev B6.1 stencil has **0 DNP paste flashes** and ~64% reduced D²PAK tab paste), inspect.
2. Place in groups and check each group against the placement print before moving on:
   - the fine-pitch ICs (TPS3431, TPS48100/TPS48111, INA237, LM5069, TPS7A4001);
   - the 0603 passives, block by block;
   - SOD/SOT parts;
   - shunts, D2PAK-7 FETs, SMC diodes;
   - the cans last.
3. Reflow: the same profile, with a longer preheat (2–3 min). The 6-layer board with 2 oz pours lags the plate: watch the
   paste around the D2PAK tabs and the cans, not the plate reading.
4. Inspect all the fine-pitch ICs, the VSON watchdog (look at the side fillets) and the FET tabs (solder flowed out to the
   pad edge). Rework with flux and the iron, or the hot-air gun.
5. Wash off the flux (IPA and a brush) around U1, U7, U8 and the latch block, no-clean flux included, and let it dry
   fully (warm air or 30 min). The ESTOP_SAFE nets need clean, dry board: U1 pin 2 (SH_P, 54 V) sits 0.2 mm from pin 3
   (UVLO), and leakage of about 0.44–0.57 MΩ there closes bank B by itself (UVLO 33k to GND plus U1's 21 µA hysteresis
   sink against 54.6–57.5 V). Inspect the gap under magnification: no residue, no solder whisker. An unpowered ohmmeter
   check can't see it in-circuit (UVLO has 33k to GND and SH_P about 50 kΩ to GND through the MID bias and the absorber
   bleed), so the leakage check is powered: bring-up step 15. The whole-board conformal coat comes after bring-up
   (step 10).
6. Through-hole parts — **DO NOT lay the board flat on the hot plate once any THT leads protrude!** Mount the board in a PCB vise or on four M3 standoffs suspended ~10 mm above the preheater (air preheat to ~100–120 °C) and use a high-mass iron (≥ 100–150 W chisel tip):
   - Vertical PTH headers (`J20`, `J21`, `J24` Micro-Fit `43045-*12`, `J3`/`J25` Mini-Fit Jr) and the `F2` Keystone 3568 blade fuse holder;
   - 16 AWG limb pigtails (`J8`, `J9`, `J10`), tinned first, large chisel tip at ~370 °C;
   - the 8 AWG pack pair (`J1`) last, largest chisel tip at ~400 °C (pre-tin the 4.5 mm hole and 8 AWG strands separately, heat pad + wire together until solder wicks through both sides).
7. Cable ties through the tie holes; clean flux again.
8. Heatsink (rev B6.1 compact Option D: **104 × 69 × 36.5 mm**, `Y_fp = 207..311`, clearing `F2` live pins by `8.0 mm` and `J20`/`J21` PTH pins by `11–25 mm` — **zero THT pins under the heatsink**): drill 2.5 mm and tap M3 at **`7.0` and `79.0 mm` from the bottom end** on the center line (matching `HS2` at `Y_fp = 214` and `HS1` at `Y_fp = 286` — `72.0 mm` pitch), deburr both faces and holes. Cut Bergquist GAP PAD TGP 3000 (0.020 in / 0.5 mm) to `104 × 69 mm` in one piece (cut the `40 × 57 mm` `buck12` pad from the same sheet), mount with **2 × M3 × 12 stainless screws + M3 nylon insulating washers** (never bare metal washers over the `HS1 R = 3.6 mm / HS2 R = 5.0 mm` keep-outs!), snug (~0.5 N·m), with Molex `0190700009` ring terminal under `HS2` tied to `J27` (wire `W24`).
9. Bring-up strictly in the **rev B6.1 safe order** ([REV_B_PARTS.md](REV_B_PARTS.md)): **Step 15 (UVLO leakage, `J24` unplugged, Wanptek 54.6 V / 100 mA) → Step 16 (heatsink insulation TP17, `J24` unplugged, 54 V / 100 mA) → Step 3 (XT90 polarity check) → Step 3a (40 mm heatsink fan running on torso fan ledge!) → Step 1 (with `WD_FEED` 10–20 Hz heartbeat on `J21 pin 7`!) → Step 2 → …**. Never connect the Bosytro 48 V PSU (which MUST have its inline 50 A fuse + 50 A/100 V blocking diode installed and OVP bench-checked) or battery pack until steps 15, 16, 3, and 3a pass!

   **U1 is fitted with LM5069MM-2/NOPB (auto-retry), a temporary fit decided 2026-11-10:** the latch-off LM5069-1 has no authorised stock ([SOURCING.md](SOURCING.md)); the design part stays LM5069MMX-1 and goes in when it is back. With the -2 fitted, after a U1 fault (a bus short upstream of the ports, or an overload past the timer) the bus comes back by itself about every 63 ms (44-117 ms) once the fault clears, with no reset press. **The heatsink fan must be running whenever the pack is connected:** through continuous retries into a hard short the bank B FETs keep a 19 % SOA margin with fan air and only 5 % without ([LM5069_RETRY.md](LM5069_RETRY.md)). E-stop, loop-open and watchdog behaviour is unchanged: RUN pulls U1's UVLO low and the -2 does not retry while UVLO is low. Before the first short-circuit test (REV_B_PARTS step 4) the fan is checked running (REV_B_PARTS step 3a).

Hot air is for rework only (removing or reseating a part). Joey's low-power gun can't reflow the 2 oz board by itself.
10. **Conformal coat, after bring-up passes** (Joey's decision, 2026-11-09; the board is laid out for it: IPC-2221B
    51–100 V coated assembly spacing (A5/A7) is 0.13 mm, used as 0.2 mm between 54 V domains, against 0.6 mm bare; [LAYOUT_RULES.md](LAYOUT_RULES.md) "Clearance"). Bring-up runs uncoated so
    every pad stays probeable and reworkable. Then: wash and dry again (IPA, warm air), mask the Micro-Fit and Mini-Fit
    headers, the F2 fuse holder, the pigtail and pack solder joints' contact faces, every test
    point, the M3 and heatsink holes and the bottom copper under the heatsink pad. Brush or spray an acrylic conformal
    coat (MG Chemicals 419D class), two thin coats, cure per the datasheet, inspect under UV. After coating, rework means
    stripping the coat locally and recoating.

## 8. Order checklist

1. The thermal option is decided ([THERMAL_OPTION.md](THERMAL_OPTION.md)), main board placed and routed and DRC
   clean, and the buck board laid out and DRC clean.
2. Part numbers fixed (section 4) and the BOM regenerated; kit CSV regenerated with suppliers chosen per route B/C.
   **Joey prefers one source for all board parts:** re-check DigiKey stock for the 6 ICs out of stock on 2026-11-07
   (INA237, LM5069-1/-2, TPS7A4001, TPS3431S, LM5146). U1 is ordered as LM5069MM-2/NOPB for now (Mouser, or LCSC
   C2653582), 4 for two sets with U7 plus 1 spare; order 2 LM5069MM-1/NOPB and swap U1 when it is back in stock. If they're back, order everything from DigiKey (route A) and
   accept the about $80–95 premium; otherwise DigiKey for everything it stocks plus one LCSC order for the rest.
3. JLC quote for both designs + **`0.12 mm` frameless stencils**: main (`100×170 mm`) and buck (`60×85 mm`), both **6 layers, 1.6 mm, 2 oz outer / 0.5 oz inner, ENIG, epoxy-filled and capped vias (via-in-pad)**.
   **Main board & buck board, on the order form, every time (the Gerbers don't carry it):**
   - **Via covering: "Epoxy Filled & Capped" (IPC-4761 type VII), for all vias.** Both boards have hundreds of vias in pads (under the 8 main FET tabs, in `buck12` `U3`/`U5` exposed pads, and in the bare heatsink pads on the bottom). Unfilled, they wick solder out of the tab joints on the hot plate and leave open holes under the gap pad. All vias are ≤ 0.5 mm (0.3/0.4/0.5 mm), inside JLCPCB's 6-layer epoxy-fill-and-cap range.
   - Outer copper **2 oz**, inner **0.5 oz**; surface finish **ENIG**; solder mask on both sides with the **8 openings on the bottom (B.Mask)** of the main board left as drawn (they are the heatsink pads, not an error — answer "keep as designed" if JLC asks).
   - **Minimum spacing:** JLC's capability page gives 0.2 mm (8 mil) track and space for 2 oz outer copper. The board
     meets it everywhere: its narrowest track and its smallest gap are both 0.2 mm (the pads of U1, U7 and U2 are at
     TI's land-pattern widths; [LAYOUT_RULES.md](LAYOUT_RULES.md), "Clearance").
4. The big review on the routed boards (Fable plus several Opus). Fix everything blocking.
5. Gerbers, drill files, the paste layer, the position file and the BOM files are in [fab/](fab/README.md), written and
   checked by schematic/tools/fab_package.sh; run it again after any board change (verify_board.sh fails if the package
   is older than the board). Open the zip in the fab's preview; check the polarity of every diode, can and IC in the 3D view.
6. Order the boards, the parts (LCSC + DigiKey), the tools, and the off-board parts (pack plan, REVB5_CHANGES), so they all
   arrive together.

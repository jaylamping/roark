# Power board rev B: thermal option (FET cooling)

> **Rev B6.1 Upper-Body Update (2026-12-09):** Because leg ports `L5`/`L6` (`Q19`/`Q20`) are split onto the future Lower-Body Power Board, the Upper-Body rev B6.1 board is rated **45 A continuous** with **8 bare L6 heatsink pads** (`Q8, Q9, Q1, Q2, Q15–Q18`) and uses a compact **104 × 69 × 36.5 mm** Option D heatsink (`Y_fp = 207..311`, `HS1` at `(0, 286)` / `HS2` at `(0, 214)` — `72 mm` pitch, drills at `7.0 / 79.0 mm` from bottom end, `R = 3.6 / 5.0 mm` copper keep-outs + **M3 nylon insulating washers**). This opens an **8.0 mm** clearance gap to `F2`'s live 54 V blade-fuse pins (`Y_fp = 319`) and `10.3–24.3 mm` to `J21`/`J20` (zero THT pins under heatsink). Measured upper-body drive capacitance (`5× RS03 + 4× RS02 + 2× RS00`) is **3.72 mF** (`3.95 mF` with board caps, `~5.0 mF` worst case vs `9.4 mF` Bank B DC SOA ceiling — `1.9×` margin). `buck12` rev B6.1 adds a central **`40 × 57 × 3 mm` 6061-T6 aluminum spreader** (`0.5 mm` TGP 3000 pad, 20% compressed; mount **J1 UP**) clearing all 24 `J1–J6` PTH pin tails by `≥ 4.1 mm`.

2026-11-07. Joey (17:34Z): uncomfortable using the PCB as the heatsink; fine with heatsinks, bus bars and separately cooled
paths; will place the power hardware in the torso's upper cavity himself (the 24 mm envelope is no longer a constraint).
This page compares the options and recommends one. **Chosen: option D (Joey, decision card 2026-11-07 19:39Z).** The layout
has carried it since stage 1 (via arrays, bare L6 pads, HS1/HS2); the parts are below under "Parts (chosen)".

## Recommendation

**Keep the D2PAK-7 IPB017N10N5LF FETs on the board, and take their heat out through the back of the board into one finned
aluminium heatsink (option D).** The board copper then only carries current, and the heat goes into a separate,
air-cooled heatsink.

Why not through-hole FETs:
- **Bank B is the soft start for the whole motor bus.** Its FETs run in linear mode at about 2 A and 54 V for 0.25–0.55 s
  (gen.py block 3: bus ceiling 9.4 mF at the 2.06 A hot DC SOA line).
- **Every TO-220 and TO-247 trench FET checked holds only 0.2–2 A at 50 V DC** (datasheet SOA graphs, table below).
  IXYS's linear "L2" parts can do it, but at 11–18 mΩ, $12–36 each and 44-week lead times. They would need a hybrid:
  an L2 soft-start FET in parallel with low-Rds trench FETs and a second gate drive, which adds new fault modes.
- The IPB017N10N5LF is Infineon's linear-mode ("LF") part. It is the one FET checked that covers all the duties: soft start,
  1.7 mΩ conduction and the port short-circuit pulse.

Option D, against the current board:
- **Same parts, same circuit and the same simulations.** It adds a heatsink, a thermal pad and two screws.
- About $25 per set.
- **Junction temperature at 60 A: about 75–80 °C** with fan air, against about 90–100 °C (estimate, unverified) from the
  board copper alone.

## The duties

| FET | Duty | What decides the part |
| --- | --- | --- |
| Bank A (2 in parallel) | switch, 30 A each continuous; opens on a bus short (trip cuts 350–890 A) | Rds(on), avalanche |
| Bank B (2 in parallel) | **soft start of the whole bus**: linear mode, about 2 A at up to 54 V for 0.25–0.55 s; then a switch at 30 A each | **DC SOA at 50 V** and Rds(on) |
| Ports (3 fitted) | a switch (the port turns on while the bus is still low and its output follows the bus); hard short 0.9–1.4 kA for under 2.4 µs (port_sim) | IDM / short-pulse SOA, Rds(on) |
| Q7 (12 V buck breaker) | LM5069 power-limited start into about 60 µF, 12 A | short SOA (1–10 ms) |
| Q6 (brake clamp) | about 6 A on/off into 10 Ω | anything |

## Through-hole FET survey (datasheets read 2026-11-07; SOA read off the graphs, ±20 %)

| Part (package) | Rds max 25 °C | ×100 °C | IDM | SOA at 50 V: 100 µs / 1 ms / 10 ms / DC | Fits |
| --- | --- | --- | --- | --- | --- |
| IRFB4110 (TO-220) | 4.5 mΩ | 1.5 | 670 A | 55 / 15 / 1–2 / 1 A | Q6; too lossy for the banks (6.1 W at 30 A) |
| IRFP4468 (TO-247) | 2.6 mΩ | 1.6 | 780 A | 47 / 6 / 1.4 / 0.3 A | bank A only |
| IPP023N10N5 (TO-220) | 2.3 mΩ | 1.5 | 480 A | 28 / 2.5 / 0.7 / 0.2 A | bank A only |
| TI CSD19536KCS (TO-220) | 2.7 mΩ | 1.45 | 400 A | 60 / 13 / 4 / 2 A | bank A, Q7 |
| onsemi FDP2D3N10C (TO-220) | 2.3 mΩ | 1.4 | 888 A | 60 / 5 / 3 / – A | bank A (2.9 W at 30 A), ports |
| IXYS IXTH110N10L2 (TO-247, linear) | 18 mΩ | 1.7 | 300 A | 220 / 73 / 30 / 12 A | bank B soft start only; 27 W at 30 A |
| IXYS IXTX200N10L2 (PLUS247, linear) | 11 mΩ | 1.7 | 500 A | 350 / 125 / 51 / 21 A | bank B soft start only; 17 W at 30 A, $29–36 |

The two IXYS datasheets are marked "Advance Technical Information".

Datasheets:
[IRFB4110](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irfb4110-datasheet-en.pdf),
[IRFP4468](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irfp4468-datasheet-en.pdf),
[IPP023N10N5](https://web.eecs.utk.edu/~dcostine/ECE482/components/parts/PartsKit/datasheets/IPP023N10N5.pdf),
[CSD19536KCS](https://www.ti.com/lit/ds/symlink/csd19536kcs.pdf), [CSD19535KCS](https://www.ti.com/lit/ds/symlink/csd19535kcs.pdf),
[FDP2D3N10C](https://static.chipdip.ru/lib/865/DOC034865752.pdf),
[IXTH110N10L2](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7125/PdfFile135152.pdf),
[IXTX200N10L2](https://static.chipdip.ru/lib/436/DOC011436468.pdf).

The trench parts' SOA lines fall steeply at 50 V (thermal-instability derating). That is why none of them can hold the
soft start. No through-hole part has an IDM above 888 A, against the port short's 0.9–1.4 kA peak. In a real FET the peak
is limited by the FET's own saturation current. port_sim models the FET as a resistor, so this needs a check on any
part, including the current one (open item below).

## Options

| | 0. Current: D2PAK-7 on 2 oz copper | A. Top-side-cooled SMD (TOLT) + finned heatsink on top | B. TO-220s upright with clip-on heatsinks | C. TO-220s on one bar heatsink + bus bars | **D. D2PAK-7 + finned heatsink under the board** |
| --- | --- | --- | --- | --- | --- |
| Covers the bank B soft start | yes (LF part) | **no verified part**: Infineon's 100 V TOLT parts (IPTC014/015/019N10NM5) are conduction parts with no linear-mode claim | **no** (trench) unless hybrid with IXYS L2 | **no** unless hybrid | **yes** |
| Tj at 60 A, fan air | about 90–100 °C (estimate; needs a coupon or FEM) | about 70 °C (bank A/ports only) | about 50–60 °C | about 65 °C | **about 75–80 °C** (sum below) |
| Heat leaves through | board copper and the air over it | heatsink on top (through an insulating pad: every tab is a different drain) | one heatsink per FET (each one live at drain voltage) | one bar, insulated pads and shoulder washers | one heatsink under the FET zone, through via arrays and an insulating gap pad |
| Inductance | lowest | lowest | +10–15 nH per FET | +10–15 nH per FET + bus bar (about 30 nH) | same as current |
| absorber_sim / port_sim | see below | same as 0 | bank drain into avalanche at 117–127 V; port peak 1.1 kA, 24 mJ | same as B | same as 0 |
| Board copper | 2 oz outer for current and heat | 2 oz outer | 1 oz possible only if every 60 A path is on bars | 1 oz possible with bars | **2 oz outer, 0.5 oz inner** (6 layers since 2026-11-09; for current only) |
| Hand assembly | hot plate | hot plate; flat FET tops are critical | iron for the FETs | iron for the FETs, plus bar work | hot plate (unchanged); heatsink screwed on afterwards |
| Extra cost, 2 sets | – | about $60 (TOLT parts + heatsink) | about $40 (clip-ons; FETs about the same) | about $80 (bar, insulators, bus bars, IXYS L2 hybrid more) | **about $40** |
| Size | board only | +15–25 mm on top | +38 mm on top, wide | bar along one edge, about 150 × 40 × 30 mm | **+25 mm under the board** |

**Hot plate for option C:** still needed. The board keeps WSON, VSON and QFN parts (TPS259541, TPS3431, LM5146 on the buck),
and paste plus a hot plate is the only sane way to fit those. So through-hole FETs don't remove the hot plate.

## Option D in numbers

FET heat at 60 A (Rds at Tj 100 °C, about 1.75 × the 25 °C max):
- banks: 4 × 30² × 1.7 mΩ × 1.75 = 4 × 2.7 W;
- ports: about 2.7 W each at 30 A, about 0.3 W at a typical 10 A;
- worst total under the heatsink: about 16 W.

Path from junction to air for one bank FET:

| Step | K/W | Rise at 2.7 W |
| --- | --- | --- |
| Junction to tab (IPB017N10N5LF) | 0.4 | 1 K |
| Solder + 2 oz pad | 0.1 | 0.3 K |
| 50 × 0.3 mm vias through 1.6 mm (25 µm plating, about 176 K/W each; JLC fills them with resin and caps them, and the resin adds little, so this keeps the unfilled figure) | 3.5 | 9.5 K |
| Bare bottom pad into a 0.51 mm insulating gap pad at 3.0 W/mK: 139 mm² at bank A, 144 mm² at bank B (as generated on the board; the 15 × 15 mm first planned would be 0.75 K/W) | 1.2 | 3.3 K |
| **Junction to heatsink** | **about 5.2** | **about 14 K** |

The heatsink takes all 16 W: about 1.5 K/W with fan air → +24 K. Ambient inside the torso is taken as 40 °C. So
**Tj ≈ 40 + 24 + 14 ≈ 78 °C**. The board copper still spreads and sheds some heat in parallel, so this is the pessimistic
side. Without fan air, the heatsink (about 3 K/W natural, +48 K) gives about 102 °C, still under 125 °C. A port FET at
30 A has a 112 mm² pad (1.5 K/W, 5.5 K/W in all, 15 K): about 79 °C with fan air and 103 °C without.

Layout for D (done since stage 1):
- 50 vias per tab, at the pad edge and under the tab, filled and capped (free at 6 layers) so they don't wick solder on
  the hot plate; the gap pad insulates them on the bottom.
- Bare bottom copper (solder mask off, **ENIG**) under each FET (8 pads on upper-body rev B6.1: `Q8, Q9, Q1, Q2, Q15–Q18`): the 15 × 15 mm square cut down to the FET's own drain copper (`schematic/tools/heatsink_pads.py`).
- Two M3 holes for the heatsink, **`HS1 (0, 286)`** (`R = 3.6 mm` keep-out = `2.0 mm` radial copper clearance) and **`HS2 (0, 214)`** (`R = 5.0 mm` keep-out), non-plated with a copper keep-out around each; use **M3 nylon insulating washers** under both screw heads and punch `Ø3.5 mm` screw clearance holes in the `0.51 mm` gap pad. Mount the `J27` ring lug under **`HS2` ONLY** (never `HS1`).
- **No THT pins inside the heatsink footprint (enforced by `verify_board.sh` `tht_heatsink` check):** on rev B6.1, the compact `104 × 69 mm` heatsink sits at **`X = ±34.5, Y_fp = 207..311`** (`page Y = 129..233`). `F2` pins start at `Y_fp = 319` (`8.0 mm` clear), `J21` pins sit at `Y_fp = 192.9..195.9` (`≥ 11.0 mm` clear), and `J20` pins sit at `Y_fp = 178.9..181.9` (`≥ 25.0 mm` clear).

## Insulation under the heatsink

The ten bare pads are on eight nets: SW_D (bank A's two tabs, at the pack's 54 V), MID (bank B's two) and the six port
drains (each at VBUS behind its 2 mΩ shunt). The rest of the bottom under the heatsink is under solder mask. The gap
pad is the only insulation between a bare pad and the aluminium.

- **Pad:** Henkel Bergquist GAP PAD TGP 3000 (Gap Pad 3000S30), 0.020 in (0.51 mm), cut in one piece. Its breakdown is rated over 3000 Vac
  (ASTM D149) against 54 V working and at most about 85 V in a bank trip, and its fiberglass carrier resists
  puncture and tearing. The requirement for any substitute: a breakdown voltage of at least 1 kV stated on its
  datasheet at the thickness used, a reinforced carrier, 3 W/mK or better at 0.5 mm. Confirm the figure on Henkel's
  current datasheet when ordering (the values here are from Bergquist's typical-properties sheet and Henkel's product
  page).
- **Before assembly:** deburr the heatsink's face and the two tapped holes, wipe both faces, look at the ten pads for
  solder spikes or raised via caps. A burr is what punctures a pad.
- **What one puncture does:** the heatsink takes that pad's potential. Nothing else happens, and nothing shows it.
  A second puncture under a pad of another net joins the two through the aluminium: SW_D to MID bridges bank A,
  MID to a port drain bridges bank B, SW_D to a port drain bridges both banks and U1.
- **Heatsink potential: tied to GND through 100 kΩ, with a test point (on the board since 2026-11-10).** R139
  (100 kΩ, 1206, 200 V working voltage; 54 V across it is 29 mW against 250 mW) joins the net HSINK to GND; TP17 is
  the test point; J27 is a solder pad (0.9 mm hole) for a 22 AWG wire to a ring terminal (Molex 19070-0009, M3) under one heatsink
  screw. All three sit
  just south of the heatsink's edge (page Y 246), because J27 is a through hole and no through-hole joint may sit
  under the heatsink. Reasons: (1) a first puncture now shows as a voltage on TP17 (over 1 V with any leak under 5 MΩ
  from 54 V), so it can be found at bring-up and at service instead of waiting for the second; (2) the heatsink has
  about 17 pF to each pad (140 mm², 0.5 mm, εr 7), about 170 pF in all, and floating it would ride on the FET drains'
  edges and radiate; the resistor holds it at ground for anything slower than about 20 µs; (3) it drains static. A
  hard tie to GND would be worse: a first puncture under SW_D would then be a dead short on the pack, ahead of both
  banks, with only the BMS to clear it.
- **Check at bring-up and at service:** at bring-up from the current-limited bench supply at 54 V, never the pack
  (REV_B_PARTS bring-up step 16), latch off, TP17 reads under 1 V to GND; at service the same reading on the pack. With
  the lug wire lifted, a megohmmeter or a 50 V supply through 100 kΩ from the heatsink to each bare-pad net shows no
  conduction.

## Simulation effects

**1. Absorber loop and bank drain (applies to every option).** Earlier absorber_sim runs left out the absorber loop's own
inductance. With a real FET current fall (50–200 ns) and 8 cans, all corners:

| Absorber loop | Copper absorber → bank drain | Ceramics at the bank drain | BAT | Bank drain |
| --- | --- | --- | --- | --- |
| 2 nH | 2 nH | none | 78–88 V | 108–115 V |
| 5 nH | 2 nH | none | 88–102 V | 111–120 V |
| 10 nH | 2 nH | none | 102–111 V | 111–122 V |
| 2 nH | 2 nH | 4.4 µF | **74 V** | 82–85 V |
| 5 nH | 2 nH | 4.4 µF | 82 V | 90–92 V |
| 10 nH | 2 nH | 4.4 µF | 93 V | 99–102 V |
| 2–10 nH | 30 nH (bus bar, options B/C) | 4.4–8.8 µF | 74–76 V | 106–119 V (avalanche) |

What this means:
- The layout rule "absorber loop ≤ 10 nH" was too loose. **The absorber loop has to be about 2 nH**: D7/D21 and the cans
  in one tight cluster over solid GND. **Add about 4.4 µF of 100 V X7R (2 × 2.2 µF 1210) right at each bank A drain to GND.**
- With a bus bar between the absorber and the banks (options B and C), BAT is protected but the bank FETs avalanche on every
  bus-short trip. That needs a TVS clamp at the bank drain. It is one more reason for D.
- To do: fold this into schematic/tools/absorber_sim.py, rerun at the extracted layout values, and update the layout rules.

**2. Port short (port_sim).** Extra drain inductance between the bus caps and the port FET:

| Extra inductance | Port peak | FET energy | Bank trips |
| --- | --- | --- | --- |
| 10 nH (current) | 1.38 kA | 13.6 mJ | 0 of 48 |
| 35 nH (TO-220 legs + short bar) | 1.10 kA | 24 mJ | 0 of 48 |
| 60 nH | 0.92 kA | 27 mJ | 0 of 48 |

Lead inductance lowers the peak but raises the energy the FET takes, and coordination still holds. None of the IRF
datasheets checked states the lead inductance (LD/LS). The 35 nH figure assumes about 7.5 nH per TO-220 leg plus the bar.

**3. latch_sim:** not affected. It doesn't depend on the FET package.

## Parts (chosen)

| Item | Part | Each | 2 sets |
| --- | --- | --- | --- |
| Heatsink | Commodity extruded aluminium, **104 × 69 × 36 mm** (rev B6.1 compact; trim standard 120 × 69 × 36 mm by 16 mm). Drill 2.5 mm and tap M3 at **72 mm** spacing on the centre line: **`7.0 mm` and `79.0 mm` from bottom end `Y_fp = 207`** (matching `HS2` at `Y_fp = 214` and `HS1` at `Y_fp = 286`; clears `F2` by `8.0 mm`, `J21` by `11.0 mm`, `J20` by `25.0 mm`). | $10–14 | $20–28 |
| Thermal pad | **Henkel Bergquist GAP PAD TGP 3000 (Gap Pad 3000S30), 0.020 in (0.51 mm), 8 × 16 in sheet, part GP3000S30-0.020-02-0816**: 3.0 W/mK, fiberglass-reinforced, dielectric breakdown over 3000 Vac (ASTM D149), UL 94 V-0. Cut one `104 × 69 mm` piece per main board (`Ø3.5 mm` punched screw holes) and one `40 × 57 mm` piece per `buck12` board. | about $60 a sheet | about $60 |
| Screws & insulators | 2 × M3 × 12 stainless pan head + **2 × M3 nylon insulating washers** (mandatory over the `HS1 R = 3.6 mm / HS2 R = 5.0 mm` keep-outs; fit `J27` ring lug under `HS2` ONLY) | $0.50 | $1 |
| Cooling fan | **Sunon `MF40101V1-1000U-A99`** (40×40×10 mm, 12 V, 8.0 CFM MagLev — included in `kit-first-build.csv`, mounts on lower-truss fan ledge at `Y = 194`) | ~$7 | ~$14 |
| `buck12` spreader | **Central `40 × 57 × 3 mm` 6061-T6 aluminum spreader** (`X_torso = -41..-1, Y_torso = 213..270`, clears all 24 `J1–J6` PTH tails by `≥ 3 mm`!) + **`0.51 mm` TGP 3000 pad** (cut from same sheet) + `100 kΩ` GND bond | ~$5 | ~$10 |
| **Total** | | **about $11–15 per set plus the shared $60 sheet** | **about $81–89** |

Hole positions in the `104 × 69 × 36 mm` heatsink base (bottom end at `Y_fp = 207.0`): **`7.0 mm` (`HS2`, `Y_fp = 214.0`) and `79.0 mm` (`HS1`, `Y_fp = 286.0`) from the bottom end on the centre line (`X = 0`)**. The commodity part has a fin on its centre line, so the tapped hole runs into the fin root (~8 mm of thread). Tools: 2.5 mm drill, M3 tap, hacksaw/miter cut to 104 mm, deburr completely.

Thermal check with this part: about 2.2 K/W in natural convection and about 1.0–1.2 K/W at 1–2 m/s (with mandatory 40 mm fan). At 45 A upper-body continuous (~10 W bank FETs): Tj ≈ 40 + 12 + 10 ≈ 62 °C with fan air.

## Package spec for Joey (option D, rev B6.1)

| Item | Value |
| --- | --- |
| Board | 100 × 170 × 1.6 mm (ENIG, 6-layer 2 oz/0.5 oz), all SMD on front |
| Tallest front-side parts | ~12.5 mm (Mini-Fit Jr headers J3/J25), 10.5 mm (cans), 9.6 mm (Micro-Fit headers) |
| Heatsink | under the back, **`69 × 104 mm` footprint**, `X −34.5..+34.5, Y_fp 207..311` (`Y_torso 208..312`), `36.5 mm` tall incl. `0.51 mm` pad; fins along Y |
| Overall | about **170 × 100 × 51 mm** (12.5 front + 1.6 board + 36.5 heatsink and pad); plugs and cables add more on the front (see HARNESS_INTERFACE.md) |
| Mounting | the board's 6 × M3 holes at X ±46, Y 174 / 265 / 336; the heatsink hangs off the board on its own 2 × M3 (HS1, HS2; insulated by the pad); nothing is bolted to the frame through the heatsink |
| Airflow | along the fins, parallel to the board's long side (Y). **Minimum about 1 m/s over the fins.** One 40 mm intake (5–8 CFM) ducted across a 70 × 20 mm fin section gives about 2–3 m/s |
| Fins' clear space | 20 mm free beyond the fin tips; the air inlet and outlet at the heatsink's short ends kept open |
| Cable exits | top edge (Y 340): pack 8 AWG pair (X 1 and 15), brake Mini-Fit pairs (X 29, 37, 18 AWG), 12 V converter pigtail J24 (X −41 to −19, 18 AWG thin-wall). Left and right edges (X ±45): limb pigtails at Y 223–249, 16 AWG pairs for L arm, R arm, waist, aux (DNP). Lower LV bay (south of 104 mm heatsink): J20 E-stop/Reset/LED Micro-Fit 2×5 at `(-8, 180)` and J21 Pi link Micro-Fit 2×5 at `(28, 194)` (≥ 10.3–24.3 mm clear of heatsink). The 12 V outputs are on `buck12` |
| Keep-outs | pack lead bend: X −5..25, Y 315–340 above the front face (8 AWG at R15, 7 mm OD). Back side outside the heatsink: THT pins up to 2.5 mm proud. 6 mm around each M3 hole |

**STEP for placement:** [marengo_pdu_revb_package.step](https://github.com/jaylamping/marengo/blob/main/hardware/electrical/pdb/design/layout/marengo_pdu_revb_package.step) (still in marengo, Git LFS, 58 MB; rebuilt by
schematic/tools/package_step.py). It's an assembly with:
- the board with every KiCad 3D model, plus approximate blocks for the Micro-Fit and Mini-Fit headers, which have no
  model;
- the 120 × 69 × 36 mm finned heatsink (27 fins, tapped holes) and its thermal pad;
- translucent red keep-out bodies (`KO_*`) for the pack lead bend, the plugs and cable exits on every edge, and the
  heatsink's air inlet and outlet.

Coordinates are board/torso X and Y, with Z 0 at the board's bottom face.

## Open items

- **Port short peak vs IDM.** port_sim treats the FET as a resistor; a real FET limits at its saturation current. Check
  the IPB017N10N5LF's short-pulse SOA at 50 V and 1–2 µs against port_sim's peak, with the FET's transfer curve in the model.
- **Bank B bus ceiling (9.4 mF) vs the drive interface requirement (20 mF).** These don't agree. Measure the drive
  capacitance per limb (already a bring-up open item) before the board is ordered.
- **Copper:** since 2026-11-09 the board is 6 layers with 2 oz outer / 0.5 oz inner (no bars). A 2 oz outer pour carries
  about 30 A in 10.5 mm and 60 A in about 27.5 mm at 20 °C rise (IPC-2221); the 60 A path and the 30 A port legs use L1
  and L6 together ([LAYOUT_RULES.md](LAYOUT_RULES.md)). The heat path above goes down through the filled vias and is the
  same as on the 4-layer board. The two 0.5 oz GND planes return 60 A across about 90 mm, about 3 W spread over the board; that
  return's temperature rise is an open item in LAYOUT_RULES.md and isn't in the Tj sum above.

# Order package: Upper-Body power board, rev B6.1 (45 A)

Made by [schematic/tools/fab_package.sh](../schematic/tools/fab_package.sh) from
[layout/power_board_revb.kicad_pcb](../layout/power_board_revb.kicad_pcb) and checked against it by
[schematic/tools/fab_check.py](../schematic/tools/fab_check.py) (result in [CHECK.txt](CHECK.txt); `BOARD.sha256` is the
board file's hash, and verify_board.sh fails if the package is older than the board). **Nothing has been ordered or
uploaded.** Order steps and prices: [PRODUCTION_RUN.md](../PRODUCTION_RUN.md), section 8.

## What to give the fab

Upload `power_board_revb-gerbers.zip` (the 14 files of `gerbers/`). On the order form:

| Item | Value |
|---|---|
| Board size | 100 × 170 mm, 1 design, no panel |
| Layers | **6** |
| Thickness | 1.6 mm |
| Copper | **2 oz outer, 0.5 oz inner** |
| Surface finish | **ENIG (1U" immersion gold)** — rev B6.1 upgrade from OSP for multi-cycle reflow/rework durability and long shelf life |
| Via covering | **Epoxy filled and capped (IPC-4761 type VII), all vias.** Tick epoxy-filled & capped on the JLCPCB order form (free on 6-layer boards for drills ≤ 0.5 mm; the Gerbers do not carry this flag). |
| Solder mask | both sides, any colour. **The eight large openings on the bottom (B.Mask) are intended:** bare ENIG copper pads for the 104 mm Option D heatsink's gap pad, each inside one power FET's drain copper (`Q8, Q9, Q1, Q2, Q15–Q18`). Answer "keep as designed" if asked |
| Silkscreen | top carries the text (`0.16 mm` stroke, `0` overlaps, explicit `+`/`-` polarity on `J1` and `J8–J11`). Tell the fab "no bottom silkscreen" if asked |
| Minimum track / space | **0.2 mm / 0.2 mm** (the fab's minimum for 2 oz outer copper); smallest drill 0.3 mm, smallest via pad 0.6 mm; `J20`/`J21`/`J24` Micro-Fit PTH pads `1.56 mm / 1.02 mm` (`0.270 mm` annular ring ≥ JLCPCB 2 oz `0.254 mm` rule); inner-plane clearance 0.3 mm (0.25 mm at the VBUS pours on L3/L4) |
| Stack | L1 parts and power pours, L2 GND, L3 and L4 signals with VBUS pours over the stem, L5 GND, L6 power mirrors and heatsink pads. |
| Stencil | **frameless, top side, 0.12 mm thickness** (area ratio ~0.71–0.74 for 0.24–0.30 mm fine-pitch apertures; **0 DNP paste flashes** and ~64% reduced D²PAK tab paste), from `gerbers/power_board_revb-F_Paste.gtp` |
| Assembly guide | Interactive HTML BOM: [power_board_revb_ibom.html](power_board_revb_ibom.html) |
| Electrical test | flying probe, 100 % |

## Files

| File | What |
|---|---|
| `gerbers/*-F_Cu.gtl`, `-In1_Cu.g1` … `-In4_Cu.g4`, `-B_Cu.gbl` | copper, L1 to L6 |
| `gerbers/*-F_Mask.gts`, `-B_Mask.gbs` | solder mask (openings) |
| `gerbers/*-F_Silkscreen.gto`, `-B_Silkscreen.gbo` | silkscreen |
| `gerbers/*-F_Paste.gtp` | paste, top (every part is on the top side) |
| `gerbers/*-Edge_Cuts.gm1` | outline |
| `gerbers/*-PTH.drl`, `-NPTH.drl` | Excellon drills, mm: 1,906 plated hits (1,865 vias and 41 pad holes), 12 unplated |
| `power_board_revb-gerbers.zip` | the 14 files above |
| `power_board_revb-pos.csv` | centre, rotation and side of 244 parts (the board is hand-assembled; this is for a pick-and-place quote or a placement aid). It includes the through-hole connectors and the fuse holder (J1, J3, J24, J25, F2), which are soldered by hand afterwards (PRODUCTION_RUN step 6). The 18 fitted parts not in it: the wire pads J8, J9, J10 and J27, the copper link R53, and 13 test points (TP1–TP3, TP5, TP6, TP10–TP17) |
| `bom-jlc.csv` | Comment, Designator, Footprint, Quantity for the 262 fitted parts of one board |
| `bom-digikey.csv` | order quantities for two sets with spares, value or manufacturer part number, references; from [kit-2sets.csv](../kit-2sets.csv), which also lists the buck board. Every line has a manufacturer part number and a DigiKey part number (checked against DigiKey's catalogue on 2026-11-10; commodity parts, ratings as the schematic asks), except the ones with nothing to buy (test pads, the copper link R53, the J27 pad) and the off-board pigtails J1, J8–J10. The last column notes substitutions, stock at DigiKey on that date (about 15 lines were on backorder) and the two lines DigiKey no longer sells (buck L2 XAL1010-682MED, MG Chemicals 419D). Backordered lines and their Mouser listings: [SOURCING.md](../SOURCING.md) |

The Gerber and drill files carry no creation date, so running the script again on an unchanged board gives identical
files.

## What fab_check.py compares

File set and layer functions, six copper layers, the outline (100.00 × 170.00 mm), the drill hits per tool against the
board's vias and pad holes, the ten heatsink openings on B.Mask, the position file and both BOM files against the
board's fitted parts, the zip against `gerbers/`, and the board file's hash. It reads the Gerbers as text (format,
units, end of file, coordinates, X2 file function); it does not render them. Open the zip in a Gerber viewer or the
fab's preview before paying, and look at the bottom mask and the inner layers.

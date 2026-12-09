# Order package: 12 V buck board, rev B6.1

Made by [tools/fab_package_buck.sh](../tools/fab_package_buck.sh) from
[layout/buck12.kicad_pcb](../layout/buck12.kicad_pcb). It is checked against that board by
[tools/fab_check_buck.sh](../tools/fab_check_buck.sh), with the result in [CHECK.txt](CHECK.txt). `BOARD.sha256` is the
board file's hash, and verify_buck.sh fails if the package is older than the board. **Nothing has been ordered or
uploaded.**

It goes in the same order as the main board (../../fab), as a second design with the same options.

## What to give the fab

Upload `buck12-gerbers.zip` (the 14 files of `gerbers/`). On the order form:

| Item | Value |
|---|---|
| Board size | 60 × 85 mm, 1 design, no panel |
| Layers | **6** |
| Thickness | 1.6 mm |
| Copper | **2 oz outer, 0.5 oz inner** |
| Surface finish | **ENIG (1U" immersion gold)** — rev B6.1 upgrade from OSP for multi-cycle reflow/rework durability and long shelf life |
| Via covering | **Epoxy filled and capped (IPC-4761 type VII), all vias.** Includes via-in-pad GND thermal arrays under U1 (`LM5146`), U3/U5 (`TPS259541` WSON-8 EP), input ceramics, `15×` `Q1` drain tab vias, and shunts. Tick epoxy-filled & capped on the JLCPCB order form. |
| Smallest drill | **0.3 mm** (no finer-drill surcharge); `J1–J6` Micro-Fit PTH pads `1.56 mm / 1.02 mm` (`0.270 mm` annular ring ≥ JLCPCB 2 oz `0.254 mm` rule) |
| Solder mask | both sides, any colour; no openings drawn on the bottom |
| Silkscreen | top only (`0.16 mm` stroke, `0` overlaps) |
| Minimum track / space | **0.2 mm / 0.2 mm**; via 0.6/0.3 mm; inner-plane clearance 0.3 mm |
| Stack | L1 parts and power pours, L2 GND plane (under the hot loop), L3/L4 signals (`I2C_SDA` shielded on In3) and GND fill, L5 GND plane, L6 mirrors of VIN_P, VIN and VOUT and GND fill. The same stack as the main board |
| Stencil | **frameless, top side, 0.12 mm thickness** (**0 DNP paste flashes**; `R20`/`C30` snubber pads masked out), from `gerbers/buck12-F_Paste.gtp` |
| Assembly guide | Interactive HTML BOM: [buck12_ibom.html](buck12_ibom.html) |
| Electrical test | flying probe, 100 % |

## Files

| File | What |
|---|---|
| `gerbers/*` | 12 Gerbers (L1–L6, both masks, both silkscreens, top paste, outline) and the PTH / NPTH Excellon files |
| `buck12-gerbers.zip` | the 14 files above |
| `buck12-pos.csv` | centre, rotation and side of all 73 parts (all top side). The board is hand-assembled; this is for a quote or as a placement aid. The six Micro-Fit headers are in it but are soldered by hand |
| `bom-jlc.csv` | Comment, Designator, Footprint, Quantity for the 73 parts |
| `bom-digikey.csv` | the buck rows of [kit-2sets.csv](../../kit-2sets.csv): quantities for two sets with spares, manufacturer and DigiKey part numbers, supplier notes. The mating plugs are in the kit's assembly rows ([SOURCING.md](../../SOURCING.md) for lines DigiKey could not supply) |

Open the zip in a Gerber viewer before paying.

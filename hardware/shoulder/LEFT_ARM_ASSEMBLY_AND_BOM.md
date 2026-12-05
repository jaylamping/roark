# Left Arm Master Assembly Sequence, Wiring Safety & Hardware BOM

Applies to the unified left-arm build (`DRUM_REV = C`, `FORK_REV = optC`, `HUB_REV = E2`, `ARM_REV = 2`, `ROT_REV = 2`).
Every screw length, pin length, insert bore depth, wire conduit, and fuse rating below has been cross-checked against the official 2026 RobStride RS00 / RS02 / RS03 manuals and STEP envelopes.

---

## 1. Wiring Safety, Braided Loom & Grommet Architecture

### 1.1 Wire Gauges & Two-Tier 58 V Arc-Safe Fusing
- **Bus voltage:** 48 V nominal / 54.6 V full-charge (13S Li-ion). Standard 32 V automotive blade fuses are NOT rated to interrupt a 54.6 V DC fault safely; use **58 V DC / 1 kA AIC** fuses at both tiers.
- **Tier 1 (Torso PDB branch):** `20 A / 58 V DC` fuse feeding the `14 AWG` or `16 AWG` silicone main shoulder trunk (Pitch RS03 + Roll RS03 + Yaw RS02 + downstream arm).
- **Tier 2 (Upper-Arm Neck Tap — integrated snap-in cradle in `upper_arm_organic_back_left`):**
  - Holder: **Keystone `3568`** ATO blade fuse holder (`16.0 × 7.4 × 17.0 mm` installed).
  - Fuse: **Littelfuse `0997010.WXN`** (`10 A / 58 V DC / 1 kA AIC` ATO blade fuse) protecting the `18 AWG` (or `16 AWG`) Elbow RS02 + Forearm Yaw RS00 + Wrist sub-bus.
  - Service access: remove front upper-arm half (`2 × M3` seam screws + `2 × M3` hub lug screws) for tool-free blade fuse swaps.
- **CAN termination:** Fit one `120 Ω 1/4 W` axial terminator resistor across CAN_H / CAN_L at the distal wrist harness node inside the lower forearm bay (far end of the arm daisy-chain).

### 1.2 Braided Loom Sleeving (Techflex Flexo PET `PTN` Series)
All fixed and gentle-flex runs use open-weave **Techflex Flexo PET** expandable braided sleeving (abrasion protection against PETG layer lines without trapping conductor heat):
- Cut every sleeve end with a **hot knife** (or dedicated soldering-iron hot blade) to melt-seal fibers against fraying.
- Finish every sleeve termination with `12–15 mm` of **dual-wall adhesive heat-shrink** (3:1 shrink ratio) so the braid cannot creep back at bend transitions.

| Sleeve Size | Part Number (Black) | Bundle Carried | Conduit Sized For |
|---|---|---|---|
| **1/4"** (`1/8"–7/16"`) | Techflex `PTN0.25BK` | Power pair (`2 × 14 AWG` or `2 × 16 AWG` silicone) | `16.0 × 8.0 mm` Drum / Cap / Fork Rear / Cover (`+7.4 × +2.9 mm` spare) |
| **1/8"** (`3/32"–1/4"`) | Techflex `PTN0.13BK` | CAN twisted pairs (`2–3 × 28 AWG` pairs) | `10.0 × 6.5 mm` Drum / Cap / Fork Rear / Cover (`+5.5 × +2.7 mm` spare) |
| **3/8" or 1/2"** | Techflex `PTN0.38BK` / `PTN0.50BK` | Combined torso-to-cover riser & open upper-arm / forearm bays | Open torso void, `P12` (`6.2 × 14.5 mm` bare/split-sleeved), elbow coil (`6.5 mm` pocket × `14.0 mm` drop) |

### 1.3 Off-the-Shelf Silicone Grommets (One Size Across Both Rotary Bores)
Both `6808-2RS` hollow rotary cable pass-throughs are sized to accept the **exact same off-the-shelf Amazon 25 mm silicone rubber grommet**:
- **Spec:** `25 mm` mounting/panel hole, `20 mm` wire ID, `2.5–3.0 mm` groove width, `30 mm` outer flange OD (e.g., Uxcell / Hilitchi 25 mm silicone grommet 10-pack).
- **Location 1 — Shoulder Rear Cap (`shoulder_roll_cap_left`):** `Ø25.0 × 2.5 mm` rear snap collar behind a self-supporting `45°` flare into a `Ø32.0 mm` inner chamber (`4.0 mm` solid PETG wall under `6808` inner race). Push grommet in from the rear before installing Rear Cap onto Drum.
- **Location 2 — Upper-Arm Elbow Stub Retainer (`upper_arm_elbow_stub_retainer_left`):** `2.5 mm` thick clamping collar with `Ø25.0 mm` center hole over a `Ø31.2 × 2.5 mm` relief inside the split stub tip. Snap grommet into the collar before threading the elbow harness through the `6808` bore into the forearm inboard coil pocket.

---

## 2. Complete Hardware & Fastener BOM (Left Arm)

### 2.1 Actuators, Bearings & Electrical Hardware

| Qty | Item | Spec / Part Number | Location |
|---|---|---|---|
| 2 | RobStride RS03 | Official 2026 revision (`Ø90 × 56.6`, `60 N·m` peak) | Shoulder Pitch, Shoulder Roll |
| 2 | RobStride RS02 | Official 2026 revision (`Ø78.5 × 41.4`, `17 N·m` peak) | Shoulder Yaw (`+80°` / `268°` rear clock), Elbow |
| 1 | RobStride RS00 | Official 2026 revision (`Ø58 × 51.1`, `14 N·m` peak) | Forearm Yaw (inside forearm belly) |
| 4 | Deep-groove ball bearing | `6808-2RS` (`40 × 52 × 7 mm`) | 1 × Shoulder Roll (Fork Rear), 1 × Elbow (Inboard Cheek), 2 × Forearm Yaw (18 mm span) |
| 1 | Wave spring washer | `Ø52` (`40–52 mm`, `0.8 mm` working height) | Forearm Yaw hub preload (between lower `6808` outer race and `drive_plate`) |
| 2 | Silicone rubber grommet | OTS `25 mm` mounting hole / `20 mm` ID / `2.5–3.0 mm` groove / `Ø30` OD | 1 × Shoulder Rear Cap bore, 1 × Elbow `stub_retainer` bore |
| 1 | Inline ATO fuse holder | Keystone `3568` (with `16–18 AWG` crimp terminals) | Upper-Arm Back neck snap-in cradle |
| 1 | 58 V DC ATO blade fuse | Littelfuse `0997010.WXN` (`10 A / 58 V DC / 1 kA AIC`) | Inside Keystone `3568` neck cradle |
| 1 | CAN bus terminator | `120 Ω 1/4 W` resistor (heat-shrunk across CAN_H / CAN_L) | Distal wrist harness drop inside lower forearm bay |
| 1 | Forearm yaw FFC | `12 mm` wide flexible flat cable (`~400 mm` clock-spring loop) | Forearm `stub_ring` (`13 mm` slot) → `drive_shaft` (`14 mm` window) |
| A/R | Braided PET loom | Techflex `PTN0.25BK` (1/4"), `PTN0.13BK` (1/8"), `PTN0.38BK` (3/8") + 3:1 adhesive heat-shrink | All shoulder, upper-arm, and forearm harness runs |

### 2.2 Heat-Set Inserts, Dowel Pins & Fasteners

> **Preload rule (all PETG-to-motor and PETG-to-insert joints):** Snug by hand only (`~0.3 N·m` background target — stop when screw seats with two fingers on short arm of hex key). Re-check snugness after 24 h (PETG creep) before closing enclosed bays. No threadlocker during bench testing.

| Joint | Qty | Fastener / Hardware | Engagement / Notes |
|---|---|---|---|
| **Pitch Cover → Torso Frame** | 4 | `M5 × 12` SHCS + T-nuts | Placeholder pads on `X = 75` flat back |
| **Drum → Pitch RS03 output** | 6 | `M4 × 18` SHCS + `Ø9 × 0.8` flat washer (or `M4 × 16`) | `5.5 mm` into blind `6 mm` motor thread; **bare `M4 × 18` bottoms** |
| **Drum → Pitch RS03 locating pins** | 3 | `Ø4 × 10` steel dowel pin (`h6`, hand-ream bores `Ø4.00`) | `7.0 mm` blind in RS03 + `3.0 mm` in `7.5 mm` Drum bores (`4.2 mm` solid backing) |
| **Flange Ring → Drum spokes** | 5 | `M3 × 6` **ISO 10642 CSK** + `5 × Ruthex M3 × 4` inserts | Flush countersunk (`0.2 mm` recessed); `6.5 mm` spoke gives `2.0 mm` floor behind insert |
| **Drum → Roll RS03 housing** | 8 | `M4 × 10` **ISO 7984 low-head** + `Ø8` DIN 433 washer | `0.2 mm` recessed in `3.5 mm` CB; `4.2 mm` bridge; `6.5 mm` into `8 mm` RS03 thread |
| **Rear Cap → Drum** | 3 | `M2.5 × 14` (or `× 16`) thread-forming for plastics | Into `Ø2.1` pilots inside `2.5 mm` locating collars (`r = 50.6`); **do not use `M2.5 × 18`** |
| **Fork Front → Roll RS03 output** | 6 | `M4 × 18` SHCS | `5.6 mm` into `6 mm` blind RS03 thread; **`M4 × 20` bottoms** |
| **Fork Front → Roll RS03 locating pins** | 3 | `Ø4 × 12` steel dowel pin (hand-ream bores `Ø4.00`) | `5.0 mm` in RS03 + `7.0 mm` in `7.5 mm` blind Fork Front bores (zero breakthrough) |
| **Fork Front → Yaw RS02 body (`optC`)** | 6 | `M3 × 14` SHCS + `Ø6` (`DIN 433` or standard) washer | All 6 screws clear of front cheek (`24/144/184/224/304/344°`); `5.5 mm` into `8 mm` RS02 thread; `SEAT_RI = 33.0` |
| **Fork Rear → Fork Front** | 6 | `ISO 7380` M4 button head (`2 × M4 × 10` inner, `4 × M4 × 8` outer) + `6 × Ruthex M4 × 8.1` inserts | `9.2 mm` deep insert bores inside `11.5 mm` bosses; all 6 bolts clear of wire channels |
| **Hub E2 → Yaw RS02 output** | 6 | `M4 × 30` SHCS + `Ø9 × 0.8` flat washer (2 holes hand-reamed `Ø4.00` at `-142°/38°`) | `5.2 mm` into `6.5–7 mm` blind RS02 thread; **never `M4 × 35`**, **snug only** |
| **Upper Arm Halves (seam)** | 4 | `M3 × 18` SHCS + `4 × Ruthex M3 × 5.7` inserts (front half) | Heads recessed in back-half posts |
| **Upper Arm → Hub E2 lugs** | 2 | `M3 × 25` SHCS + `2 × Ruthex M3 × 5.7` inserts + printed `0.6 mm` lug shims | Free in hub's `Ø3.8` lug bores; shim plates carry yaw torque |
| **Elbow RS02 Ring → Elbow RS02** | 6 | `M3 × 20` **DIN 912 SHCS** + `Ø6` flat washer | `3.70 mm` radial wall on stepped rear bore (`r = 29.5`); `5.8 mm` into `8 mm` RS02 thread |
| **Elbow Stub Retainer → Split Stub** | 2 | `M2.5 × 8` **ISO 10642 CSK** thread-forming for plastics | Clamps front/back split `6808` stub halves + holds `6808` inner race + seats OTS `25 mm` grommet |
| **Forearm Halves (seam)** | 4 | `M3 × 18` SHCS + `4 × Ruthex M3 × 5.7` inserts (outboard half) | Upper posts at `Y = 156.5` (`+2.6 mm` above official 2026 RS00) |
| **Forearm Cheeks → Forearm Shells** | 8 | `M3 × 8` **ISO 7380** button head (`4` inboard, `4` outboard) + `8 × Ruthex M3 × 5.7` inserts | Inboard heads recessed `0.35 mm` below `6.5 mm` coil pocket floor |
| **Forearm Outboard Cheek → Elbow RS02** | 6 | `M4 × 18` SHCS + `3 × Ø4 × 10` steel dowel pins (or printed pins) | Into Elbow RS02 output face (`Ø24` PCD) |
| **Forearm `stub_ring` → Forearm Rim** | 6 | `M3 × 10` SHCS + `6 × Ruthex M3 × 5.7` inserts (`r = 32.2`) | Zero outer skin breakout on thickened `RIM_BAND` (`r = 35.2`) |
| **Forearm `stub_ring` → RS00 housing** | 6 | `M3 × 12` SHCS (from below through `stub_ring` CBs) | Official 2026 RS00 housing (`Ø50` PCD, `6 × M3`) |
| **`drive_shaft` → RS00 output** | 6 | `M3 × 8` SHCS | Official 2026 RS00 output (`Ø27` PCD, `6 × M3`) — **fit on bench BEFORE `stub_ring`!** |
| **`stub_nut` (bolted retainer) → `stub_ring`** | 3 | `M2.5 × 8` SHCS (or thread-forming) | Clamps both `6808` inner races + `11 mm` inner spacer (`18 mm` bearing span; `6.2 mm` into `7.0 mm` blind pilots) |
| **`drive_plate` → `hub`** | 6 | `M3 × 10` SHCS + `6 × Ruthex M3 × 5.7` inserts (`r = 29.9`) | Compresses `Ø52` wave washer against lower `6808` outer race |
| **Lower Forearm Shells → `hub` / `wrist_plate`** | 4 | `M3 × 6` low-head / button head + `4 × Ruthex M3 × 4` radial inserts | 2 at `hub`, 2 at `wrist_plate` |
| **Wrist Interface (`wrist_plate`)** | 6 | `Ruthex M3 × 5.7` inserts (`Ø50` PCD) + `Ø3` clocking pin + `6 × Ruthex M3 × 4` pack inserts (staggered `30°`) | Zero collision with clocking pin |

---

## 3. Master Left-Arm Assembly Sequence (`F-08`)

Follow this exact sequence to avoid trapping any fastener, grommet, or connector behind an assembled joint:

### Stage A — Bench Sub-Assemblies & Heat-Set Inserts
1. **Install all heat-set inserts** (hand-clear holes with `Ø4.0` drill for `M3` / `Ø5.6` for `M4` before pressing straight in):
   - Drum spokes (`5 × M3×4`), Fork Front joint bosses (`6 × M4×8.1`), Upper Arm Front (`6 × M3×5.7`), Forearm Outboard Shell (`4 × M3×5.7`), Forearm Inboard Shell lap (`4 × M3×5.7`), Forearm Outboard Cheek (`4 × M3×5.7`), Forearm Belly Rim (`6 × M3×5.7`), Yaw Hub (`6 × M3×5.7` axial + `2 × M3×4` radial), Wrist Plate (`6 × M3×5.7` wrist + `6 × M3×4` pack + `2 × M3×4` radial).
2. **Hand-ream locating bores (`Ø4.00 H7`):** Drum pitch pad (`3×`), Fork Front roll boss (`3×`), Hub E2 top (`2×` at `-142° / 38°`).
3. **Fit silicone grommets:** Snap one OTS `25 mm` silicone grommet into Shoulder Rear Cap (`Z = -44.8..-47.3` rear collar) and one into `upper_arm_elbow_stub_retainer_left`.
4. **Bench-prepare motors & harnesses:**
   - Pre-sleeve Power (`PTN0.25BK`) and CAN (`PTN0.13BK`) leads with hot-knifed ends + adhesive heat-shrink.
   - Bolt **`drive_shaft`** onto the **RS00 output** (`6 × M3×8`) BEFORE installing RS00 into `stub_ring`.
   - Slide **`stub_ring`** over RS00 housing (`6 × M3×12`), fit upper `6808-2RS` + printed `11 mm` inner/outer spacers + lower `6808-2RS`, bolt the **`stub_nut` retainer collar** (`3 × M2.5×8`), slide **`hub`** + `Ø52` wave washer over outer races, thread `12 mm` FFC clock-spring through `stub_ring` slot & `drive_shaft` window, and bolt **`drive_plate`** (`6 × M3×10`) onto `hub` engaging the 6-tooth spline.

### Stage B — Shoulder Assembly (Pitch → Roll → Yaw)
5. **Mount Pitch Cover** (`black`) onto torso frame (`4 × M5`). Route pre-sleeved torso trunk up through the `R18` diagonal chute and coil one slack pitch loop inside the circular track.
6. **Bolt Flange Ring onto Drum spokes** (`5 × M3×6` ISO 10642 CSK, flush).
7. **Bolt Roll RS03 into Drum** (`8 × M4×10` ISO 7984 low-head + `Ø8` washers through front lip). Leave `top_port_cap` off for connector access.
8. **Bolt Drum onto Pitch RS03 output** (`3 × Ø4×10` pins + `6 × M4×18` with washers, driven through `0°` open port).
9. **Thread Shoulder Harness through Happy Curves Drum Conduits:** Feed sleeved Power (`PTN0.25BK`) and Signal (`PTN0.13BK`) leads from Pitch Cover through Flange Ring `TRUNK_HOLE` → curved 3D Bezier `TRUNK_P_CH` / `TRUNK_S_CH` → branch Roll RS03 tap via `BRANCH_P` / `BRANCH_S` into `TOP_WINDOW`, plug into Roll RS03, and snap `top_port_cap` flush.
10. **Seat Rear Cap onto Drum:** Route continuing arm trunk along the open-front `SPOKE_P` / `SPOKE_S` channels and out through the OTS `25 mm` silicone grommet. Align the 3 locating collars on Drum rear face and fasten `3 × M2.5×14` screws.
11. **Bench-mount Yaw RS02 onto Fork Front (`FORK_REV = optC`):** Clock RS02 `+80°` so in-use XT30(2+2) socket faces straight rear (`268°`). Fasten all `6 × M3×14` + `Ø6` washers (`snug only`), plug XT30(2+2)-F straight into rear plug bay, and **verify 24 h snugness check** before closing onto Drum.
12. **Mount Fork Front onto Roll RS03 output:** Fit `3 × Ø4×12` pins + `6 × M4×18` screws. Press `6808-2RS` into **Fork Rear** (`Ø52.1` housing — verify zero-play hand push).
13. **Route Fork Rear Harness & Close Fork:** Slide Fork Rear bearing onto Rear Cap stub, guide Power (`PTN0.25BK`) and Signal (`PTN0.13BK`) loom + Yaw RS02 tap down `CH_P` / `CH_S` around the `R24` yaw exit into the fork skirt, and fasten `6 × ISO 7380 M4` button heads (`snug only`).

### Stage C — Hub E2 → Upper Arm → Elbow → Forearm
14. **Mount Hub E2 onto Yaw RS02 output:** Fasten `6 × M4×30` + `Ø9` flat washers (`snug only`, 2 screws in reamed holes). Lay the continuing arm harness flat in the `8.5 mm` dish (`~180°` yaw loop) and feed down through the widened `6.2 × 14.5 mm` `P12` dog-leg tunnel into the hub bore; tie strain-relief at the adjacent boss tube.
15. **Mount Elbow RS02 into Elbow RS02 Ring Rev 2:** Fasten `6 × M3×20` DIN 912 + `Ø6` washers (`snug only`).
16. **Wire Upper-Arm Neck Fuse & Close Upper Arm Halves:** Snap **Keystone `3568`** + **`10 A / 58 V` Littelfuse `0997010.WXN`** into the integrated back-half cradle, splice the Elbow RS02 + Forearm/Wrist power drop downstream of the fuse, tie harness to `R1h` tie bridge, seat Elbow RS02 Ring onto back-half keys, route forearm/wrist loom out the split `6808` stub, place front half with `0.6 mm` lug shims, and fasten `4 × M3×18` seam screws + `2 × M3×25` hub lug screws.
17. **Clamp Split Elbow Stub & Fit `6808` Bearing:** Press `6808-2RS` onto the closed split stub (`Ø40.0`), then bolt **`upper_arm_elbow_stub_retainer_left`** (`2 × M2.5×8` flush CSK, with its OTS `25 mm` silicone grommet pre-installed) onto the stub tip.
18. **Assemble Forearm Shells, Cheeks & Yaw Stack:**
    - Bolt `cheek_inboard` to `shell_inboard` (`4 × M3×8` button heads, recessed below pocket floor) and `cheek_outboard` to `shell_outboard` (`4 × M3×8`).
    - Slide `shell_inboard` (`6808` bore) onto Elbow `6808-2RS` outer race, coil the elbow-to-forearm loom flat inside the `6.5 mm` inboard pocket and down the `14.0 mm` `POCKET_DROP` into the belly, and snap `cap_inboard` flush.
    - Seat the pre-assembled RS00 + Yaw Stack (`stub_ring`) onto the forearm rim (`6 × M3×10`), plug RS00 XT30(2+2) inside the belly, install `120 Ω` CAN terminator at the wrist drop, close `shell_outboard` onto Elbow RS02 output (`3 × Ø4` pins + `6 × M4×18`) and forearm seam (`4 × M3×18`), snap `cap_outboard`, and fit lower forearm shells + `wrist_plate`.

---

## 4. Bambu Lab P2S Slicer Gate Checklist (`F-23`)

Verify every single value in Bambu Studio before pressing Print (Bambu Studio can reset overrides when switching filament presets):

- **Filament / Nozzle / Plate:** Generic PETG (`255 °C`), `0.4 mm High Flow` nozzle, **Cool Plate SuperTack (`70 °C`, no glue)**, `0.20 mm Standard` layer height.
- **Walls (CRITICAL — `F-23`):** **`wall_loops = 6`** on ALL structural parts (shoulder drum, rear cap, flange ring, fork front, fork rear, hub E2, upper-arm halves, elbow RS02 ring, forearm shells/cheeks, yaw stack).
- **Infill:** **`100%`** on shoulder structural parts (`hub`, `fork_front`, `fork_rear`, `drum`, `cap`, `ring`), `elbow RS02 ring`, `stub_retainer`, and yaw-stack structural parts; **`50% zig-zag` + `100% loaded_zones_100` modifier** on upper-arm and forearm halves.
- **Supports:** `support_style = tree_organic`, threshold `45°`, `0 mm²` on visible outer faces; blockers around Hub E2 groove/lugs and Fork Front screw access pockets.
- **Brim:** `none` on `hub`, `elbow RS02 ring`, `ring`, `cover`, `stub_retainer`, and yaw-stack turned parts; `5 mm outer only` on tall vertical/clamshell parts (`fork_front`, `fork_rear`, upper-arm/forearm halves).

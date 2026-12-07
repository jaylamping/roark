# Left Arm Master Assembly Sequence, Wiring Safety & Hardware BOM

Applies to the unified Stage 1 left-arm build (`DRUM_REV = C` R01-D smooth closed dome, `FORK_REV = optC`, `HUB_REV = E2`, `ARM_REV = 2` with `R1e/R1g` full-ring hub ridge + `SLOT_MOUTH_CHAMFER` + crisp `R2.5` cheeks, `ROT_REV = 2`), printed in **Polymaker Fiberon `PET-GF15`** (1 kg Black + 1 kg Dark Grey).
Every screw length, pin length, insert bore depth, wire conduit, and fuse rating below has been cross-checked against the official 2026 RobStride RS00 / RS02 / RS03 manuals, Stage 1 torso interface (`X = 108 mm`, `2.50 mm` pitch-rotor spacer), and STEP envelopes.

> **DO NOT PRINT `shoulder_pitch_loop_cover_left`:** That file is a deprecated `X = 113 mm` placeholder that clips the Stage 1 `X = 108 mm` `torso_pitch_cup_left` collar (`build_frame.py`). Stage 1 uses the `torso_pitch_cup_left` collar + `2.50 mm` `torso_rotor_spacer` instead.

---

## 1. Wiring Safety, Braided Loom & Grommet Architecture

### 1.1 Wire Gauges & Two-Tier 58 V Arc-Safe Fusing
- **Bus voltage:** 48 V nominal / 54.6 V full-charge (13S Li-ion). Standard 32 V automotive blade fuses are NOT rated to interrupt a 54.6 V DC fault safely; use **58 V DC / 1 kA AIC** fuses at both tiers.
- **Tier 1 (Torso PDB branch):** `20 A / 58 V DC` MINI (ATM) blade fuse (**Littelfuse `0997020.WXN`**, `1 kA AIC`) feeding the `16 AWG` (or `14 AWG`) silicone main shoulder trunk (Pitch RS03 + Roll RS03 + Yaw RS02 + downstream arm).
- **Tier 2 (Upper-Arm Neck Tap — integrated snap-in cradle in `upper_arm_organic_back_left`):**
  - Holder: **Keystone `3568`** (**PCB-mount PC-pin MINI / ATM** blade fuse holder, DigiKey `36-3568-ND`; `16.0 × 7.4 × 17.0 mm` installed inside the `16.4 × 7.8 mm` cradle). Solder `18 AWG` silicone leads directly to its PC pins and insulate each pin + strain-relieve with **3:1 dual-wall adhesive heat-shrink** (do not use bare spade crimps).
  - Fuse: **Littelfuse `0997010.WXN`** (`10 A / 58 V DC / 1 kA AIC` **MINI / ATM** blade fuse) protecting the `18 AWG` Elbow RS02 + Forearm Yaw RS00 + Wrist sub-bus.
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
| 1 | PCB-mount MINI (ATM) fuse holder | **Keystone `3568`** (DigiKey `36-3568-ND`; solder + adhesive-heatshrink `18 AWG` leads to PC pins) | Upper-Arm Back neck `16.4 × 7.8 mm` snap-in cradle |
| 1 | 58 V DC MINI (ATM) blade fuse (Tier 2) | **Littelfuse `0997010.WXN`** (`10 A / 58 V DC / 1 kA AIC` MINI) | Inside Keystone `3568` neck cradle |
| 1 | 58 V DC MINI (ATM) blade fuse (Tier 1) | **Littelfuse `0997020.WXN`** (`20 A / 58 V DC / 1 kA AIC` MINI) | Torso PDB left-arm branch |
| 4–5 | Actuator power/CAN plugs | `XT30(2+2)-F` (4× RS03/RS02) + `XT30PW/PB` + `GH1.25-2P` (RS00/CAN taps) | Pitch/Roll RS03, Yaw/Elbow RS02, Forearm RS00 |
| A/R | Flexible silicone wire | `16 AWG` (or `14 AWG`) main trunk, `18 AWG` elbow/forearm sub-bus, `28 AWG` CAN twisted pair | Shoulder trunk, upper arm, forearm |
| 1 | CAN bus terminator | `120 Ω 1/4 W` resistor (heat-shrunk across CAN_H / CAN_L) | Distal wrist harness drop inside lower forearm bay |
| 1 | Forearm yaw FFC | `12 mm` wide 10-way flexible flat cable (`~400 mm` clock-spring loop) | Forearm `stub_ring` (`13 mm` slot) → `drive_shaft` (`14 mm` window) |
| A/R | Braided PET loom | Techflex `PTN0.25BK` (1/4"), `PTN0.13BK` (1/8"), `PTN0.38BK` (3/8") + 3:1 adhesive heat-shrink | All shoulder, upper-arm, and forearm harness runs |
| 1 | Printed `2.50 mm` pitch-rotor spacer | `torso_rotor_spacer` (`100%` solid `PET-GF15`, drop-in replaceable with CNC `6061-T6`) | Between Pitch RS03 rotor (`X = 130.0`) and Drum `PAD` (`X = 132.5`) |

### 2.2 Heat-Set Inserts, Dowel Pins & Fasteners

> **Preload & insert rule (Polymaker Fiberon `PET-GF15`):** Press Ruthex brass heat-set inserts at **`260–280 °C`** (`~20–30 °C` hotter than plain PETG; higher melt point, press straight and pause briefly before backing out). Snug all motor and insert screws by hand (`~0.3–0.4 N·m` — stop when screw seats with two fingers on short arm of hex key); `PET-GF15` has much lower creep than plain PETG, but still re-check snugness after 24 h before closing enclosed bays. No threadlocker during bench testing.

| Joint | Qty | Fastener / Hardware | Engagement / Notes |
|---|---|---|---|
| **Torso Pitch Cup → Torso Frame** | — | Uses Stage 1 `torso_pitch_cup_left` (`X = 108`) | **Do NOT print legacy `shoulder_pitch_loop_cover_left`** (`X = 113` placeholder) |
| **Drum + `2.50 mm` Spacer → Pitch RS03 output** | 6 | `M4 × 20` **Class 12.9 SHCS** + `Ø9 × 0.8` flat washer | `11.7 mm` PAD + `2.50 mm` `PET-GF15` spacer + `0.8 mm` washer → **`5.0 mm`** into `6.0 mm` blind RS03 output thread; **`M4 × 22` bottoms!** |
| **Drum + `2.50 mm` Spacer → Pitch RS03 pins** | 3 | `Ø4 × 16` **ISO 2338** hardened steel dowel pin (`h6`, hand-ream bores `Ø4.00`) | `7.0 mm` in RS03 + `2.50 mm` through spacer + `6.5 mm` in `7.5 mm` Drum bores (`4.2 mm` solid backing) |
| **Flange Ring → Drum spokes** | 5 | `M3 × 6` **ISO 10642 CSK** + `5 × Ruthex M3 × 4` inserts | Flush countersunk (`0.2 mm` recessed); `6.5 mm` spoke gives `2.0 mm` floor behind insert |
| **Drum → Roll RS03 housing** | 8 | `M4 × 10` **ISO 7984 low-head** + `Ø8` DIN 433 washer | `0.2 mm` recessed in `3.5 mm` CB; `4.2 mm` bridge; `6.5 mm` into `8 mm` RS03 thread |
| **Rear Cap → Drum** | 3 | `M2.5 × 14` (or `× 16`) thread-forming for plastics | Into `Ø2.1` pilots inside `2.5 mm` locating collars (`r = 50.6`); **do not use `M2.5 × 18`** |
| **Fork Front → Roll RS03 output** | 6 | `M4 × 18` SHCS | `5.6 mm` into `6 mm` blind RS03 thread; **`M4 × 20` bottoms** |
| **Fork Front → Roll RS03 locating pins** | 3 | `Ø4 × 12` steel dowel pin (hand-ream bores `Ø4.00`) | `5.0 mm` in RS03 + `7.0 mm` in `7.5 mm` blind Fork Front bores (zero breakthrough) |
| **Fork Front → Yaw RS02 body (`optC`)** | 6 | `M3 × 14` SHCS + `Ø6` (`DIN 433` or standard) washer | All 6 screws clear of front cheek (`24/144/184/224/304/344°`); `5.5 mm` into `8 mm` RS02 thread; `SEAT_RI = 33.0` |
| **Fork Rear → Fork Front** | 6 | `ISO 7380` M4 button head (`2 × M4 × 10` inner, `4 × M4 × 8` outer) + `6 × Ruthex M4 × 8.1` inserts | `9.2 mm` deep insert bores inside `11.5 mm` bosses; all 6 bolts clear of wire channels |
| **Hub E2 → Yaw RS02 output** | 6 | `M4 × 30` SHCS + `Ø9 × 0.8` flat washer (2 holes hand-reamed `Ø4.00` at `-142°/38°`) | `5.2 mm` into `6.5–7 mm` blind RS02 thread; **never `M4 × 35`**, **snug only** |
| **Upper Arm Halves (seam)** | 4 | `M3 × 18` SHCS + `4 × Ruthex M3 × 5.7` inserts (front half) | Heads recessed in back-half posts |
| **Upper Arm → Hub E2 lugs** | 2 | `M3 × 25` SHCS + `2 × Ruthex M3 × 5.7` inserts + printed `r1e` hub shim ring (`0.30–1.10 mm`) + printed `Ø3.4` `r1g` lug shims (`0.25–0.75 mm`) | `R1e/R1g` full-ring ridge (`Y_max = 301.3`, `0.70 mm` drop); trial-fit shim ring + lug shims for zero play; bolts free in hub `Ø3.8` lug bores |
| **Elbow RS02 Ring → Elbow RS02** | 6 | `M3 × 20` **DIN 912 SHCS** + `Ø6` flat washer | `3.70 mm` radial wall on stepped rear bore (`r = 29.5`); `5.8 mm` into `8 mm` RS02 thread |
| **Elbow Stub Retainer → Split Stub** | 2 | `M2.5 × 8` **ISO 10642 CSK** thread-forming for plastics | Clamps front/back split `6808` stub halves + holds `6808` inner race + seats OTS `25 mm` grommet |
| **Forearm Halves (seam)** | 4 | `M3 × 18` SHCS + `4 × Ruthex M3 × 5.7` inserts (outboard half) | Upper posts at `Y = 156.5` (`+2.6 mm` above official 2026 RS00) |
| **Forearm Inboard Cheek → Inboard Shell** | 4 | `M3 × 8` **ISO 7380** button head + **`4 × Ruthex M3 × 4.0`** short inserts | **SHORT `M3 × 4.0` inserts required** (`organic_parts.py:551` lap bores are `4.8 mm` deep for `6.5 mm` coil pocket — `M3 × 5.7` bottoms out!); heads recessed `0.35 mm` below pocket floor |
| **Forearm Outboard Cheek → Outboard Shell** | 4 | `M3 × 8` **ISO 7380** button head + `4 × Ruthex M3 × 5.7` inserts | Standard `M3 × 5.7` inserts inside outboard cheek disc |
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
1. **Install all heat-set inserts at `260–280 °C`** (hand-clear holes with `Ø4.0` drill for `M3` / `Ø5.6` for `M4` before pressing straight in):
   - Drum spokes (`5 × M3×4`), Fork Front joint bosses (`6 × M4×8.1`), Upper Arm Front (`6 × M3×5.7`), Forearm Outboard Shell (`4 × M3×5.7`), **Forearm Inboard Shell lap (`4 × M3×4.0` SHORT)**, Forearm Outboard Cheek (`4 × M3×5.7`), Forearm Belly Rim (`6 × M3×5.7`), Yaw Hub (`6 × M3×5.7` axial + `2 × M3×4` radial), Wrist Plate (`6 × M3×5.7` wrist + `6 × M3×4` pack + `2 × M3×4` radial).
2. **Hand-ream locating bores (`Ø4.00 H7`):** `torso_rotor_spacer` (`3×`), Drum pitch pad (`3×`), Fork Front roll boss (`3×`), Hub E2 top (`2×` at `-142° / 38°`).
3. **Fit silicone grommets:** Snap one OTS `25 mm` silicone grommet into Shoulder Rear Cap (`Z = -44.8..-47.3` rear collar) and one into `upper_arm_elbow_stub_retainer_left`.
4. **Bench-prepare motors & harnesses:**
   - Pre-sleeve Power (`PTN0.25BK`) and CAN (`PTN0.13BK`) leads with hot-knifed ends + adhesive heat-shrink.
   - Bolt **`drive_shaft`** onto the **RS00 output** (`6 × M3×8`) BEFORE installing RS00 into `stub_ring`.
   - Slide **`stub_ring`** over RS00 housing (`6 × M3×12`), fit upper `6808-2RS` + printed `11 mm` inner/outer spacers + lower `6808-2RS`, bolt the **`stub_nut` retainer collar** (`3 × M2.5×8`), slide **`hub`** + `Ø52` wave washer over outer races, thread `12 mm` FFC clock-spring through `stub_ring` slot & `drive_shaft` window, and bolt **`drive_plate`** (`6 × M3×10`) onto `hub` engaging the 6-tooth spline.

### Stage B — Shoulder Assembly (Pitch → Roll → Yaw)
5. **Prepare Stage 1 Torso Pitch Cup (`torso_pitch_cup_left`):** Route pre-sleeved torso trunk (`PTN0.25BK` power + `PTN0.13BK` signal) through the Stage 1 `X = 108` torso pitch collar (do NOT install legacy `shoulder_pitch_loop_cover_left`).
6. **Bolt Flange Ring onto Drum spokes** (`5 × M3×6` ISO 10642 CSK, flush).
7. **Bolt Roll RS03 into Drum** (`8 × M4×10` ISO 7984 low-head + `Ø8` washers through front lip). Leave `top_port_cap` off for connector access.
8. **Bolt Drum + `2.50 mm` `PET-GF15` `torso_rotor_spacer` onto Pitch RS03 output:** Fit `3 × Ø4×16 mm` ISO 2338 hardened steel dowels through `torso_rotor_spacer` into Pitch RS03 + Drum `PAD`, then fasten `6 × M4×20` Class `12.9` SHCS + `Ø9 × 0.8` washers through the `0°` driver port (confirm `2.0 mm` rotating clearance to `torso_pitch_cup_left`).
9. **Thread Shoulder Harness through Happy Curves Drum Conduits:** Feed sleeved Power (`PTN0.25BK`) and Signal (`PTN0.13BK`) leads from `torso_pitch_cup_left` through Flange Ring `TRUNK_HOLE` → curved 3D Bezier `TRUNK_P_CH` / `TRUNK_S_CH` → branch Roll RS03 tap via `BRANCH_P` / `BRANCH_S` into `TOP_WINDOW`, plug into Roll RS03, and snap `top_port_cap` flush.
10. **Seat Rear Cap onto Drum:** Route continuing arm trunk along the open-front `SPOKE_P` / `SPOKE_S` channels and out through the OTS `25 mm` silicone grommet. Align the 3 locating collars on Drum rear face and fasten `3 × M2.5×14` screws.
11. **Bench-mount Yaw RS02 onto Fork Front (`FORK_REV = optC`):** Clock RS02 `+80°` so in-use XT30(2+2) socket faces straight rear (`268°`). Fasten all `6 × M3×14` + `Ø6` washers (`snug only`), plug XT30(2+2)-F straight into rear plug bay, and **verify 24 h snugness check** before closing onto Drum.
12. **Mount Fork Front onto Roll RS03 output:** Fit `3 × Ø4×12` pins + `6 × M4×18` screws. Press `6808-2RS` into **Fork Rear** (`Ø52.1` housing — verify zero-play hand push).
13. **Route Fork Rear Harness & Close Fork:** Slide Fork Rear bearing onto Rear Cap stub, guide Power (`PTN0.25BK`) and Signal (`PTN0.13BK`) loom + Yaw RS02 tap down `CH_P` / `CH_S` around the `R24` yaw exit into the fork skirt, and fasten `6 × ISO 7380 M4` button heads (`snug only`).

### Stage C — Hub E2 → Upper Arm → Elbow → Forearm
14. **Mount Hub E2 onto Yaw RS02 output:** Fasten `6 × M4×30` + `Ø9` flat washers (`snug only`, 2 screws in reamed holes). Lay the continuing arm harness flat in the `8.5 mm` dish (`~180°` yaw loop) and feed down through the widened `6.2 × 14.5 mm` `P12` dog-leg tunnel into the hub bore; tie strain-relief at the adjacent boss tube.
15. **Mount Elbow RS02 into Elbow RS02 Ring Rev 2:** Fasten `6 × M3×20` DIN 912 + `Ø6` washers (`snug only`).
16. **Wire Upper-Arm Neck Fuse & Close Upper Arm Halves:** Solder + adhesive-heatshrink `18 AWG` leads onto **Keystone `3568`** PC pins, snap holder + **`10 A / 58 V` MINI Littelfuse `0997010.WXN`** into the integrated back-half cradle, splice the Elbow RS02 + Forearm/Wrist power drop downstream of the fuse, tie harness to `R1h` tie bridge, seat Elbow RS02 Ring onto back-half keys, route forearm/wrist loom out the split `6808` stub, trial-fit the **`r1e` hub shim ring** (between `Y = 301.3` lowered end face and Hub E2 disc) + **`Ø3.4` `r1g` lug shim plates** for zero play, place front half, and fasten `4 × M3×18` seam screws + `2 × M3×25` hub lug screws.
17. **Clamp Split Elbow Stub & Fit `6808` Bearing:** Press `6808-2RS` onto the closed split stub (`Ø40.0`), then bolt **`upper_arm_elbow_stub_retainer_left`** (`2 × M2.5×8` flush CSK, with its OTS `25 mm` silicone grommet pre-installed) onto the stub tip.
18. **Assemble Forearm Shells, Cheeks & Yaw Stack:**
    - Bolt `cheek_inboard` to `shell_inboard` (`4 × M3×8` button heads, recessed below pocket floor) and `cheek_outboard` to `shell_outboard` (`4 × M3×8`).
    - Slide `shell_inboard` (`6808` bore) onto Elbow `6808-2RS` outer race, coil the elbow-to-forearm loom flat inside the `6.5 mm` inboard pocket and down the `14.0 mm` `POCKET_DROP` into the belly, and snap `cap_inboard` flush.
    - Seat the pre-assembled RS00 + Yaw Stack (`stub_ring`) onto the forearm rim (`6 × M3×10`), plug RS00 XT30(2+2) inside the belly, install `120 Ω` CAN terminator at the wrist drop, close `shell_outboard` onto Elbow RS02 output (`3 × Ø4` pins + `6 × M4×18`) and forearm seam (`4 × M3×18`), snap `cap_outboard`, and fit lower forearm shells + `wrist_plate`.

---

## 4. Bambu Lab P2S Slicer Gate Checklist (`F-23` — Polymaker Fiberon `PET-GF15`)

Verify every single value in Bambu Studio before pressing Print (all `.3mf` plates generated by `cad/scripts/arm/slice_left_arm.py` preserve these keys in `different_settings_to_system`):

- **Print Plate 0 FIRST (`00_fit_coupons_black.3mf`):** Verify `6808-2RS` outer-race push fit (`Ø52.0 / 52.1 / 52.2`), `Ø40.0` stub inner-race fit, and `2.50 mm` `torso_rotor_spacer` dowel/M4 hole clearances in `PET-GF15` before starting structural plates.
- **Filament / Nozzle / Plate:** **Polymaker Fiberon `PET-GF15`** (`295 °C`, `1.43 g/cm³`, `10 mm³/s` max flow; Black `B0FBWGCBB3` + Dark Grey `B0FBWM5J8X`), **`0.4 mm` Hardened Steel nozzle** (mandatory for 15% glass fiber), **Textured PEI Plate (`75 °C`)** — **DO NOT use Cool Plate SuperTack** (risk of permanent bed adhesion/damage with PET-GF15!).
- **Drying & Cooling:** Dry spools at **`65 °C` max** in AMS 2 Pro if on MarsWork plastic spools (or `80 °C` on cardboard/HT spools). Cooling fan **OFF / minimal** (`0%` min, `20%` max, `30%` overhangs, `0%` aux fan) for maximum Z-layer weld (`HDT = 81.6 °C` as-printed; annealing optional).
- **Walls (CRITICAL — `F-23`):** **`wall_loops = 6`** on ALL structural parts (shoulder drum, rear cap, flange ring, fork front, fork rear, hub E2, pitch-rotor spacer, upper-arm halves, elbow RS02 ring, forearm shells/cheeks, yaw stack).
- **Infill:** **`100% zig-zag`** on shoulder structural parts (`hub`, `fork_front`, `fork_rear`, `drum`, `cap`, `ring`, `torso_rotor_spacer`), `elbow RS02 ring`, `stub_retainer`, `forearm cheeks`, lower forearm shells, and yaw-stack parts; **`50% zig-zag`** (with `6` full walls) on upper-arm and forearm clamshells.
- **Hardened Tree Supports:** `support_style = tree_hybrid`, `tree_support_wall_count = 2`, `support_line_width = 0.45 mm`, `support_speed = 80 mm/s`, `support_interface_speed = 60 mm/s`, `tree_support_branch_angle = 35°`, `tree_support_branch_diameter = 5 mm`, `support_top/bottom_z_distance = 0.24 mm`, `support_object_xy_distance = 0.50 mm`, threshold `45°` (**never `Tree Slim` 1-wall at `150 mm/s`**).
- **Brim:** `no_brim` on flat/wide parts (`hub`, `cap`, `ring`, `elbow RS02 ring`, `stub_retainer`, `cheeks`, `caps`, `shims`, `spacer`, yaw-stack turned parts); `5 mm outer_only` on tall upright/clamshell parts (`drum`, `fork_front`, `fork_rear`, upper-arm/forearm shells).

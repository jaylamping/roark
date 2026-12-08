# Left Arm Master Assembly Sequence, Print Manifest & Hardware BOM

Applies to the clean-sheet **North Star R01-D Left Arm** (5-DOF, modeled natively in SolidWorks directly in the Stage 1 Torso Frame with exact identity transforms `I4` — zero shift offsets), printed in **Polymaker Fiberon `PET-GF15`** (`1 kg` Matte Black + `1 kg` Dark Grey spools).

Every part, mounting pattern, fastener engagement, bearing seat, cable passage, and cooling vent is cross-checked against the official 2026 RobStride `RS03` / `RS02` / `RS00` actuator models, the Stage 1 Torso interface (`X_SIDE = 108.0 mm`, `Y_PITCH = 424.86 mm`, `2.50 mm` `6061-T6` / `PET-GF15` `torso_rotor_spacer` at `X = 130.0..132.5 mm`), and native SolidWorks Simulation `PET-GF15` FEA.

---

## 1. Key Geometry, Frame & Verification Summary

- **Coordinate Frame (Stage 1 Torso Frame, mm):** `+X` left (outboard), `+Y` up (bench tabletop at `Y = -65.0`, pitch/roll axis at `Y = 424.86`), `+Z` forward.
- **Primary Joint Axes:**
  - Shoulder Pitch: along `X` at `(Y = 424.86, Z = 0.0)`, mating face `X = 132.5 mm`.
  - Shoulder Roll: along `Z` at `(X = 206.0, Y = 424.86)` (`+30.64 mm` Stage 1 torso clearance at `-11°` inward roll).
  - Inverted Shoulder Yaw (`RS02`): along `Y` at `(X = 206.0, Z = 0.0)`; output bolts upward into `shoulder_yoke_front_left` (`Y = 359.5`) while the stator sits inside the upper bicep (`Y = 314.6..356.0`), dropping `XT30PB` leads straight into the hollow bicep with zero pinch.
  - Elbow (`RS02`): along `X` at `(Y = 194.86, Z = 0.0)` (`230.0 mm` upper arm length; `0°..120°` hard-stop range; cupped Dark-Grey forearm cradle with `+0.50 mm` disc / `+1.20 mm` barrel clearance).
  - Forearm Yaw (`RS00`): along `Y` at `(X = 206.0, Z = 0.0)` (`210.0 mm` forearm length; wrist end face `Y = -15.14 mm`, `+49.86 mm` above Stage 1 bench tabletop `Y = -65.0 mm`).
- **Mesh & Clearance Sign-Off:**
  - **22 / 22 watertight SolidWorks STLs:** `open_edges = 0`, `non_manifold = 0`, `zero_area = 0`.
  - **12 / 12 3D clearance checks passed (`0` interferences):** Roll `RS03` `+1.50 mm`, Inverted Yaw `RS02` `+3.25 mm` / `+0.19 mm`, Elbow `RS02` `+0.30 mm`, Elbow barrel ↔ discs `+0.60 mm`, Forearm `RS00` `+4.24 mm`, Cupped cradle `+0.50 mm`, Wrist sleeve `+9.03 mm`, Bench `+49.86 mm`, Torso `-11°` roll `+30.64 mm`.
- **Native SolidWorks Simulation `PET-GF15` FEA (conservative as-printed `EX = 3.5 GPa`, `50 MPa` bulk / `38 MPa` Z-layer):**

| Assembly | Nodes | Load Case | `p99.9` VM | Peak Away VM | `SF_bulk` | `SF_layer` | Result |
|---|---|---|---|---|---|---|---|
| 5-Slot Vented Shoulder Drum | 180k | `20 N·m pitch + 20 N·m roll + 50 N` | `11.3 MPa` | `23.8 MPa` | **2.10** | **4.30** | **PASS** |
| Strengthened Shoulder Yoke | 229k | `20 N·m roll + 17 N·m yaw + 50 N` | `12.9 MPa` | `21.6 MPa` | **2.32** | **> 3.0** (flat Z print) | **PASS** |
| Upper Arm Bicep + Barrel | 187k | `17 N·m elbow + 17 N·m yaw + 35 N` | `10.6 MPa` | `10.6 MPa` (body) | **4.71** | **3.08** | **PASS** |
| Cupped Forearm + 7 mm Clevis | 97k | `17 N·m elbow + 7 N·m yaw + 25 N` | `4.9 MPa` | `24.1 MPa` | **2.07** | **2.02** | **PASS** |
| Wrist Collar + Ø23.6 Shaft | 196k | **`14 N·m` RS00 peak stall** (`2.8×` rated) + `25 N` | `27.9 MPa` | `32.1 MPa` | **1.56 stall / 4.37 rated** | **2.06 stall** | **PASS** |

---

## 2. Bambu Lab P2S Print Manifest (`Polymaker Fiberon PET-GF15`)

All 7 sliced `.3mf` plates live in `cad/prints/arm/` (`295 °C` hardened `0.4 mm` steel nozzle, Textured PEI Plate @ `75 °C`, minimal cooling `0–20%`, 6 walls, hardened Tree Hybrid supports, **0 Bambu Studio warnings**):

| Plate (`.3mf`) | Filament | Weight (incl. supports) | Est. Time | Parts Included |
|---|---|---:|---:|---|
| `01_shoulder_drum_black.3mf` | Matte Black | `379.5 g` | `12.4 h` | `shoulder_roll_drum_left` (5-slot chimney-vented Ø114 ball) |
| `02_shoulder_yoke_black.3mf` | Matte Black | `219.7 g` | `7.8 h` | `shoulder_yoke_front_left`, `shoulder_yoke_rear_left` (printed flat on Z for continuous Y fibers) |
| `03_shoulder_caps_yaw_black.3mf` | Matte Black | `134.4 g` | `4.0 h` | `shoulder_roll_cap_left`, `shoulder_yaw_collar_ring_left`, `shoulder_roll_bezel_ring_left`, `shoulder_yoke_front_cap_left`, `shoulder_roll_drum_port_cap_left` |
| `04_elbow_discs_wrist_black.3mf` | Matte Black | `233.9 g` | `6.6 h` | `forearm_elbow_disc_inboard_left`, `forearm_elbow_disc_outboard_left`, `forearm_elbow_cap_inboard_left`, `forearm_elbow_cap_outboard_left`, `forearm_wrist_collar_left` |
| `05_upper_arm_bicep_darkgrey.3mf` | Dark Grey | `339.9 g` | `12.7 h` | `upper_arm_bicep_front_left`, `upper_arm_bicep_back_left` |
| `06_forearm_shells_darkgrey.3mf` | Dark Grey | `284.6 g` | `9.9 h` | `forearm_shell_inboard_left`, `forearm_shell_outboard_left` |
| `07_arm_internals_darkgrey.3mf` | Dark Grey | `104.7 g` | `3.4 h` | `upper_arm_elbow_rs02_ring_left`, `upper_arm_elbow_stub_retainer_left`, `forearm_wrist_stub_ring_left`, `forearm_wrist_drive_shaft_left`, `forearm_wrist_stub_retainer_left` |
| **Total** | **1 kg Black + 1 kg Grey** | **Black `967.5 g` / Grey `729.2 g`** | **56.7 h** | **22 parts (0 warnings)** |

---

## 3. Wiring Safety, Braided Loom & Grommet Architecture

### 3.1 Wire Gauges & Two-Tier 58 V Arc-Safe Fusing
- **Bus voltage:** 48 V nominal / 54.6 V full charge (13S Li-ion). Use **58 V DC / 1 kA AIC** fuses at both tiers.
- **Tier 1 (Torso PDB branch):** `20 A / 58 V DC` MINI (ATM) blade fuse (**Littelfuse `0997020.WXN`**, `1 kA AIC`) feeding the `16 AWG` (or `14 AWG`) silicone main shoulder trunk.
- **Tier 2 (Upper-Arm Hollow Bicep Tap):** **Keystone `3568`** PCB-mount MINI blade fuse holder + **Littelfuse `0997010.WXN`** (`10 A / 58 V DC / 1 kA AIC`) protecting the `18 AWG` Elbow `RS02` + Forearm `RS00` + Wrist sub-bus. Solder and insulate leads with 3:1 dual-wall adhesive heat-shrink.
- **CAN termination:** Fit one `120 Ω 1/4 W` axial terminator resistor across `CAN_H` / `CAN_L` inside the lower forearm bay.

### 3.2 Braided Loom Sleeving & Silicone Grommets
- Sleeve power runs in **Techflex `PTN0.25BK`** (1/4") and CAN twisted pairs in **`PTN0.13BK`** (1/8") with hot-knifed ends + 3:1 adhesive heat-shrink.
- Both `6808-2RS` rotary pass-throughs (`shoulder_roll_cap_left` and `upper_arm_elbow_stub_retainer_left`) use identical off-the-shelf **`25 mm` mounting-hole silicone rubber grommets** (`20 mm` wire ID, `2.5–3.0 mm` groove, `Ø30` flange OD).

---

## 4. Complete Hardware & Fastener BOM (Left Arm)

### 4.1 Actuators, Bearings & Electrical Hardware

| Qty | Item | Spec / Part Number | Location |
|---|---|---|---|
| 2 | RobStride RS03 | Official 2026 revision (`Ø93 / Ø106 lugs × 56.6`, `60 N·m` peak) | Shoulder Pitch (in torso), Shoulder Roll (in drum) |
| 2 | RobStride RS02 | Official 2026 revision (`Ø78.5 × 45.5`, `17 N·m` peak) | Inverted Shoulder Yaw, Elbow |
| 1 | RobStride RS00 | Official 2026 revision (`Ø57.0 × 52.1`, `14 N·m` peak) | Forearm Yaw (inside straight forearm cone) |
| 4 | Deep-groove ball bearing | `6808-2RS` (`40 × 52 × 7 mm`) | 1 × Shoulder Roll rear, 1 × Elbow inboard, 2 × Forearm Wrist (`18 mm` span) |
| 2 | Silicone rubber grommet | OTS `25 mm` hole / `20 mm` ID / `2.5–3.0 mm` groove | Shoulder Rear Cap bore, Elbow Stub Retainer bore |
| 1 | Pitch-rotor spacer | `2.50 mm` `torso_rotor_spacer` (`6061-T6` or `100%` `PET-GF15`) | Between Pitch `RS03` rotor (`X = 130.0`) and Drum (`X = 132.5`) |
| 1 | MINI fuse holder + 58 V fuses | Keystone `3568` + Littelfuse `0997010.WXN` (10 A) & `0997020.WXN` (20 A) | Hollow bicep sub-bus & Torso PDB branch |

### 4.2 Heat-Set Inserts, Dowel Pins & Fasteners

> **PET-GF15 insert & torque rule:** Install Ruthex brass heat-set inserts at **`260–280 °C`**. Snug all motor and insert screws by hand (`~0.3–0.4 N·m`), and re-check snugness after 24 h before closing enclosed bays.

| Joint | Qty | Fastener / Hardware | Notes |
|---|---|---|---|
| **Drum + `2.50 mm` Spacer → Pitch `RS03`** | 6 | `M4 × 20` Class `12.9` SHCS + `Ø9 × 0.8` washer | Accessed through `0°` vented port; `5.0 mm` into `6.0 mm` blind rotor thread |
| **Drum + Spacer → Pitch `RS03` pins** | 3 | `Ø4 × 16` ISO 2338 hardened steel dowel pin | Hand-ream bores `Ø4.00 H7` |
| **Drum → Roll `RS03` housing** | 8 | `M4 × 10` ISO 7984 low-head + `Ø8` DIN 433 washer | Hidden behind snap-in `shoulder_roll_bezel_ring_left` |
| **Rear Cap → Drum** | 3 | `M2.5 × 14` thread-forming for plastics | Into `Ø2.1` pilots at `0° / 125° / 270°` (`r = 50.6`) |
| **Yoke Front → Roll `RS03` output** | 6 + 3 | `6 × M4 × 18` SHCS + `3 × Ø4 × 12` steel dowels | Hidden behind snap-in `Ø59` `shoulder_yoke_front_cap_left` |
| **Yoke Front → Inverted Yaw `RS02` output** | 6 + 3 | `6 × M4 × 14` SHCS + `3 × Ø4 × 10` steel dowels | Into `7.5 mm` internal yaw bulkhead (`PCD 24.0`) |
| **Yoke Rear → Yoke Front** | 4 | `M4 × 14` SHCS + `4 × Ruthex M4 × 8.1` inserts | Enclosed inside rear squircle saddle (`Z = -32.0` split) |
| **Bicep + Yaw Collar → Inverted Yaw `RS02` stator** | 6–8 | `M3 × 16` SHCS + `Ø6` washer (`PCD 73.0`) | Clamps Dark-Grey bicep shelf + Matte-Black yaw collar skirt straight into `RS02` aluminum stator |
| **Bicep Back → Bicep Front (seam)** | 4 | `M3 × 16` SHCS + `4 × Ruthex M3 × 5.7` inserts | Bolts enter from rear (`-Z`) only; spotless front & sides |
| **Elbow `RS02` Ring → Elbow `RS02` stator** | 6 | `M3 × 20` DIN 912 SHCS + `Ø6` washer (`PCD 73.0`) | 4 shear keys lock ring into Dark-Grey elbow barrel |
| **Elbow Stub Retainer → Split `6808` Stub** | 2 | `M2.5 × 8` thread-forming | Clamps split inboard `6808-2RS` stub + seats `25 mm` grommet |
| **Outboard Elbow Disc → Elbow `RS02` output** | 6 + 3 | `6 × M4 × 16` SHCS + `3 × Ø4 × 10` steel dowels | Hidden behind snap-in `Ø66.4` `forearm_elbow_cap_outboard_left` |
| **Elbow Discs (both) → Cupped Forearm** | 6 | `M4 × 10` SHCS + `6 × Ruthex M4 × 4.0` short inserts | `3 × M4` per hidden `7.0 mm` internal clevis tongue (zero exposed tabs) |
| **Forearm Halves (rear seam)** | 2 | `M3 × 16` SHCS + `2 × Ruthex M3 × 5.7` inserts | Inboard-rear facing torso (`-Z`); top & bottom clamped `360°` by clevis & wrist stub |
| **Wrist Stub Ring → Forearm Rim** | 6 | `M3 × 10` SHCS + `6 × Ruthex M3 × 5.7` inserts | `PCD 60.0` internal rim shelf (`Y = 42..48`) |
| **Wrist Stub Ring → `RS00` housing** | 6 | `M3 × 12` SHCS (`PCD 50.0`) | Unsplit static `Ø40` twin-`6808` bearing stub |
| **Wrist Drive Shaft → `RS00` output** | 6 | `M3 × 8` SHCS (`PCD 27.0`) | **Bolt onto `RS00` output on bench BEFORE `forearm_wrist_stub_ring_left`!** |
| **Wrist Stub Retainer → Wrist Stub Ring** | 3 | `M2.5 × 8` thread-forming (`r = 16.2`) | Preloads twin `6808-2RS` inner races (`18 mm` span) |
| **Wrist Hand Interface (`forearm_wrist_collar_left`)** | 6 | `Ruthex M3 × 5.7` inserts (`PCD 50.0`) + `Ø35` pilot | `Ø24` hollow center pass-through for future hand wiring |

---

## 5. Master Bench Assembly Sequence

1. **Press all brass Ruthex heat-set inserts at `260–280 °C`** (`shoulder_yoke_front` `4× M4×8.1`, `upper_arm_bicep_front` `4× M3×5.7`, `forearm_shell_inboard` & `outboard` `3× M4×4.0` clevis each + `2× M3×5.7` seam, `forearm_wrist_stub_ring` `6× M3×5.7`, `forearm_wrist_collar` `6× M3×5.7`).
2. **Shoulder Drum → Torso Pitch `RS03`:** Seat Roll `RS03` inside `shoulder_roll_drum_left`, fasten `8× M4×10` low-head lip bolts, and snap `shoulder_roll_bezel_ring_left` flush to hide the lip bolts. Bolt drum + `2.50 mm` `torso_rotor_spacer` + `3× Ø4×16` dowels onto Stage 1 Torso Pitch `RS03` (`6× M4×20` through `0°` outboard port), then snap the vented `shoulder_roll_drum_port_cap_left` flush.
3. **Rear Cap & Roll Bearing:** Fit `25 mm` silicone grommet into `shoulder_roll_cap_left`, route arm harness through grommet, fasten Rear Cap (`3× M2.5×14`), and slide a `6808-2RS` bearing onto the rear stub.
4. **Inverted Yaw `RS02` + Shoulder Yoke:** Bolt Inverted Yaw `RS02` output upward into `shoulder_yoke_front_left` (`6× M4×14` + `3× Ø4×10` dowels). Mount `shoulder_yoke_front_left` onto Roll `RS03` output (`6× M4×18` + `3× Ø4×12` dowels) and snap `shoulder_yoke_front_cap_left` flush. Seat `shoulder_yoke_rear_left` onto the rear `6808-2RS` bearing and close with `4× M4×14`.
5. **Yaw Collar + Upper Arm / Bicep:** Slide `shoulder_yaw_collar_ring_left` up over the inverted Yaw `RS02` stator, install Elbow `RS02` + `upper_arm_elbow_rs02_ring_left` (`6× M3×20`) into `upper_arm_bicep_front_left`, clamp the bicep top shelf + yaw collar straight into Yaw `RS02` (`6–8× M3×16`), route power/CAN & Tier-2 fuse inside the hollow bicep, close `upper_arm_bicep_back_left` (`4× M3×16` from rear), and clamp the split inboard `6808-2RS` stub with `upper_arm_elbow_stub_retainer_left` (`2× M2.5×8`) + `25 mm` grommet.
6. **Forearm Wrist Stack (Bench Sub-Assembly):** Bolt `forearm_wrist_drive_shaft_left` onto `RS00` output (`6× M3×8`), slide `forearm_wrist_stub_ring_left` over `RS00` (`6× M3×12`), press twin `6808-2RS` bearings onto the unsplit stub, fasten `forearm_wrist_stub_retainer_left` (`3× M2.5×8`), and slide `forearm_wrist_collar_left` up over both outer races engaging the 6-tooth spline.
7. **Elbow Discs & Cupped Forearm:** Press a `6808-2RS` bearing into `forearm_elbow_disc_inboard_left`, seat it over the elbow stub (routing loom into the `6.5 mm` coil pocket and snapping `forearm_elbow_cap_inboard_left` flush). Bolt `forearm_elbow_disc_outboard_left` onto Elbow `RS02` output (`6× M4×16` + `3× Ø4×10` dowels) and snap `forearm_elbow_cap_outboard_left` flush. Cradle both `7.0 mm` internal clevis tongues and the `RS00`/wrist stack inside `forearm_shell_inboard_left` + `forearm_shell_outboard_left`, and fasten `6× M4×10` clevis bolts, `6× M3×10` wrist-rim bolts, and `2× M3×16` rear seam bolts.

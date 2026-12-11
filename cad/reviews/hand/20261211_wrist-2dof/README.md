# 2-DOF Hollow U-Joint Wrist & Layout 2A Forearm Bay (v3)

v3 redesign resolving the cartridge distal-bore clash, servo-to-carrier overlaps, `base_yoke` fastener conflicts, and 12-column FEA extraction bug on PR #125.

![2-DOF Hollow U-Joint Wrist & Layout 2A Forearm Bay v3](wrist_2dof_stl_renders.png)

## 1. Kinematic, Jacobian & Swivel Verification (`solve_wrist_2dof.py`)

Hardware-derived actuator datums (`2× Feetech HLS3915M-C001`, `34 × 20 × 23 mm`, `0.44 N·m` rated continuous / `1.39 N·m` peak stall, `23 mm` shaft axis along `±X`, stock CNC `25T` aluminum horns `R = 17.0 mm`):

- **U-joint center:** `(X_ROLL = 206.0, Y_UJ = -36.0, Z = 0.0) mm`
- **Left servo body & ball plane:** `Y = -3.0..+17.0`, `Z = -11.5..+22.5`, `S_L = (-15.5, +43.0, -3.0) mm` rel to `Y_UJ`, `L_ROD_L = 43.00 mm`
- **Right servo body & ball plane:** `Y = +17.5..+37.5`, `Z = -11.5..+22.5`, `S_R = (+15.5, +63.5, -3.0) mm` rel to `Y_UJ`, `L_ROD_R = 63.50 mm`
- **Palm ball-link centers:** `P_0 = (±15.5, 0.0, +14.0) mm` (`M3` ball studs along palm `±X`, `3.0 mm` standoff on `X = ±12.5 mm` ear faces)
- **1° Grid (`5,661` poses across `±55°` Pitch × `±25°` Deviation):**
  - **Reachability & branch continuity:** `5,661 / 5,661` (`100.0%`), max adjacent step `1.13°`
  - **Jacobian `|det(J)|`:** `min = 0.875`, `sign_flip = False`
  - **Signed crank sweep:** Left `[-64.1°, +63.0°]`, Right `[-63.9°, +63.2°]`, `μ_min = 24.2°`
  - **Stall torque (`1.39 N·m/servo`):** Neutral `2.29 N·m` Pitch / `2.53 N·m` Deviation; worst-case **`1.43 N·m` Pitch** `@ (-55°, -25°)` and **`1.62 N·m` Deviation** `@ (-55°, -18°)`
  - **Continuous rated torque (`0.44 N·m/servo`):** Neutral `0.72 N·m` Pitch / `0.80 N·m` Deviation; worst-case `0.45 N·m` Pitch
  - **Ball-stud swivel:** Crank max **`1.9°`**, Palm max **`26.9°`** (`3.1°` margin below `30.0°`)
  - **Unmodified P1 cartridge bore clearance (`Y = -15.14..-9.14`, `R = 24.00 mm`):** max rod outer radius = **`22.39 mm < 24.00 mm`**
  - **Peak axial rod force at stall:** `81.8 N` neutral, `199.3 N` corner stall

## 2. Expanded 10-Check 3D STL Collision Audit (`audit_wrist_2dof.py`)

| Check | Result |
| :--- | :--- |
| `forearm_bay_carrier_left` max radius vs `Ø60.8 mm` P1 throat | **PASS** (`30.18 mm < 30.40 mm`) |
| `servos_vs_carrier` (`2× HLS3915M` + `6× HLS3606M`) | **PASS** (`0` hits) |
| `rod_vs_cartridge` (unmodified P1 cartridge distal bore) | **PASS** (`0` clashes) |
| `horn_vs_cartridge` | **PASS** (`0` clashes) |
| `horn_vs_base` | **PASS** (`0` clashes) |
| `horn_vs_carrier` | **PASS** (`0` clashes) |
| `palm_vs_spider` | **PASS** (`0` clashes) |
| `spider_vs_base` | **PASS** (`0` clashes) |
| `palm_vs_base` | **0 clashes through `±44°` pitch** (`6` extreme poses at `-55°` pitch) |
| `rod_vs_base` | **0 clashes through `±44°` pitch** (`5` extreme poses at `+55°` pitch) |

## 3. Verified 12-Column FBD FEA (`fea_wrist_2dof_results.json`)

Extracted via `run_fea_v2.py`'s 12-column `GetStress(0, 1, NUL, 3)` parser with bearing loads applied at each `MR84ZZ` seat center (`240 N` corner axial shear + `14.7 N` payload + `0.50 N·m` yaw force couple; `81.8 N/ear` neutral stall on `palm_yoke`):

| Part | PET-GF15 Mass (`1.43 g/cm³`) | `VM_away` (MPa) | `Layer_Y` (MPa) | PET-GF15 SF (Bulk / Layer) | CNC 6061-T6 Mass / SF (`276 MPa`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `forearm_bay_carrier_left` | `26.6 g` | — | — | — | Printed PET-GF15 |
| `hand_wrist_base_yoke_left` | `21.1 g` | `42.12` (`p99.9 = 23.1`) | `46.95` | `1.19 / 0.81` (FAIL) | `39.8 g` / **`6.55`** (**PASS**) |
| `hand_wrist_palm_yoke_left` | `17.2 g` | `41.76` (`p99.9 = 38.3`) | `37.34` | `1.20 / 1.02` (FAIL) | `32.4 g` / **`6.61`** (**PASS**) |
| `hand_wrist_spider_ring` | — | `5.37` | `3.06` | — | `5.7 g` / **`51.37`** (**PASS**) |
| `hand_wrist_horn_25t_ref` (×2) | — | — | — | — | `3.3 g` (stock CNC 25T) |

**Engineering takeaway:** True 12-column FBD FEA confirms `~42 MPa` peak stress in both U-joint yokes under `2.29 N·m` stall — suitable for low-load PET-GF15 bench mockups, while **CNC 6061-T6 aluminum** for all three U-joint gimbal parts (`base_yoke`, `spider`, `palm_yoke` = `77.9 g` total) clears `SF ≥ 6.5` everywhere and eliminates horizontal printed bearing-bore out-of-roundness.

**Corrected mass rollup (using `106.7 g` P1 cartridge from `p1_mass_summary.json`):**
- `197.6 g` (8 servos) + `106.7 g` (P1 cartridge shell) + `26.6 g` (`forearm_bay_carrier_left`) + `77.9 g` (CNC 6061 U-joint) + `3.3 g` (2× CNC horns) + `~18 g` (PCB, `MR84ZZ`, `M3` turnbuckles/fasteners) = **`~430 g`** (`~396 g` with PET-GF15 yokes) vs the initial `370 g` cartridge target.

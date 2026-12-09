# Body shell (`R01-D`)

The torso's removable outer cosmetic panels.

**Current design (`North Star v10.1`):** The Stage 1 torso uses **10 modular, single-body `3.2 mm` `R01-D` cosmetic panels** (Polymaker Fiberon PET-GF15 Dark Grey + Matte Black) wrapping the rigid modular upper core (`torso_upper_core`) and already-printed `torso_lower_truss` with **`0` real collisions across all 16 full-robot audit categories** (including seated `±0.20 mm` boss draw-up) and `100%` Bambu Lab P2S (`256 × 256 × 256 mm`) single-piece fit:

- **Full architecture, packaging gates, and visual North Star:** [hardware/torso/README.md](../torso/README.md)
- **Single source of truth for dimensions & Bambu P2S envelopes:** [cad/scripts/torso/dims.py](../../cad/scripts/torso/dims.py)
- **Parametric SolidWorks builder:** [cad/scripts/robot/build_shell_cad.py](../../cad/scripts/robot/build_shell_cad.py)

## 10-panel split (Bambu P2S `256 mm³` single-piece fit — true STL envelopes)

| Panel | Color | True STL Size (`X × Y × Z`, mm) | Mounting & key features |
| --- | --- | --- | --- |
| `shell_chest_front` | Dark Grey | `249.67 × 250.00 × 124.19` | Broad, chiseled edge-to-edge architectural chest plates + crisp vertical sternum channel (`Y = 226..476`, parabolic lower arch `Y = 274`, `R1.0` hem/armhole fillets, relieved `Z = +0.40 mm` side split, hidden lower-arch inner finger-pull relief with `≥ 2.40 mm` unbroken front skin); **100% screw-free, vent-free exterior**; `4×` internal `Ø19 mm` standoff bosses with precision stepped shear-locating striker sockets (`Ø12.5 × 2.3 mm` upper at `(±86, 374)`, `Ø13.2 × 2.3 mm` lower at `(±64, 320)`) + `Ø10.5 × 3.1 mm` N52 magnet pockets. |
| `shell_chest_rear` | Dark Grey | `249.50 × 250.00 × 118.12` | Sweeping Class-A diagonal shoulder-to-rib rear carapace (`Y = 226..476`, shallower parabolic rear arch `Y = 254`, `R1.0` fillets, relieved `Z = -0.40 mm` side split) with 3 parallel stealth exhaust louvers per side (`1,414 mm²`); `4×` internal `Ø13 mm` standoff bosses with `R0.8` beveled recessed `Ø6.6 mm` rear counterbores (`5.0 mm` clamp flange at `Z = -85.2..-80.2`) for `M3×12` SHCS (use a `≥ 30 mm` reach `2.5 mm` hex driver). |
| `shell_shoulder_yoke` | Dark Grey | `247.41 × 55.75 × 223.66` | Seamless 1-piece 360° trapezius dome (`Y = 476.25..532.0`, `≥ 2.46 mm` dome-flank thickness, `0.25 mm` `R0.6` V-beveled seam continuing front & rear contours with `≤ 2.2°` tangency, flat `4.5 mm` bed-contact rim); 2-row vertical-wall rear exhaust louvers (`Y = 480.5..491.5`, `694 mm²`, combined `2,108 mm²` = `125–133%` of dual 40 mm roof-fan annulus); flush `Y = 503.0` `NECK_BOSS` bolted bridge (`4× M4` on `PCD 50`, `Ø9.0` wrench channels), `Ø26` center cable bore + `10 mm` front `+Z` `W_IMU` slot, cylindrical `r = 35.95 mm` neck register, and `3× Ø5.3 × 2.10 mm` N52 magnet pockets at `Y = 526.6`. |
| `shell_neck_cap` | Matte Black | `81.69 × 17.20 × 81.70` | Beveled `Ø80 mm` neck puck (`Y = 526.8..544.0`, centered at `Z = +1`) with `r = 35.55 mm` concentric spigot (`0.40 mm` radial register) and `3× Ø5.3 × 2.10 mm` N52 magnet pockets (`0.40 mm` seated air gap) concealing all `4× M4` yoke bolts. |
| `shell_pitch_collar_{left,right}_{front,rear}` (`4×`) | Matte Black | `33.00 × 136.29 × 67.62` (front) / `66.77` (rear) | Keyed **2-piece split bolted** shoulder socket bezels (`|X| = 109.0..142.0`, `1.00 mm` clamping split at `Z = ±0.50 mm`, print flat with zero overhangs); `r_in = 55.90 mm` clamp fit on `torso_pitch_cup` (`r = 55.80 mm`) + twin `0°/180°` keyway pockets; `2×` hidden inboard `8.0 mm` `M3×12` clamp ears (`|X| = 109.0..117.0`, fully open straight-through `Ø6.2` counterbores); rear halves include the coaxial rounded umbilical exit arch (`Y = 414..436, Z = -70..-50`). |
| `shell_waist_front` | Matte Black | `197.99 × 163.00 × 103.60` | Straight 2-station ruled V-taper lower front (`3.2 mm` wall, `Y = 115..278`, relieved `Z = +0.40 mm` side split, `+2.0..2.2 mm` corner clearance over already-printed `torso_lower_truss`); oblique vents at `Y = 158..222`; `2×` internal `Ø19 mm` stepped shear-locating magnetic standoff bosses (`Ø13.2 × 2.3 mm` striker socket + `Ø10.5 × 3.1 mm` magnet pocket) at `(±64, 140, +80)`. |
| `shell_waist_rear` | Matte Black | `197.99 × 163.00 × 103.60` | Bolted rear lower service hatch (`3.2 mm` wall, `Y = 115..278`, relieved `Z = -0.40 mm` side split) with widened `46 × 28 mm` `XT90S` finger-access bezel (`Y = 145..173`) and `2×` internal `Ø13 mm` standoff bosses + recessed `Ø6.6 mm` counterbores (`5.0 mm` flange) at `(±64, 140, -80)`. |

## Hidden shell-to-frame mounting hardware BOM

| Qty | Fastener / Hardware | Location | Notes |
| --- | --- | --- | --- |
| `6×` | `Ø10 × 3 mm` N52 neodymium disc magnets | `shell_chest_front` (`4×`), `shell_waist_front` (`2×`) | CA-glue bottomed into `Ø10.5 × 3.1 mm` inner pockets (`Z = 82.5..85.6`) -> `0.50 mm` anti-chip gap above steel striker when boss lip seats onto skeleton `Z = +80.0`. |
| `6×` | Stock `Ø12.0 × 2.0 mm` countersunk alloy-steel striker disc + flush `M3 × 8` ISO 10642 flat-head screw | Front `M3 × L6` (`d1 = 5.0`) brass inserts on `torso_upper_core` `(±86, 374, +80)` (`Ø4.0` pilots) & already-printed `torso_lower_truss` `(±64, 140/320, +80)` (`Ø4.3` direct fit!) | Nests `2.0 mm` deep inside the `Ø12.5` (upper) / `Ø13.2` (lower) `× 2.3 mm` outer shear-locating boss socket for positive vertical shear capture AND 1-second tool-free quick-release. |
| `6×` | `M3 × 12` SHCS (black oxide) | `shell_chest_rear` (`4×`), `shell_waist_rear` (`2×`) | Seats into `Ø6.6 mm` recessed rear counterbores (`5.0 mm` flange) into rear `M3 × L6` brass inserts. |
| `4×` | `M3 × 12` SHCS + `4×` `M3 × L6` (`d1 = 5.0, d2 = 4.2`) brass inserts (`Ø4.20 mm` pilots) | `shell_pitch_collar_{left,right}` front → rear hidden inboard clamp ears (`|X| = 113.0`) | Clamps the 2-piece keyed split collars onto `torso_pitch_cup` (`Z = ±0.50` clamping gap, straight `+Z` driver access before front chest/yoke install). |
| `4×` | `M4 × 12` SHCS + `4×` `M4 × L8` (`d1 = 6.0, d2 = 5.2`) brass inserts | `shell_shoulder_yoke` → `torso_upper_core` `NECK_BOSS` (`PCD 50`, `45°/135°/225°/315°`) | Accessible straight down through `Ø9.0 mm` wrench channels in the `Y = 503.0..509.0` bridge deck. |
| `6×` | `Ø5 × 2 mm` N52 neodymium disc magnets (`3` matched pairs) | `shell_shoulder_yoke` (`3×` at `Y = 526.6`) ↔ `shell_neck_cap` (`3×` at `Y = 526.8`) | Located at `(±30.6, +1.0)` and `(0.0, -29.6)`; keeps `+Z` clear for `W_IMU` and snaps `shell_neck_cap` flush over the `4× M4` yoke bolts. |

> **Already-printed `torso_lower_truss` bench-fit note:** On the already-printed Rev 4 `torso_lower_truss`, the `8×` shell-mount bores at `(±64, 140/320, ±80)` are `Ø4.30 mm` (`0.1 mm` over the `d2 = 4.2 mm` pilot tip, biting cleanly into the `d1 = 5.0 mm` knurl of the standardized `M3 × L6` brass inserts without through-nuts or truss reprint). Drill the `4×` top corner `Ø5.3 mm` bores out to `Ø6.3 mm` (`1/4"`) for `M5 × L10` (`d1 = 7.0`) inserts.

## Assembly order

1. Install the standardized double-chevron brass heat-set inserts (`M2.5 × L4 / L2.5` in `Ø3.2`, `M3 × L6` in `Ø4.0` locked upper core / `Ø4.2` unprinted parts / `Ø4.3` printed lower truss, `M4 × L8` in `Ø5.6` locked upper core, `M5 × L10` in `Ø6.3` / `1/4"` drilled lower-truss corners, `M6 × L10` in `Ø7.3 × 12.1` pedestal pilots) plus the `6×` front `Ø12 × 2 mm` countersunk steel striker discs (`M3 × 8` ISO 10642).
2. Wrap each keyed 2-piece `shell_pitch_collar_{left,right}_{front,rear}` around `torso_pitch_cup` (aligning the twin `0°/180°` keyways and passing `W_L/R_ARM_S0` through the rear umbilical arch) and fasten the `2× M3×12` inboard clamp bolts per side — works with both arms installed.
3. Bolt `shell_waist_rear` (`2× M3×12`) and `shell_chest_rear` (`4× M3×12`, using a `≥ 30 mm` reach `2.5 mm` hex driver) to the rear skeleton spine. *(Optional aesthetic polish: back the rear louvers with dark acoustic/dust mesh and fit a matte-black silicone grommet in the rear pitch-collar umbilical arch.)*
4. **Zero-glint seam tape (required):** Apply a `6 mm` strip of `≤ 0.5 mm` matte-black adhesive felt/flock tape inside the yoke's `4.5 mm` lower rim (extending `2 mm` down) and behind the `Z = ±0.40 mm` chest/waist side splits to block level-eye daylight across the shadow seams without sacrificing flat bed-print faces.
5. Drop `shell_shoulder_yoke` onto `NECK_BOSS` (routing `W_IMU` through the `Ø26` bore and `10 mm` front slot), tighten `4× M4×12` SHCS from above, and snap `shell_neck_cap` on top.
6. Snap `shell_waist_front` and `shell_chest_front` onto the `6×` front stepped shear-locating magnetic standoffs.

## Kinematic & clearance notes

- **Armhole & split-collar clearance:** Circular `r = 65.0 mm` armhole encapsulates `shell_pitch_collar` (`r = 64.2` sleeve, `r = 68.0` outer bevel, `r_in = 55.9 / 52.0` stepped bore clamping `torso_pitch_cup` `r = 55.8` and clearing PR #109 drum by `+1.6 mm` radial).
- **Shoulder roll & forearm self-collision:** PR #109 left/right arms have physical shoulder-roll hard stops at **`0°..155°`** (`[0.0, 2.705] rad`); update `left_shoulder_roll.hard_rad` in `config/skeleton.yaml` via its own dedicated 1-file hardware PR per `conventions/skeleton.md`, and enforce coupled forearm-to-torso self-collision bounds in motion planning when shoulder pitch + yaw + elbow flex bring the forearm inward across the chest/waist.

## Rules for every shell print file

- List every changed setting in the 3MF's `different_settings_to_system`, or Bambu Studio reloads the preset defaults on open (for example, infill drops to 15 %).
- Before shipping, scan each exported mesh for stray bodies, spikes, slivers, and thin walls, and generate an all-sides picture sheet that includes the bed side.
- Use tree supports where needed (`shell_pitch_collar` halves print flat on `Z = ±0.50` with zero supports; `shell_shoulder_yoke` prints flat on its `4.5 mm` `Y = 476.25` rim). Use normal supports only where a face needs a flat slab.

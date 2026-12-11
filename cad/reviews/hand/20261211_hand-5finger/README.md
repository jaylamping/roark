# Layout 2A 5-Finger Motor-Free Hand (North Star Sculpted CAD)

Left-hand 19 mm ultra-slim motor-free anthropomorphic hand for the Roark 5'0" humanoid (`X_ROLL = 206.0`, `-Y` distal, `+Z` palmar). Bolts directly to `hand_wrist_palm_yoke_left` at `Y = -58.5 mm` (`4x M3` at `X0 ± 21.0, Z = ±4.5 mm`, central `Ø9.5 mm` hollow Bowden entry). Zero motors in the palm or fingers; all 6 hand drives sit in the Option P1 forearm cartridge and route through the hollow 2-DOF U-joint wrist via `Ø1.6 mm` PTFE micro-Bowden sheaths.

![North Star 5-Finger Hand STL Renders](hand_5finger_stl_renders.png)

## Kinematics & 3D Precision Pinch (`cad/scripts/hand/solve_hand_5finger.py`)

Each finger scales the Phase 1 closed-loop double-4-bar linkage (`solve_4bar.solve_fourbar_step`):

| Finger | Length (mm) | Phalanges `L1 / L2 / L3` (mm) | MCP Curl Range | Min Transmission `μ_min` |
| --- | ---: | ---: | ---: | ---: |
| Index | 78.0 | 38.0 / 22.0 / 18.0 | `0° .. 90°` | `43.6°` |
| Middle | 84.0 | 41.0 / 24.0 / 19.0 | `0° .. 90°` | `43.8°` |
| Ring | 78.0 | 38.0 / 22.0 / 18.0 | `0° .. 90°` | `43.6°` |
| Pinky | 64.0 | 31.0 / 18.0 / 15.0 | `0° .. 90°` | `43.7°` |
| Thumb (2-DOF) | 62.0 | 34.0 / 28.0 | Opp `0°..75°`, Flex `0°..70°` | — |

- **Thumb-to-Index 3D Precision Pinch:** `1.22 mm` fingertip separation at `index = 57°`, `thumb_opp = 56°`, `thumb_flex = 36°`.
- **Thumb-to-Middle 3D Precision Pinch:** `1.53 mm` fingertip separation at `middle = 65°`, `thumb_opp = 62°`, `thumb_flex = 50°`.
- **Thumb CMC:** `(X0 + 34.0, -102.0, +6.0)` mm with `38°` radial cant and `32°` palmar cant.

## SolidWorks Parts & Mass (`cad/scripts/hand/build_hand_5finger.py`)

All 8 parts are built as compound-curved multi-station superellipsoid lofts (`loft_organic_y`) matching the North Star Dark Grey + Matte Black Polymaker Fiberon PET-GF15 (`1.43 g/cc`) industrial design language:

1. `hand_palm_chassis_left` — Dorsal half (`Z <= +2.5 mm`) of the 6-station superellipsoid palm, internal `5.0 mm` Bowden routing bay, `2x M3` dorsal wrist inserts, `4x` MCP clevis cheeks (`MR52ZZ` bearing seats, `Ø2.6 mm` pin clearance, Loop-1 pin `A` bores, `Ø1.84 mm` PTFE sheath anchors), `2x M2.5` thumb CMC inserts, `6x M2.5` cover inserts.
2. `hand_palm_cover_left` — Removable palmar half (`Z >= +2.5 mm`) with recessed anatomical palmar creases dividing the 3 North Star grip pad zones (thenar, hypothenar, distal metacarpal), `6x M2.5` counterbored screws, thumb CMC relief, and `2x M3` palmar wrist inserts.
3. `hand_thumb_cmc_mount_left` — Sculpted `MR52ZZ` rotary opposition turret bolting to the radial palm edge (`2x M2.5`).
4. `hand_finger_prox_78` — 5-station elliptical/pill-shaped 38 mm proximal phalanx with mid-phalanx waist, `3.6 mm` internal 4-bar slot, MCP clevis shoulders, and `Ø2.06 mm` dowel bores.
5. `hand_finger_mid_78` — 5-station elliptical/pill-shaped 22 mm middle phalanx with `3.6 mm` internal 4-bar slot and `Ø2.06 mm` dowel bores.
6. `hand_finger_dist_78` — 5-station bullet-domed 18 mm fingertip with internal `3.0 mm` Loop-2 lever tang and `Ø2.06 mm` dowel bores.
7. `hand_thumb_prox` — 5-station elliptical 34 mm thumb proximal phalanx with `3.8 mm` internal tendon slot.
8. `hand_thumb_dist` — 5-station bullet-domed 28 mm thumb tip.

### Printed Mass Summary (from exported SolidWorks STLs)

| Group | 100% Solid PET-GF15 | ~70% Printed (4 walls / 25% gyroid) |
| --- | ---: | ---: |
| Palm chassis + cover + thumb CMC | 107.9 g | 75.5 g |
| 4 Fingers (scaled Index/Mid/Ring/Pinky) | 44.8 g | 31.4 g |
| Opposable Thumb | 12.2 g | 8.5 g |
| **Total Printed Plastic** | **164.9 g** | **115.4 g** |
| **Complete Hand (+ ~25 g pins/MR52ZZ/springs)** | — | **~140.4 g** (target `< 175 g`) |

## Scope & Known Follow-Ups

- This revision establishes the 5-finger kinematic/pinch-opposition envelope, sculpted North Star exterior/clamshell CAD, wrist mounting interface, and mass budget.
- Follow-up work before printing: explicit 4-bar coupler links (`Loop 1` & `Loop 2` stainless/PET-GF15 bars) and thumb flexion/opposition tendon anchor/pulley details, swept full-range finger/thumb/palm mesh-mesh interference audit, and SolidWorks FEA on the MCP clevises and wrist root flange under peak grasp load.

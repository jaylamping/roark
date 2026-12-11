# Layout 2A 5-Finger Motor-Free Hand (v2 North Star Sculpted CAD)

Left-hand 19.0 mm ultra-slim motor-free anthropomorphic hand for the Roark 5'0" humanoid (`X_ROLL = 206.0`, `-Y` distal, `+Z` palmar). Bolts directly to `hand_wrist_palm_yoke_left` at `Y = -58.5 mm` (`4x M3` at `X0 ± 21.0, Z = ±4.5 mm`, centered `Ø9.5 mm` hollow Bowden entry). Zero motors in the palm or fingers; all 6 hand drives sit in the Option P1 forearm cartridge and route through the hollow 2-DOF U-joint wrist via `Ø1.6 mm` PTFE micro-Bowden sheaths.

![North Star 5-Finger Hand STL Renders](hand_5finger_stl_renders.png)

## Kinematics & Pad-to-Pad Precision Pinch (`cad/scripts/hand/solve_hand_5finger.py`)

Each finger scales the Phase 1 closed-loop double-4-bar linkage (`solve_4bar.solve_fourbar_step`) matching `cad/hand/hand_requirements.md` (`78 / 86 / 80 / 64 mm`, `18.5 mm` MCP pitch):

| Finger | Length (mm) | Phalanges `L1 / L2 / L3` (mm) | MCP Curl | `μ_min` | Tendon Stroke (`R=7.5`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Index (`78`) | 78.0 | 38.0 / 22.0 / 18.0 | `0°..90°` | `43.7°` | `11.8 mm` |
| Middle (`86`) | 86.0 | 42.0 / 24.5 / 19.5 | `0°..90°` | `43.8°` | `11.8 mm` |
| Ring (`80`) | 80.0 | 39.0 / 22.5 / 18.5 | `0°..90°` | `43.7°` | `11.8 mm` |
| Pinky (`64`) | 64.0 | 31.0 / 18.0 / 15.0 | `0°..90°` | `43.6°` | `11.8 mm` |
| Thumb (2-DOF) | 62.0 | 34.0 / 28.0 | Opp `0°..95°`, Flex `0°..80°` | — | — |

- **Physical 2-DOF Thumb CMC:** Fixed world-Y `MR52ZZ` turret at `(X0 + 36.5, -86.0, +4.0)` (`0°..95°` opposition sweeps a `65.6 mm` 3D arc at `0°` flex) + moving carrier (`hand_thumb_cmc_carrier_left`) carrying the canted flexion hinge (`pitch=38°`, `abduct=18°`, `pronation=65°`).
- **Thumb-to-Index Pad-to-Pad Pinch:** `1.75 mm` pad gap (`n·n = -0.59`) at `index=58°`, `opp=54°`, `tflex=5°` (`PASS <= 2.5 mm`).
- **Thumb-to-Middle Pad-to-Pad Pinch:** `1.14 mm` pad gap (`n·n = -0.85`) at `middle=66°`, `opp=80°`, `tflex=11°` (`PASS <= 2.5 mm`).

## SolidWorks Parts (18 Size-Specific Parts, `cad/scripts/hand/build_hand_5finger.py`)

All 18 parts are exported with invariant hardware bores (`Ø2.06 mm` pins, `Ø5.06 × 2.55 mm` flush `MR52ZZ` pockets, `Ø1.84 mm` PTFE sheath channels) — zero whole-mesh scaling:

- **Palm & Wrist Root:** `hand_palm_chassis_left` (monolithic full-thickness wrist root `Y = -58.5..-69.0` carrying all `4x M3` inserts + centered `Ø9.5 mm` Bowden entry, continuous Bowden bay to all 4 MCPs and thumb, `4x` MCP clevises with flush `MR52ZZ` seats and exact Pin `A`), `hand_palm_cover_left` (removable palmar cover `Y = -123.0..-69.2, Z >= +2.55` with 3 North Star grip pad zones, zero wrist load).
- **2-DOF Thumb:** `hand_thumb_cmc_mount_left` (fixed world-Y `MR52ZZ` turret), `hand_thumb_cmc_carrier_left` (moving carrier), `hand_thumb_prox` (CMC fork + IP fork), `hand_thumb_dist` (IP tang + bullet dome).
- **4 Size-Specific Fingers (`12` parts):** `hand_finger_{prox,mid,dist}_{78,86,80,64}` — complementary clevis-fork + inner-tang joints at MCP, PIP, and DIP, with solver-matched dorsal Pin `B` & Pin `D` horns and reinforced palmar Pin `C` bosses.

## Automated Mesh-Mesh Collision & Envelope Audit (`cad/scripts/hand/audit_hand_5finger.py`)

Exact watertight STL boolean intersections (`trimesh` + `manifold3d`):

| Check | Measured Result | Gate |
| --- | --- | --- |
| Palm envelope (`chassis + cover`) | `Z = [-9.51, +9.51]` (`19.02 mm`), `X = 75.35 mm` | **PASS** (`<= 19.15 × 76.5 mm`) |
| Fixed palm & wrist pairs (`5` pairs) | `0.00 mm³` across all 5 pairs | **PASS** |
| Index (`78`) `0° / 45° / 90°` (`MCP, PIP, DIP`) | `0.00 mm³` worst | **PASS** |
| Middle (`86`) `0° / 45° / 90°` (`MCP, PIP, DIP`) | `0.00 mm³` worst | **PASS** |
| Ring (`80`) `0° / 45° / 90°` (`MCP, PIP, DIP`) | `0.00 mm³` worst | **PASS** |
| Pinky (`64`) `0° / 45° / 90°` (`MCP, PIP, DIP`) | `0.10 mm³` worst (`PIP@90`) | **PASS** (`<= 0.5 mm³`) |
| Thumb 2-DOF (`4` poses: neutral, pinch×2, grasp) | `0.06 mm³` worst (`neutral:car-prox`) | **PASS** (`<= 0.5 mm³`) |

## Printed Mass Summary (from 18 Exported SolidWorks STLs)

| Group | 100% Solid PET-GF15 | ~70% Printed (4 walls / 25% gyroid) |
| --- | ---: | ---: |
| Palm chassis + cover + thumb CMC + carrier | 89.6 g | 62.7 g |
| 4 Size-Specific Fingers (`78 / 86 / 80 / 64`) | 34.3 g | 24.0 g |
| Opposable Thumb (`prox + dist`) | 8.6 g | 6.0 g |
| **Total Printed Plastic** | **132.4 g** | **92.7 g** (`~123 g` w/ hardware, target `< 175 g`) |

## Scope & Pre-Print Follow-Ups

- Follow-up work before functional printing: explicit 4-bar coupler links (`Loop 1` & `Loop 2`), MCP drive levers / return springs / thumb tendon pulleys, finer swept collision check with couplers installed, and SolidWorks FEA on the MCP clevises and wrist root flange under peak grasp load.

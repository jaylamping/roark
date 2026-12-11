# Layout 2A 5-Finger Motor-Free Hand (v3 North Star Sculpted CAD)

Left-hand `18.87 mm` ultra-slim motor-free anthropomorphic hand for the Roark 5'0" humanoid (`X_ROLL = 206.0`, `-Y` distal, `+Z` palmar). Bolts directly to `hand_wrist_palm_yoke_left` at `Y = -58.5 mm` (`4x M3` at `X0 ± 21.0, Z = ±4.5 mm` in a monolithic full-thickness squared root with `>= 2.6 mm` insert walls, centered `Ø9.5 mm` hollow Bowden entry). Zero motors in the palm or fingers; all 6 hand drives sit in the Option P1 forearm cartridge and route through the hollow 2-DOF U-joint wrist via `Ø1.6 mm` PTFE micro-Bowden sheaths.

![North Star 5-Finger Hand STL Renders](hand_5finger_stl_renders.png)

## Kinematics & Mesh-Verified Precision Pinch (`cad/scripts/hand/solve_hand_5finger.py`)

Exact segment splits matching `cad/hand/hand_requirements.md` (`18.5 mm` MCP pitch):

| Finger | Length (mm) | Phalanges `L1 / L2 / L3` (mm) | MCP Curl | `μ_min` | Tendon Stroke (`R=7.5`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Index (`78`) | 78.0 | 38.0 / 22.0 / 18.0 | `0°..90°` | `43.7°` | `11.8 mm` |
| Middle (`86`) | 86.0 | 42.0 / 25.0 / 19.0 | `0°..90°` | `43.8°` | `11.8 mm` |
| Ring (`80`) | 80.0 | 39.0 / 23.0 / 18.0 | `0°..90°` | `43.7°` | `11.8 mm` |
| Pinky (`64`) | 64.0 | 30.0 / 18.0 / 16.0 | `0°..90°` | `43.1°` | `11.8 mm` |
| Thumb (2-DOF) | 62.0 | 34.0 / 28.0 | Opp `0°..80°` (any flex), `95°` (`flex >= 15°`) | — | — |

- **Physical 2-DOF Thumb CMC:** Fixed world-Y `MR52ZZ` turret at `(X0 + 36.5, -86.0, +6.0)` (`71.0 mm` circular arc / `63.1 mm` chord over `0°..95°`) + stout 3D-swept moving carrier (`hand_thumb_cmc_carrier_left`, `547 mm³`, exact `Ø2.06 mm` flexion bore aligned to `u_flex = (+0.5000, -0.5567, -0.6634)` with `0.000°` axis error).
- **Mesh-Verified Thumb-to-Index Pinch:** `0.08 mm` surface gap, `0.00 mm³` overlap at `index=56°`, `opp=39°`, `tflex=5°` (`n·n = -0.77`).
- **Mesh-Verified Thumb-to-Middle Pinch:** `0.08 mm` surface gap, `0.01 mm³` overlap at `middle=71°`, `opp=69°`, `tflex=13°` (`n·n = -0.98`).

## SolidWorks Parts (22 Size-Specific Parts, `cad/scripts/hand/build_hand_5finger.py`)

All 22 parts are exported with invariant hardware bores (`Ø2.06 mm` pins, `Ø5.06 × 2.55 mm` flush `MR52ZZ` seats at the 4 MCPs and thumb CMC turret, `Ø1.84 mm` finger PTFE ports, `Ø3.6 mm` thumb Bowden pass-through; PIP, DIP, and Thumb IP use plain `Ø2.06 mm` stainless dowel pivots in fork-and-tang plastic):

- **Palm & Wrist Root (`2` parts):** `hand_palm_chassis_left` (monolithic squared root `56 × 18.76 mm`, `6x Ø7.2 mm` full-depth solid cover bosses, continuous Bowden bay, `4x` modular MCP mounting sockets), `hand_palm_cover_left` (removable palmar cover `Y = -121.0..-69.2, Z >= +2.55` with 3 North Star grip pad zones, zero wrist load).
- **Modular Bolt-In MCP Clevises (`4` parts):** `hand_mcp_clevis_{78,86,80,64}` — each bolts onto `palm_chassis` with `2x M2.5` screws (`Z = -4.5`), providing 100% open bench assembly for Middle & Ring MCP pins, `MR52ZZ` bearings, Pin `A`, and Loop-1 couplers.
- **2-DOF Thumb (`4` parts):** `hand_thumb_cmc_mount_left` (unobstructed `Ø3.6 mm` Bowden pass-through at `Y=-86, Z=0` between `M2.5` bolts at `Y=-78.5/-92.5`), `hand_thumb_cmc_carrier_left` (stout `547 mm³` 3D-swept carrier), `hand_thumb_prox`, `hand_thumb_dist`.
- **4 Size-Specific Fingers (`12` parts):** `hand_finger_{prox,mid,dist}_{78,86,80,64}` — complementary clevis-fork + inner-tang joints, palmar Pin `A` & Pin `C` tang relief arcs, full-width flat-topped Pin `C` bosses, and continuous central coupler slots through prox tang, Pin `B` horn, mid tang, and Pin `D` horn.

## Comprehensive v3 Audit (`cad/scripts/hand/audit_hand_5finger.py`)

Exact watertight STL boolean intersections (`trimesh` + `manifold3d`) + ray casts + explicit pins & coupler bars:

| Check | Measured Result | Gate |
| --- | --- | --- |
| Palm envelope (`chassis + cover`) | `Z = [-9.43, +9.43]` (`18.87 mm`), `X = 75.17 mm` (`78.94 mm` w/ turret) | **PASS** (`<= 19.00 × 76.00 mm`) |
| Thumb Bowden ray (`Y=-86, Z=0`) | `0` chassis hits, `0` `cmc_mount` hits | **PASS** |
| Thumb carrier 3D-swept flex bore | `0` ray hits (`0.000°` error), `547 mm³` solid body | **PASS** |
| All 16 fixed palm/wrist/MCP/CMC pairs | `0.00 mm³` across all 16 pairs | **PASS** |
| 4 Fingers + Pin `A`/`C` + Bar `1`/`2` (`0..90°`) | `0.00 / 0.00 / 0.00 / 0.01 mm³` worst | **PASS** (`<= 0.15 mm³`) |
| 2-DOF Thumb (`19` poses × `6` pairs incl. cover/chassis) | `0.04 mm³` worst (`o35f0:car-prox`) | **PASS** (`<= 0.15 mm³`) |
| True mesh-to-mesh pinch (`index` / `middle`) | `0.08 mm` (`0.00 mm³`) / `0.08 mm` (`0.01 mm³`) | **PASS** (`<= 1.5 mm`) |

## Printed Mass Summary (22 Exported SolidWorks STLs)

| Group | 100% Solid PET-GF15 | ~70% Printed (4 walls / 25% gyroid) |
| --- | ---: | ---: |
| Palm chassis + cover + thumb CMC + carrier | 81.4 g | 57.0 g |
| 4× Modular MCP Clevis Cartridges (`78/86/80/64`) | 11.0 g | 7.7 g |
| 4× Size-Specific Fingers (`78/86/80/64`) | 29.5 g | 20.7 g |
| Opposable Thumb (`prox + dist`) | 8.6 g | 6.0 g |
| **Total Printed Plastic** | **130.6 g** | **91.4 g** (`~125 g` w/ hardware, target `< 175 g`) |

## Scope & Pre-Print Follow-Ups

- Follow-up work before functional printing: print-ready coupler link STLs, MCP drive levers / return springs / thumb tendon pulleys, and SolidWorks FEA on the wrist root flange, modular MCP clevises, and thumb CMC carrier under peak grasp/pinch loads.

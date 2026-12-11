# Layout 2A 5-Finger Motor-Free Hand (v5 North Star Sculpted CAD)

Left-hand `18.88 mm` ultra-slim motor-free anthropomorphic hand for the Roark 5'0" humanoid (`X_ROLL = 206.0`, `-Y` distal, `+Z` palmar). Bolts directly to `hand_wrist_palm_yoke_left` at `Y = -58.5 mm` (`4x M3` at `X0 ± 21.0, Z = ±4.5 mm` in a monolithic full-thickness squared root with `>= 2.2 mm` insert walls, centered `Ø9.5 mm` hollow Bowden entry). Zero motors in the palm or fingers; all 6 hand drives sit in the Option P1 forearm cartridge and route through the hollow 2-DOF U-joint wrist via `Ø1.6 mm` PTFE micro-Bowden sheaths.

![North Star 5-Finger Hand STL Renders](hand_5finger_stl_renders.png)

## Kinematics & Deterministic Mesh-Verified Precision Pinch (`cad/scripts/hand/solve_hand_5finger.py`, `audit_hand_5finger.py`)

Exact segment splits matching `cad/hand/hand_requirements.md` (`18.5 mm` MCP pitch):

| Finger | Length (mm) | Phalanges `L1 / L2 / L3` (mm) | MCP Curl | `μ_min` | Tendon Stroke (`R=7.5`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Index (`78`) | 78.0 | 38.0 / 22.0 / 18.0 | `0°..90°` | `43.7°` | `11.8 mm` |
| Middle (`86`) | 86.0 | 42.0 / 25.0 / 19.0 | `0°..90°` | `43.8°` | `11.8 mm` |
| Ring (`80`) | 80.0 | 39.0 / 23.0 / 18.0 | `0°..90°` | `43.7°` | `11.8 mm` |
| Pinky (`64`) | 64.0 | 30.0 / 18.0 / 16.0 | `0°..90°` | `43.1°` | `11.8 mm` |
| Thumb (2-DOF) | 62.0 | 34.0 / 28.0 | Opp `0°..80°` (any flex), `95°` (`flex >= 15°`) | — | — |

- **Physical 2-DOF Thumb CMC:** Fixed world-Y `MR52ZZ` turret at `(X0 + 36.5, -86.0, +6.0)` (`71.0 mm` circular arc / `63.1 mm` chord over `0°..95°`) + stout 3D-swept moving carrier (`hand_thumb_cmc_carrier_left`, `547 mm³`, `Ø1.96 mm` flexion pin verified `0.00 mm³` overlap through both carrier and `thumb_prox`).
- **Deterministic Mesh Pinch Gate (`audit_hand_5finger.py`, exact 6-pair boolean `0.00 mm³` overlap + 64-vertex shortlisted deterministic surface-distance upper bound):**
  - **Thumb-to-Index (mesh pose):** `0.08 mm` upper-bound surface gap, `0.00 mm³` max 6-pair overlap at `index=56°`, `opp=39°`, `tflex=5°` (separate analytic pad-point optimum: `1.63 mm`, `n·n = -0.77` at `index=62°`).
  - **Thumb-to-Middle (mesh pose):** `1.21 mm` upper-bound surface gap, `0.00 mm³` max 6-pair overlap at `middle=68°`, `opp=69°`, `tflex=13°` (separate analytic pad-point optimum: `0.99 mm`, `n·n = -0.98` at `middle=72°`).

## SolidWorks Parts (22 Size-Specific Parts, `cad/scripts/hand/build_hand_5finger.py`)

All 22 parts are exported with invariant hardware bores (`Ø2.06 mm` pins, `Ø5.06 × 2.55 mm` flush `MR52ZZ` seats at the 4 MCPs and thumb CMC turret, `Ø1.84 mm` finger PTFE ports, `Ø3.6 mm` thumb Bowden pass-through; PIP, DIP, and Thumb IP use plain `Ø2.06 mm` stainless dowel pivots in fork-and-tang plastic):

- **Palm & Wrist Root (`2` parts):** `hand_palm_chassis_left` (monolithic squared root `56 × 18.76 mm` with `>= 2.2 mm` M3 insert walls, `6x Ø7.2 mm` full-depth solid cover bosses clear of all finger PTFE lanes, extended radial CMC step `Y <= -103.5`, squared distal knuckle bar `exp_n = 5.5` giving 100% bearing seat coverage on all `8x` dorsal MCP screws, `4x` MCP sockets cut to `Y = -126.0`), `hand_palm_cover_left` (removable palmar cover `Y = -124.8..-69.2, Z >= +2.55` with organic spline-sculpted North Star grip pad creases, extended CMC step `Y <= -103.5`, zero wrist load).
- **Modular Dorsal-Bolted MCP Clevises (`4` parts):** `hand_mcp_clevis_{78,86,80,64}` — each slides into a palm socket and fastens with `2x M2.5` vertical screws entering from the open dorsal face (`-Z -> +Z`) into short `<= 4.5 mm` heat-set inserts, giving `0.00 mm³` head/driver obstruction, `100.0%` seat coverage, and open bench assembly without removing the palmar cover.
- **2-DOF Thumb (`4` parts):** `hand_thumb_cmc_mount_left` (re-cut `Ø2.60 mm` turret shaft through-bore, `2x M2.5` radial screws dropped to `Z = -2.2` below the turret barrel with `0.00 mm³` head/path overlap and `100.0%` seat coverage, unobstructed `Ø3.6 mm` Bowden pass-through at `Y=-86, Z=0`), `hand_thumb_cmc_carrier_left` (`547 mm³` 3D-swept carrier), `hand_thumb_prox`, `hand_thumb_dist`.
- **4 Size-Specific Fingers (`12` parts):** `hand_finger_{prox,mid,dist}_{78,86,80,64}` — closed-shell sculpted North Star oval capsules (unbroken dorsal and palmar skins enclosing the internal 4-bar coupler tunnels), complementary clevis-fork + inner-tang joints, palmar Pin `A` & Pin `C` tang relief arcs, full-width flat-topped Pin `C` bosses, and slotted dorsal Pin `B` / Pin `D` horns.

## Comprehensive v5 Audit (`cad/scripts/hand/audit_hand_5finger.py`)

Exact watertight STL boolean intersections (`trimesh` + `manifold3d`) + full-diameter cylinder/driver/seat checks (wrist palm yoke required; zero skipped pairs):

| Check | Measured Result | Gate |
| --- | --- | --- |
| Palm envelope (`chassis + cover`) | `Z = [-9.46, +9.42]` (`18.88 mm`), `X = 74.98 mm` (`78.91 mm` w/ turret) | **PASS** (`<= 19.00 × 76.00 mm`) |
| All 16 fixed palm/wrist/MCP/CMC pairs | `0.00 mm³` across all 16 pairs | **PASS** |
| Thumb Bowden `Ø3.50 mm` cylinder | `0.00 mm³` chassis, `0.00 mm³` `cmc_mount` | **PASS** |
| CMC turret shaft `Ø1.96 mm` pin | `0.00 mm³` `cmc_mount` | **PASS** |
| Thumb flex pin `Ø1.96 mm` (both parts) | `0.00 mm³` carrier, `0.00 mm³` `thumb_prox` (`547 mm³` carrier) | **PASS** |
| 4× Finger PTFE `Ø1.60 mm` sheaths | `0.00 mm³` worst across chassis + all 4 MCP clevises | **PASS** |
| 8× MCP dorsal `M2.5` heads + 100% seats | `0.00 mm³` worst, `min_seat = 100.0%` | **PASS** |
| 2× CMC radial `M2.5` heads + 100% seats + 100% chassis insert backing | `0.00 mm³` worst, `seat = 100.0%`, `ins_wall = 100.0%` | **PASS** |
| 4 Fingers + Pin `A`/`C` + Bar `1` (`prox`/`mid`) + Bar `2` (`mid`/`dist`) | `0.00 / 0.04 / 0.01 / 0.01 mm³` worst (`0..90°`) | **PASS** (`<= 0.15 mm³`) |
| 2-DOF Thumb (`19` poses × `8` pairs incl. `car-cov`/`car-ch`) | `0.05 mm³` worst (`o80f0:car-prox`) | **PASS** (`<= 0.15 mm³`) |
| Deterministic 6-pair mesh pinch (`index` / `middle`) | `0.08 mm` (`0.00 mm³`) / `1.21 mm` (`0.00 mm³`) | **PASS** (`<= 1.5 mm`) |

## Printed Mass Summary (22 Exported SolidWorks STLs)

| Group | 100% Solid PET-GF15 | ~70% Printed (4 walls / 25% gyroid) |
| --- | ---: | ---: |
| Palm chassis + cover + thumb CMC + carrier | 84.9 g | 59.4 g |
| 4× Modular MCP Clevis Cartridges (`78/86/80/64`) | 14.0 g | 9.8 g |
| 4× Size-Specific Fingers (`78/86/80/64`) | 35.2 g | 24.7 g |
| Opposable Thumb (`prox + dist`) | 9.1 g | 6.4 g |
| **Total Printed Plastic** | **143.2 g** | **100.3 g** (`~135 g` w/ hardware, target `< 175 g`) |

## Scope & Pre-Print Follow-Ups

- Print-ready coupler link STLs (including `Ø4 mm` eye clearance at pinky Pin `B`), MCP drive levers / return springs / thumb tendon pulleys, and SolidWorks FEA on the wrist root flange, modular MCP clevises (with short `<= 4.5 mm` M2.5 inserts), and thumb CMC carrier under peak grasp/pinch loads.
- Firmware / controller closing-order interlock between curled fingers (`> 45°`) and mid-range thumb opposition (`opp > 45°`, `flex < 60°`) so the thumb wraps cleanly outside a closed fist without finger-thumb collision.

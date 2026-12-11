# Layout 2A 5-Finger Motor-Free Hand (v7 North Star Sculpted CAD)

Left-hand `18.94 mm` ultra-slim motor-free anthropomorphic hand for the Roark 5'0" humanoid (`X_ROLL = 206.0`, `-Y` distal, `+Z` palmar). Bolts directly to `hand_wrist_palm_yoke_left` at `Y = -58.5 mm` (`4x M3` at `X0 ± 21.0, Z = ±4.5 mm` in a flush `56.0 × 18.9 mm R4.5` wrist root with centered `Ø9.5 mm` hollow Bowden entry). Zero motors in the palm or fingers; all 6 hand drives sit in the Option P1 forearm cartridge and route through the hollow 2-DOF U-joint wrist via `Ø1.6 mm` PTFE micro-Bowden sheaths.

![North Star 5-Finger Hand STL Renders](hand_5finger_stl_renders.png)

## Kinematics & Deterministic Mesh-Verified Precision Pinch (`cad/scripts/hand/solve_hand_5finger.py`, `audit_hand_5finger.py`)

Compact absolute-radius concentric-drum double-4-bar linkage (`r ~ 3.7–3.8 mm`, twin `1.0 mm` stainless links running in enclosed side tunnels between cheek and tongue, `2× MR52ZZ` bearings seated inside each proximal tongue, `R_drum = 5.0 mm`, `18.5 mm` MCP pitch):

| Finger | Length (mm) | Phalanges `L1 / L2 / L3` (mm) | MCP Curl | `μ_min` | Tendon Stroke (`R=5.0`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Index (`78`) | 81.0 | 38.0 / 22.0 / 21.0 | `0°..90°` | `43.6°` | `7.9 mm` |
| Middle (`86`) | 89.0 | 42.0 / 25.0 / 22.0 | `0°..90°` | `42.8°` | `7.9 mm` |
| Ring (`80`) | 83.0 | 39.0 / 23.0 / 21.0 | `0°..90°` | `43.4°` | `7.9 mm` |
| Pinky (`64`) | 67.0 | 30.0 / 18.0 / 19.0 | `0°..90°` | `44.8°` | `7.9 mm` |
| Thumb (2-DOF) | 72.0 | 39.0 / 33.0 (`17.6 × 15.2 mm`) | Opp `0°..95°` (`-26°` bias → `+18.3°` open-hand splay, `66%` index prox reach) | — | — |

- **Integrated 2-DOF Thumb CMC:** Radial thenar pod (`hand_thenar_pod_left`) sliced directly from the master G1 pebble palm loft around `cmc_xyz = (X0 + 34.5, -92.0, +4.5)` (`76.6 mm` circular arc / `68.2 mm` chord over `0°..95°`, fully inside the `19.0 × 76.0 mm` envelope) + stout 3D-swept moving carrier (`hand_thumb_cmc_carrier_left`, `754 mm³`, `Ø1.96 mm` flexion pin verified `0.00 mm³` overlap through both carrier and `thumb_prox`).
- **Deterministic 12-Pair TPU Mesh Pinch Gate (`audit_hand_5finger.py`, all 3 thumb bodies vs all 4 target finger bodies, `0.00 mm³` overlap + 64-vertex shortlisted deterministic surface-distance upper bound):**
  - **Thumb-to-Index (mesh pose):** `0.62 mm` upper-bound surface gap, `0.00 mm³` max 12-pair overlap at `index=39°`, `opp=65°`, `tflex=9°` (analytic pad-point optimum: `0.58 mm` at `index=52°`).
  - **Thumb-to-Middle (mesh pose):** `0.54 mm` upper-bound surface gap, `0.00 mm³` max 12-pair overlap at `middle=49°`, `opp=95°`, `tflex=21°` (analytic pad-point optimum: `0.58 mm` at `middle=62°`).

## SolidWorks Parts (30 Size-Specific Parts, `cad/scripts/hand/build_hand_5finger.py`)

All 30 parts are exported watertight with invariant hardware bores (`Ø2.06 mm` pins, `Ø5.06 × 2.55 mm` flush `MR52ZZ` seats inside each proximal MCP tongue and the thenar pod turret, `Ø1.84 mm` finger PTFE ports, `Ø2.24 mm` side assembly ports for captive Pin `B` / Pin `D`):

- **G1 Pebble-Slab Palm Shell (`2` parts):** `hand_palm_chassis_left` & `hand_palm_cover_left` share one `pebble_y` master loft (rounded side caps, `+1.3 mm` dorsal crown, `-0.4 mm` palmar cup, flush `56 × 18.9 mm R4.5` wrist root with continuous lapped heel cover, `6×` solid cover bosses, circular concentric carrier cove).
- **Real Printable Matte-Black TPU 95A Palmar Grip Pads (`3` parts):** `hand_pad_thenar_left`, `hand_pad_hypothenar_left`, `hand_pad_distal_left` — organic asymmetric pads seated in `1.2 mm` flat-floor cover pockets (`0.25 mm` reveal), standing `0.72 mm` proud (`<= 19.00 mm` overall) and retained by press-in pegs plugging directly into the `6×` cover screw counterbores (zero visible palmar screws).
- **Flush Dorsal Knuckle Tiles (`4` parts):** `hand_mcp_clevis_{78,86,80,64}` — sliced directly from the master pebble palm loft across a straight dorsal seam at `Y = -119.0`, fastened by `8×` flush dorsal M2.5 button-head screws at `Y = -123.5` (`100.0%` seat coverage + `100.0%` chassis insert backing), with concentric `R_mcp` fork cheeks and centered PTFE ports.
- **Integrated Radial Thenar Pod & 2-DOF Thumb (`5` parts):** `hand_thenar_pod_left` (flush dorsal M2.5 screws, coaxial `MR52ZZ` seats), `hand_thumb_cmc_carrier_left` (`602 mm³` 3D-swept carrier), sleek `hull2` `hand_thumb_prox` (with concentric rear-sector arm relief), `hand_thumb_dist`, and flush Matte-Black TPU 95A `hand_thumb_tip_cap`.
- **4 Size-Specific Concentric-Drum Pill Fingers + TPU Tip Caps (`16` parts):** `hand_finger_{prox,mid,dist}_{78,86,80,64}` + `hand_tip_cap_{78,86,80,64}` — exact `hull2` straight-sided tangent pills filleted on both side loops prior to cutting concentric circular `0.45 mm` shoulder/fork sockets, twin enclosed side tunnels for `1.0 mm` laser-cut stainless dog-bone links, `R = 5.0 mm` MCP tendon grooves, recessed cosmetic pin dots, and flush Matte-Black TPU 95A fingertip thimble caps.

## Comprehensive v7 Audit (`cad/scripts/hand/audit_hand_5finger.py`)

Exact watertight STL boolean intersections (`trimesh` + `manifold3d`) including real 3D dog-bone stainless links (`1.0 mm` thick, `Ø3.8 mm` eyes, `1.8 mm` waist) and wrist palm yoke:

| Check | Measured Result | Gate |
| --- | --- | --- |
| Palm envelope (`chassis + cover + 3 pads + thenar pod`) | `Z = [-9.42, +9.52]` (`18.94 mm`), `X = 75.52 mm` | **PASS** (`<= 19.00 × 76.00 mm`) |
| All 20 fixed palm/cover/pad/pod/tile/wrist/tip pairs | `0.00 mm³` across all 20 pairs | **PASS** |
| CMC turret shaft `Ø1.96 mm` & thumb flex pin `Ø1.96 mm` | `0.00 mm³` pod, `0.00 mm³` carrier, `0.00 mm³` `thumb_prox` (`754 mm³`) | **PASS** |
| 4× Finger PTFE `Ø1.60 mm` sheaths | `0.00 mm³` worst across chassis + all 4 knuckle tiles | **PASS** |
| 8× Dorsal knuckle-tile `M2.5` heads + 100% seats + inserts | `0.00 mm³` worst, `seat = 100.0%`, `ins = 100.0%` | **PASS** |
| 2× Dorsal thenar-pod `M2.5` heads + 100% seats + inserts | `0.00 mm³` worst, `seat = 100.0%`, `ins = 100.0%` | **PASS** |
| 4 Fingers + 3D dog-bone stainless links + palm clearance (`0..90°`) | `0.00 / 0.00 / 0.00 / 0.00 mm³` worst | **PASS** (`<= 0.15 mm³`) |
| 2-DOF Thumb (`19` poses × `10` pairs incl. pod/cover/chassis/pad) | `0.00 mm³` worst | **PASS** (`<= 0.15 mm³`) |
| Deterministic 12-pair TPU mesh pinch (`index` / `middle`) | `0.62 mm` (`0.00 mm³`) / `0.54 mm` (`0.00 mm³`) | **PASS** (`<= 1.5 mm`) |

## Printed Mass Summary (30 Exported SolidWorks STLs)

| Group | 100% Solid | Printed (~70% PET-GF15 / ~80% TPU 95A) |
| --- | ---: | ---: |
| Palm chassis + cover + thenar pod + carrier (PET-GF15) | 86.1 g | 60.3 g |
| 4× Flush Dorsal Knuckle Tiles (`78/86/80/64`, PET-GF15) | 17.0 g | 11.9 g |
| 4× Size-Specific Finger Cores (`78/86/80/64`, PET-GF15) | 50.2 g | 35.1 g |
| Opposable Thumb Cores (`prox + dist`, PET-GF15) | 16.1 g | 11.3 g |
| 8× Real Matte-Black TPU 95A Pads & Tip Caps | 8.3 g | 6.7 g |
| **Total Printed Plastic + TPU** | **177.7 g** | **125.2 g** (`~164 g` w/ hardware + stainless links, target `< 175 g`) |

## Scope & Pre-Print Follow-Ups

- Export 2D DXF cutting profiles for the twin `1.0 mm` 304 stainless steel dog-bone 4-bar links (`Ø3.8 mm` eyes, `1.8 mm` waist, `L1` / `L2` per finger) and verify PET-GF15 pin-bore bearing stress (~30–34 MPa at peak `12 N` fingertip load) via SolidWorks FEA.
- Model MCP return-spring anchors / Dyneema cord termination pockets and thumb tendon pulleys, plus wrist-root and dorsal-tile FEA under peak grasp/pinch loads.
- Firmware closing-order interlock between curled fingers (`> 45°`) and mid-range thumb opposition (`opp > 45°`, `flex < 60°`) so the thumb wraps cleanly outside a closed fist.

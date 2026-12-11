+++
link = "hand"
region = "hand"
sides = ["left", "right"]
status = "draft"
agreed = ""
interfaces = [
  "forearm P1 cartridge flange (Y=68, 6x M3)",
  "XT30(2+2) 48V+CAN forearm disconnect",
  "Feetech HLS3606M-C002 (6x)",
  "Feetech HLS3915M-C001 (2x)",
  "PTFE micro-Bowden 1.6x0.8 mm",
  "MR52ZZ (2x5x2.5 mm)",
  "undersized 2 mm stainless dowel pins (McMaster 97049A104)",
]

[[load_case]]
id = "PINCH"
what = "Single-finger fingertip pinch: 12 N normal load at 78 mm index tip (1.5x mechanical advantage)"
bulk_sf = 2.0
layer_sf = 1.5

[[load_case]]
id = "POWER_GRASP"
what = "Full-hand power wrap: 50 N distributed palmar grip across four fingers and thumb"
bulk_sf = 2.0
layer_sf = 1.5

[[load_case]]
id = "WRIST_PAYLOAD"
what = "2-DOF parallel wrist holding 1.5 kg at 90 mm past wrist U-joint center (~1.6 N.m working, 2.8 N.m stall)"
bulk_sf = 2.0
layer_sf = 1.5

[[load_case]]
id = "IMPACT_DROP"
what = "Extended finger tip bump against rigid bench surface under HLS3606M constant-force torque cap"
bulk_sf = 1.5
layer_sf = 1.25

[print]
material = "PET-GF15"
colour = "dark_grey_and_matte_black"
plate = "Textured PEI Plate"
visible_support_mm2 = 0
settings = { layer_height = "0.2", support_type = "tree(auto)" }

# [[part]] tables are added as Phase 1 bench rig and production hand CAD promote from _wip/.
+++

# Hand and 2-DOF wrist: requirements

**Status: draft.** Architecture locked 2026-12-11 (Layout 2A: All-Feetech `HLS` in P1 forearm bay + PTFE micro-Bowden wrist crossing + motor-free rigid 4-bar linkage 5-finger hand). Architecture study and packaging renders: [20261211_architecture-study](../reviews/hand/20261211_architecture-study/README.md).

## Architecture summary

- **Full-body proportion (`5'0"` / `1,524 mm`):** `172 mm` wrist-center to middle fingertip, `76 mm` palm width (`18.5 mm` finger pitch across four fingers), **`19 mm` palm thickness** (zero motors inside palm).
- **Actuator placement (Layout 2A):** All eight actuators and the controller PCB mount inside the swappable `83 mm` (`~300 cm³`) Option P1 rotating lower-forearm cartridge (`Y = -15.14 .. 68.0 mm`, torso frame):
  - **Layer 1 (`Y = 54..68 mm`):** Circular `Ø62 mm` `48 V -> 12 V / 6 V` dual buck + CAN 2.0B controller PCB (`can0` ID `6` right, `can1` ID `16` left; 6 CAN nodes total per bus, `56 %` worst-case load at `250 Hz` inside the `2,400 us` collect deadline).
  - **Layer 2 (`Y = 20..54 mm`):** `6x Feetech HLS3606M-C002` (`23 x 12 x 27.5 mm`, `21 g`, `0.59 N.m` @ `6 V`, coreless, metal gears, magnetic encoder, constant-force mode) in a `3 x 2` cluster (`40 x 46 mm`, `Ø61 mm` circumscribed) driving `Ø10..12 mm` spools (`~98 N` cable pull).
  - **Layer 3 (`Y = -6..20 mm`):** `2x Feetech HLS3915M-C001` (`34 x 20 x 23 mm`, `35.8 g`, `1.39 N.m` @ `12 V`, coreless, constant-force mode) side-by-side (`42 x 34 mm`, `Ø54 mm` circumscribed) driving twin pushrods into a hollow-center 2-DOF parallel differential U-joint wrist (`+/-60 deg` pitch, `+/-30 deg` radial/ulnar deviation).
- **Wrist-to-knuckle transmission:** `6x Ø1.6 mm OD / Ø0.8 mm ID` PTFE micro-Bowden sheaths carrying `Ø0.6 mm` braided Vectran/UHMWPE cords pass through the hollow U-joint centerline (`~35..45 mm` flexible span). Constant sheath length decouples wrist pitch/roll from finger curl (`~5 %` capstan loss at `60 deg`).
- **Finger kinematics (hybrid Bowden -> rigid underactuated 4-bar):** Each Bowden cord terminates at a floating MCP drive lever (no tendons routed through finger phalanges), driving a spring-preloaded rigid 4-bar linkage for repeatable free curl plus passive adaptive object wrapping. Verified synthesis: [solve_4bar.py](../scripts/hand/solve_4bar.py).
  - **Index (`78 mm`):** `38` (prox) + `22` (mid) + `18` (distal) mm; Loop 1 `L_bar = 36.29 mm` (`mu_min = 44.5 deg`), Loop 2 `L_bar = 19.27 mm` (`mu_min = 60.9 deg`).
  - **Middle (`86 mm`):** `42 + 25 + 19 mm`; **Ring (`80 mm`):** `39 + 23 + 18 mm`; **Pinky (`64 mm`):** `30 + 18 + 16 mm`; **Thumb (`62 mm`):** CMC opposition (`0..95 deg`) + `34 + 28 mm`.

## Mass and elbow torque budget

- Bare motor-free hand (PET-GF15 + `MR52ZZ` + undersized `Ø2 mm` pins + soft grip pads): **`<= 190 g`** (`~175 g` target, CoM `~80 mm` past wrist -> `~0.50 N.m` at elbow).
- Lower P1 actuator cartridge (`8x` Feetech servos + PCB + U-joint + shell): **`<= 370 g`** (`~350 g` target, CoM `~170 mm` from elbow -> `~0.58 N.m` at elbow).
- Combined horizontal self-weight moment at elbow (`RS02` `6.0 N.m` continuous): **`~1.72 N.m`**, leaving `~4.28 N.m` (`~1.5 kg` continuous horizontal payload).

## Safety and control (tenets 3 and 5)

- Hardware/firmware **50 ms CAN host-loss watchdog** on the forearm controller drops torque on all eight servos if the Pi runtime stops ticking.
- No electrical wires cross the 2-DOF wrist U-joint in the baseline build (optional fingertip tactile bus deferred to a later revision).

## Phase 1 bench validation gate (before full palm CAD)

Before laying out the five-finger palm, one `78 mm` Index finger on a `0 deg / 60 deg` pivot wrist block driven through a `40 mm` PTFE Bowden sheath by one `HLS3606M` must pass:
1. Wrist bend `0 -> 60 deg` with locked servo produces `< 2 mm` fingertip drift.
2. Measured fingertip pinch `>= 9 N` at `6.0 V` through a `60 deg` bend, with crisp spring return.
3. Adaptive wrap: blocking the proximal phalanx on a `Ø42 mm` cylinder wraps middle and distal phalanges cleanly.
4. Lateral fingertip play `< 1.5 mm` using undersized `Ø2 mm` stainless dowel pins (McMaster `97049A104`) in `MR52ZZ` bearings.

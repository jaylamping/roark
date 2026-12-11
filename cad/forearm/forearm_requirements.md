+++
link = "forearm"
region = "forearm"
sides = ["left", "right"]
status = "draft"
agreed = ""
interfaces = ["RS02 elbow output", "RS00 housing", "RS00 output", "6713-2RS (proximal P1)", "Ruthex M3 inserts", "P1 cartridge flange (Y=68, 6x M3)", "elbow back loop", "hand XT30(2+2) yaw loop"]

# Governing case, Joey 2026-11-07 19:55-19:59Z: arm straight, 5 kg at the outer end, from rest, slow sweep through the
# full shoulder pitch range. Absolute worst-case sustained load; must not fail.
[[load_case]]
id = "P0"
what = "Hanging: 5 kg at the hand point (49 N + 6 N self-weight, 90 mm past the wrist face), tension"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "P45"
what = "Sweep 45 deg"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "P90"
what = "Arm horizontal, bending"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "P135"
what = "Sweep 135 deg"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "P180"
what = "Overhead, compression"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "LATERAL"
what = "Gravity across the elbow plane, 5 kg at the hand point"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "STOP"
what = "P90 back-driven onto the 0 deg elbow stop"
bulk_sf = 1.5
layer_sf = 1.25

[[load_case]]
id = "WORKING"
what = "Working case: 500 g hand placeholder plus test weights, arm horizontal"
bulk_sf = 2.0
layer_sf = 1.5

[[load_case]]
id = "RS00-PEAK"
what = "RS00 14 N.m peak torque through the RS00 ring screws and the coupling dogs"
bulk_sf = 1.5
layer_sf = 1.25

[print]
material = "PETG"
colour = "white"
plate = "Cool Plate Super Tack"
visible_support_mm2 = 0
settings = { layer_height = "0.2", support_type = "tree(auto)" }

# [[part]] tables are added with concept A's forearm parts.
+++

# Forearm: requirements

**Status: draft, for Joey to agree.** Seeded 2026-11-09 from decisions already made on the left forearm; every line says
where it came from. How this file is used: [conventions/part-lifecycle.md](../../conventions/part-lifecycle.md).

The left arm moved to concept A (drum and caps) on 2026-11-11. Lines marked draft 3 or draft 4 come from the designs it
replaced (the clamshell and forearm draft 4, [roark PR #28](https://github.com/jaylamping/roark/pull/28), closed unmerged).
The requirements stand; the `[[part]]` tables, the evidence file and the design facts are filled in by the concept A arm PR.

The link from the elbow RS02 output down to the wrist flange, including the RS00 forearm-yaw stage, both arms.

## Architecture update (2026-12-11): Option P1 proximal-RS00 forearm

**CAD status note:** The committed `cad/forearm/` parts and `cad/scripts/arm_v2/build_forearm.py` still hold the legacy distal-`RS00` v2.3 geometry (`RS00` at `Y = 48..100.1 mm`, twin `6808-2RS` at `Y = 12..48 mm`, `0 mm` rotating hand bay). Updating the forearm CAD and FEA to Option P1 below is required before building the lower-forearm hand/wrist cartridge.

To house all eight hand and 2-DOF wrist actuators inside the rotating lower forearm ([hand_requirements.md](../hand/hand_requirements.md), [20261211_architecture-study](../reviews/hand/20261211_architecture-study/README.md)), the forearm yaw stage moves proximal (Option P1):

- **Upper elbow cuff (`Y = 125..172 mm`, static):** Preserves the locked PR #109 elbow discs (`arm_v2_elbow_disc_{inboard,outboard}`), `3x M4` internal clevis bolts (`Y = 132..145 mm`), and cupped circular cradle (`FORE_CUP_R = 43.7 mm`) with zero changes to the upper arm or elbow discs.
- **Proximal `RS00` & coaxial `6713-2RS` bearings (`Y = 68..128.1 mm`):**
  - Static `RS00` sits at `Y = 76.0..128.1 mm` inside a `3.4 mm`-wall static PET-GF15 sleeve (`Ø58.2 ID / Ø65.0 OD`).
  - Twin coaxial thin-section **`6713-2RS`** bearings (`Ø65 ID x Ø80 OD x 7 mm`, `~60 g` each, `C0 ~= 7.0 kN`, `>18x` static SF under the 5 kg load case) sit at `Y = 81..88 mm` and `Y = 107..114 mm` (`26 mm` C-to-C span, `1.44x` wider than v2.3).
  - The `RS00` `XT30PB(2+2)` connector exits at `Y = 119..123 mm` cleanly above the upper bearing so `RS00` wiring never flexes; `6x M3` stator bolts (`Y = 81 mm`, `PCD 50`) remain accessible from underneath when the lower cartridge is removed.
  - Matte-Black rotating yaw collar (`Ø86.0..86.4 mm`, flush with the `Ø86.4 mm` elbow discs) carries a `6 mm` splined torque-only coupling disc (`Y = 69..76 mm`) so the `RS00` output bearing carries torque only.
- **Swappable lower-forearm cartridge (`Y = -15.14..68.0 mm`):** Bolts to a `6x M3` structural ring at `Y = 68.0 mm` with one `XT30(2+2)` (48 V + CAN) break, opening an **`83 mm` tall x `Ø64..74 mm` ID (`~300 cm³`)** unobstructed rotating bay for the hand/wrist actuators and controller PCB (or a weighted bench stub during Milestone 1/2 bring-up).
- **Length:** `210.0 mm` elbow-to-wrist (`Y_ELBOW = 194.86` to `Y_WRIST = -15.14 mm`, matching `cad/scripts/arm_v2/dims.py`).

## Load cases

The `[[load_case]]` table above is the list the gate checks. In words:

- **Governing case** (Joey 2026-11-07 19:55–19:59Z): arm straight, 5 kg at the outer end, from rest, slow sweep through the
  full shoulder pitch range. Absolute worst-case **sustained** load; must not fail. With the load 90 mm past the wrist
  face plus self-weight, about 14–17 N·m at the elbow when horizontal (the upper arm uses 17.2 N·m for the same case).
  Strength wins over interior space.
- **Pass marks:** 1.5 bulk / 1.25 layer for the worst case and the stop; 2.0 / 1.5 for the working case (500 g hand plus
  test weights) (left-arm study, 11-07).
- **Material model:** PETG, E 1.9 GPa, yield 45 MPa, layer strength 0.5 × yield (left-arm study, 11-07).
- **Elbow stop contact:** pressure under 55 / 1.5 = 36.7 MPa at the RS02 peak and at 34 N·m shoulder-driven (draft 4).
- **Not a structural spec for the motors:** 5 kg with the forearm horizontal (straight or bent arm, the elbow moment is the
  same, about 14–17 N·m) is past the RS02's continuous rating (about 6 N·m); carrying it is for behaviours to manage, and
  the printed stop and structure must still survive it (Joey 2026-11-07 19:57–20:00Z).
- **Not a load case yet:** tip-over (see the upper arm spec).

## Motion

- Elbow: 0–124°, folds forward. 0° extension stop is printed and carries gravity-driven extension.
- Forearm yaw (RS00): hard stop ±170° in draft 4, clock spring sized for ±190°. **TBD:** the repo disagrees on the yaw limit
  (left URDF ±1.05 rad, kinematics ±1.6 rad, right arm ±3.24 hard / ±1.55 soft, control.yaml [−0.367, 3.217]); one number to
  pick with the controls side, then written here.

## Mass and CoM

- Draft 4 whole forearm with the RS00: 779 g, CoM 102.3 mm below the elbow axis (100% infill CAD estimate). Budget **TBD**,
  Joey to set.
- Hand placeholder (Joey 2026-11-06 10:31Z): 500 g = 300 g pack inside the forearm, CoM about 140 mm from the elbow axis,
  plus 200 g hand, CoM about 90 mm past the wrist flange, about 190 mm long. Use it in every load case.
- Length 195 mm, a skeleton variable. Don't lengthen it.

## Interfaces

- **Top:** elbow RS02 output face; fork cheeks. RS02 shoulder-to-output length open (31.5–32.0 drawing vs 33.9 model); if it
  measures about 33.9, the outboard cheek moves out about 2 mm.
- **RS00 support:** option A (Joey 2026-11-07 23:17Z): static sleeve on two 6808-2RS about 57 mm apart, Ø40 inner tube turns,
  printed torque-only dog coupling on the RS00 output (6 × M3 on Ø27). The RS00 output bearing carries torque only.
- **RS00 housing:** 6 × M3 on Ø50, through a separate ring bolted on the bench (driver access).
- **Wrist flange (hand interface):** 6 Ruthex M3 inserts on Ø50, Ø35 pilot.
- **Bearing seat:** Ø52.2 bore for the Ø52 6808 race; print a seat ring coupon first (faces needed only).

## Harness

- Elbow back loop, as on the upper arm (Joey 2026-11-08), with a forearm saddle on the cheek rim at 140°.
  - **Superseded, pending the rig (Joey, 2026-11-15 05:05Z):** the elbow crossing is option A3, a flat clock-spring of the power
    pair under the inboard cap (`cad/reviews/upper-arm/20261115_elbow-cable/ELBOW_CABLE_STUDY.md`).
  - **Not what the organic parts build (2026-11-15).** They route the cable internally, through the hollow stub into a
    flat coil under the inboard cap and down a slot in the inboard cheek. Which route stands is open; see `cad/upper-arm/README.md`,
    "Elbow cable".
- Cable from the elbow loop to the RS00 (draft 4: to the RS00 ring slot, captured in the clamshell seam).
- Yaw: reverse-wound FFC clock spring, about 400 mm, in the r 21.5–26.1 gap; anchors and part number open.
- **Reserve** one spare fused trunk drop and one CAN drop at the forearm end for the hand (hand research, 11-06).

## Print rules

As in [upper_arm_requirements.md](../upper-arm/upper_arm_requirements.md#print-rules), plus:

- Fork as a **clamshell** split on the forearm axis plane, halves cut-face down: 0 mm² of support on outer skin, against
  5800–7300 mm² for any one-piece orientation (draft 4). The cheek discs (RS02 mating face, bearing face) print as separate
  flat parts, so precision faces don't print over support.
- Turned parts print axis-up.

## Room to leave

- **Hand actuator bay** (updated 2026-12-11, Option P1): moving `RS00` proximal (`Y = 76..128 mm`) on coaxial `6713-2RS` bearings opens the entire `Y = -15.14..68 mm` (`83 mm`, `~300 cm³`) rotating lower-forearm bay for all `6x HLS3606M` finger servos, `2x HLS3915M` 2-DOF wrist servos, and the `48V -> 12V/6V` CAN controller PCB ([hand_requirements.md](../hand/hand_requirements.md)).
- **Right arm:** mirror, re-checking actuator-specific features.

## Open

- Forearm yaw limit; mass budget; RS02 length measurement; clock spring parts.
- `[[part]]` tables and the evidence file (concept A arm PR).

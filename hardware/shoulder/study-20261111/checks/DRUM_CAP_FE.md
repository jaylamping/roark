# Drum and rear cap: first strength runs (2026-12-03)

**Status: first runs, reviewed once (Sol and Astra, 2026-12-03), findings worked in below. The drum does not meet the
mark for a loaded arm. The rear cap does. Nothing here stops a fit build.**

**Rev B of the drum (2026-12-03, section "Drum rev B" below) is the part now in `cad/`. It is not reviewed. The tables
before that section are rev A.**

These are the first finite-element cases on the drum and on the rear cap's bearing stub (OPEN_ASSUMPTIONS item 24). Run
on joey-vm in SolidWorks Simulation 2026 with `cad/scripts/shoulder/fea_shoulder.py` (`DRUM_*`, `CAPB_*`), read out with
`drum_post.py`, combined with `drum_combo.py`. Same engine, material and reading as the fork and hub records: PETG
E 1.9 GPa, yield 45 MPa, layer tension 22.5 MPa, shear across the layers 13 MPa (assumed, no coupon). Each figure is
the worst 0.5 mm ball, with the worst 1 mm ball after the slash (`fork_r6_post.worst`). Pass mark 1.5.

Both parts print with the roll axis vertical, so the layers are normal to Z.

## Drum: single cases

| Case | Load | von Mises | Layer tension | Shear across layers |
|---|---|---|---|---|
| Arm forward and level (`DRUM_MX`, 2.5 mm mesh) | 330 N down, 23 N·m about X, 17 N·m yaw | 3.95 / 4.12 | 2.77 / 2.88 | 2.64 / 2.90 |
| Arm out to the side and level (`DRUM_MZf`) | 330 N down, 23 N·m about Z, 17 N·m yaw | 1.69 / 2.00 | **1.28** / 1.86 | **1.04** / **1.45** |
| Pitch motor's 60 N·m peak alone (`DRUM_PSTALLf`) | 60 N·m about the pitch axis | **1.33** / 2.13 | **0.69** / **1.09** | **1.19** / **1.37** |
| Roll motor's 60 N·m peak alone (`DRUM_RSTALLf`) | 60 N·m about the roll axis | 2.06 / 2.36 | **1.13** / 1.54 | **1.47** / 2.06 |

## Drum: gravity and a motor's torque together

The torque that reaches the drum about a motor's axis is that motor's torque, whatever causes it. So these are the
gravity case with its moment about that axis replaced by the stated torque, in either direction (added from the solved
cases; the cases are linear and share a mesh).

| Pose and torque | von Mises | Layer tension | Shear across layers |
|---|---|---|---|
| Arm forward, pitch +60 N·m | 2.41 / 2.55 | **1.23** / **1.23** | 1.81 / 1.91 |
| Arm forward, pitch −60 N·m | **1.15** / **1.21** | **0.82** / **1.18** | **0.86** / **0.90** |
| Arm forward, pitch +20 N·m | 3.84 / 3.88 | 2.78 / 2.85 | 2.55 / 2.90 |
| Arm forward, pitch −20 N·m | 1.85 / 2.23 | **1.29** / 1.85 | **1.32** / **1.37** |
| Arm sideways, roll −60 N·m | **1.17** / **1.31** | **0.87** / **1.02** | **0.73** / **1.01** |
| Arm sideways, roll +60 N·m | 2.76 / 2.76 | 2.19 / 2.31 | 2.81 / 3.04 |
| Arm sideways, roll −20 N·m | 1.75 / 2.09 | **1.33** / 1.99 | **1.08** / 1.50 |
| Arm sideways, pitch +60 N·m | 2.30 / 2.30 | 1.55 / 1.70 | 1.51 / 1.67 |
| Arm sideways, pitch −60 N·m | **0.86** / **1.30** | **0.68** / **1.03** | **0.56** / **0.78** |
| Arm sideways, pitch +20 N·m | 2.27 / 2.44 | 1.80 / 1.80 | **1.42** / 2.03 |
| Arm sideways, pitch −20 N·m | **1.34** / 1.70 | **0.99** / 1.55 | **0.81** / **1.12** |

**Reading:** the drum is under the mark in ordinary use, not only at a stall. The arm held out to the side with 20 N·m
of pitch torque (an elbow bent forward with a load does this) reads 0.81 on shear across the layers and 0.99 on layer
tension. The assumed 13 MPa for that shear has no test behind it (item 8), and the model leaves out the motor's
housing, which stiffens the real drum.

## The three places that govern

1. **On the bell, at X 118.3, Y 440.5, Z 14.0.** Lowest on shear across the layers in every sideways case (1.04 at
   the design load). Not looked at closely yet: no section, no local model.
2. **Where the bell meets the front lip's rear face, at X 123.4, Y 434.2, Z 28.1.** A sharp inside corner, 9.6 mm from
   a lip screw's axis (just outside the band left out round the screws). Layer tension 1.28 at the sideways design load.
3. **The front end of the top connector window, at X 184.5, Y 473.0, Z −6.4** (`TOPWIN`). The window cuts the 3 mm wall
   in the path of the pitch torque. Layer tension 0.69 at a 60 N·m pitch stall.

**A round in the corners does not fix it.** Candidate `drum_r2` (`drum_round_cand.py`, on a copy; R2 and R1 in the
window's two front corners, R1 at one bell-to-lip corner; the other would not build) reads:

| Case | Released drum | Candidate |
|---|---|---|
| Sideways design load, layer tension | 1.28 / 1.86 | 1.48 / 1.90 |
| Sideways design load, shear | 1.04 / 1.45 | 1.05 / 1.46 |
| Pitch 60 N·m, layer tension | 0.69 / 1.09 | 0.80 / 1.15 |

The window's worst place moves 1.6 mm along the window's edge and stays. The drum needs a real revision at the bell
and round the window (more wall, a frame round the window, or a shorter window), drawn and run, before a loaded arm.

## Stiffness

At the sideways design load the lip moves 1.1 mm (0.86 mm down); the largest movement anywhere in the model is 2.8 mm.
The model has no motor in it, so this over-reads. It still says the drum, not the fork, is the soft link of the
shoulder, and it bears on the 2.0 mm running gaps (item 21).

## How the drum is held and loaded, and what that leaves out

- **Held** at the pitch pad: the face at X 97 and the six M4 holes fixed, as a rigid output flange. The band round the
  pad is left out of the read-out (within r 24 of the pitch axis, X under 108.9).
- **Loaded** rigidly through the eight M4 holes in the front lip, with the load given at the arm's hub point
  (X 170.49, Y 292, Z 5.99). A band of 7 mm round each lip screw is left out of the read-out. **The lip's screw seats
  have no figure.** Good enough for a fit build; a loaded arm needs the lip run as a bolted joint (review).
- **Signs** (checked in review): −330 N acting 73.5 mm outboard of the pad gives about −24 N·m about Z, so the arm's
  −23 N·m adds to it; +23 N·m about X is the arm forward.
- **The 330 N** is the arm's 310 N plus about 2 kg for the fork, RS02, hub, 6808 and roll RS03.
- **Left out, each of which helps the real part:** the roll RS03's housing in the bore; the rear cap and the 6808 taking
  a share of the fork's load; the flange ring.
- **Left out, which could hurt:** the five spoke inserts, the lug slots' fit to the cast lugs, creep at a held load,
  the as-printed strength of a solid wall against the allowables assumed.
- **Mesh:** 2.5 mm, 369,879 nodes; the `f` cases add 0.7 mm on the small faces round three places, 478,175 nodes.
  **Two meshes only** (the record's rule asks for three), and the node values at the sharp corners still climb. The
  1 mm figures are the steadier ones.
- Models: copies of the released parts (drum SHA-256 `929f767d…`, cap `0eb6a265…`).

## Rear cap

| Case | Hold | von Mises | Layer tension | Shear across layers |
|---|---|---|---|---|
| 495 N down on the stub (`CAPB_Y`) | three screw holes and the whole front face | 11.6 / 14.4 | 11.6 / 17.6 | 6.8 / 9.3 |
| 495 N sideways on the stub (`CAPB_X`) | the same | 11.4 / 14.4 | 9.9 / 15.0 | 6.6 / 9.3 |
| 495 N down (`CAPB_Yc`) | the three screw holes alone, the face free | 4.3 / 5.3 inside r 47 | 2.7 / 4.2 inside r 47 | 3.7 / 5.1 inside r 47 |

- The review found that the cap's front face is one face from the rim in to the bore, so the first two cases hold the
  plate right at the stub's root, where no drum stands behind it. They are an upper bound.
- `CAPB_Yc` holds only the three screw holes: less than the real seat, so a lower bound. The stub and the plate out to
  r 47 pass. At the three fixed holes themselves it reads 1.38 / 0.99 / 1.38: that is 495 N and its moment carried
  by three rigid Ø2.9 holes, which the real cap shares with its rim and the three collars.
- **The cap's stub and plate pass. Its screw bosses lie between the two bounds and have no settled figure.**
- `CAPB_Xc` (sideways, screws only) did not solve (code 24, twice when run second in a session); not repeated yet.
- The stop slot has its own record (B_ROLL_STOPS.md, `STOP_A2_CAP`).

## Pitch output hole clock (item 27)

Measured on `shoulder_ref_pitch_rs03_left` and on the drum, from the holes' axes: the motor's output has six M4 at
r 15.18 at −165° + 60°·k and three Ø4 pin holes at −75°, 45° and 165°; the drum's pad has six Ø4.5 holes at r 15.2 at
−134° + 60°·k. The circles match. The clock differs by 29° one way (31° the other). **The drum bolts on with the
output turned 29° from the position in the model**, which is a pitch zero offset for the software, like the yaw
joint's +40°. At the model's clock three of the drum's holes sit over the motor's pin holes, which have no thread.

## Flange ring

Not run. It carries no arm load: a 1.8 mm trim ring on five M3 screws. Estimate for a knock on its rim: 20 N at the
rim, 31 mm outside the screw circle, on about 40 mm of the web gives about 29 MPa in the layer plane (SF about 1.6).

## Drum rev B (2026-12-03, not reviewed)

![rev B](DRUM_REVB_open_windows.png)

**What was wrong at the bell.** Sections through place 1 showed that the bell joins the drum's inboard wall through webs
of about 1.5 mm: the wall there is cut by the Ø42 driver bore, two lug slots, the RS03 housing boss relief and the
bell's own hollow. The lip overhangs the relief with a sharp three-face corner (place 2).

**What rev B changes** (`dims.DRUM_B`; `DRUM_REV=A` builds rev A):

- A solid collar round the driver bore, out to r 30 about the pitch axis, from the bell's floor to the drum's bore. The
  bell stays hollow outside it.
- The housing boss relief is 31.6 mm wide (19 before) and runs into the lug slot either side, with its back wall on the
  slots' outer ends. No thin wall stands between relief and slot, and the relief's side walls no longer meet the lip
  beside the bore.
- R2 and R1 rounds in the top connector window's two front corners.
- The oval windows at 45°, 270° and 315° go through the skin, as the driver port at 0° does (Joey, 2026-12-03: open
  ovals for the look, the weight and cooling; the black motor shows through the white drum). 135° and 225° stay closed:
  the cable trunk and the bell are behind them.
- **229.8 g** (rev A 227.1 g). The motor's fit is unchanged: no point of the RS03 model is inside the drum.

Same cases, mesh settings and reading as above (`DRUM_*f_l`, `drum_combo.py l`; model: candidate L, the same geometry
as the rebuilt part; 444,553 nodes).

| Case | | von Mises | Layer tension | Shear across layers |
|---|---|---|---|---|
| Arm forward and level (`DRUM_MXf`) | rev B | 2.67 / 3.49 | 1.50 / 2.09 | 1.80 / 2.69 |
| Arm out to the side and level (`DRUM_MZf`) | rev A | 1.69 / 2.00 | **1.28** / 1.86 | **1.04** / **1.45** |
| | rev B | 1.93 / 2.10 | **1.29** / 1.82 | **1.45** / 1.61 |
| Pitch motor's 60 N·m peak (`DRUM_PSTALLf`) | rev A | **1.33** / 2.13 | **0.69** / **1.09** | **1.19** / **1.37** |
| | rev B | 1.79 / 2.51 | **0.94** / **1.36** | 1.51 / 2.01 |
| Roll motor's 60 N·m peak (`DRUM_RSTALLf`) | rev A | 2.06 / 2.36 | **1.13** / 1.54 | **1.47** / 2.06 |
| | rev B | 2.41 / 2.59 | **1.46** / 1.87 | 1.62 / 2.09 |

Rev B's forward case is read on the fine mesh, which rev A's was not (3.95 / 2.77 / 2.64 on the 2.5 mm mesh), so the
two forward rows do not compare.

Gravity with a motor's torque, rev B (0.5 mm ball only):

| Pose and torque | von Mises | Layer tension | Shear across layers | Rev A's lowest of the three |
|---|---|---|---|---|
| Arm forward, pitch +60 N·m | 2.11 | **1.20** | **1.46** | 1.23 |
| Arm forward, pitch −60 N·m | **1.20** | **1.47** | **0.94** | 0.82 |
| Arm forward, pitch +20 N·m | 2.76 | 1.56 | 1.86 | 2.55 |
| Arm forward, pitch −20 N·m | 1.81 | 2.22 | **1.43** | 1.29 |
| Arm sideways, roll −60 N·m | **1.30** | **0.89** | **0.97** | 0.73 |
| Arm sideways, roll +60 N·m | 2.26 | 1.65 | 1.82 | 2.19 |
| Arm sideways, roll −20 N·m | 1.99 | **1.34** | 1.51 | 1.08 |
| Arm sideways, roll +20 N·m | 3.40 | 2.73 | 2.64 | not run |
| Arm sideways, pitch +60 N·m | 1.62 | **0.94** | **1.11** | 1.51 |
| Arm sideways, pitch −60 N·m | **1.07** | **1.29** | **0.83** | 0.56 |
| Arm sideways, pitch +20 N·m | 1.96 | **1.15** | **1.32** | 1.42 |
| Arm sideways, pitch −20 N·m | 1.52 | **1.47** | **1.17** | 0.81 |

**Reading:**

- Rev B is better where rev A was worst (ordinary use sideways with pitch torque: 1.17 against 0.81; stalls: 0.83 to
  0.97 against 0.56 to 0.73) for 2.7 g. **It still does not meet 1.5 everywhere on the 0.5 mm reading.** On the 1 mm
  reading the single cases pass except layer tension at a pitch stall (1.36).
- **Four rows are lower than rev A:** forward +20 (1.56 against 2.55), sideways roll +60 (1.65 against 2.19), sideways
  pitch +60 (0.94 against 1.51) and sideways pitch +20 (1.15 against 1.42). Not looked into. Rev A's forward case was on
  the 2.5 mm mesh only, which reads sharp corners high; the two sideways pitch rows are fine mesh on both and are a
  real loss at one place for the gain at another.
- Where rev B is lowest: the lug slot's corner under the lip at X 118.4, Y 441.5, Z 27.8; the 2 mm rib between the
  trunk channels at X 136 to 137, Y 465, Z −4 to −16; the connector window's corner at X 184.5, Y 473, Z −8 in a pitch
  stall.
- **The windows cost almost nothing:** candidates F and J are one drum with the three ovals closed and open, and J
  reads within 0.03 of F (sideways 1.12 / 1.48 against 1.15 / 1.51; pitch stall 0.95 against 0.98).
- The connector window still limits the pitch stall. Its size is a guess until the plugs are measured (item 16); a
  shorter window is the next gain there.

Tried and not kept (all on copies, `LOOK=drum<X>`): the bell left solid (253.6 g: better at the bell, 1.33 / 1.69
sideways, but 27 g); a collar of r 26.5 (not enough); rounds on the relief's top, the lip's ledge and the lip's rear
corner (new sharp vertices and no gain, or would not build); six Ø10 driver holes in place of the Ø42 bore (little gain,
and the pitch screws would be driven through six holes).

**Still owed for rev B:** a review, a third mesh, the lip as a bolted joint, the motor's housing in the model, and the
assembly rebuilt on the new drum with its clearance sweep.

## What this means

- **Fit and handling build:** print everything as sliced, the drum included.
- **Loaded arm:** not on this drum (rev A). It needs a revision at the bell and the connector window, the lip as a bolted
  joint, and a third mesh. Rev B is the revision at the bell; it is better and is not cleared (section above). Until then keep loads light: no 5 kg at arm's length, and no hard stops against the
  pitch motor.
- Still to look at on the real motor: item 45 (the roll RS03's screw ear in the drum's signal branch).

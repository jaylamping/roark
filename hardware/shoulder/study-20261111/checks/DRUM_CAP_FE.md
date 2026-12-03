# Drum and rear cap: first strength runs (2026-12-03)

**Status: first runs, not reviewed.** These are the first finite-element cases on the drum and on the rear cap's bearing
stub (OPEN_ASSUMPTIONS item 24). Run on joey-vm in SolidWorks Simulation 2026 with `cad/scripts/shoulder/fea_shoulder.py`
(`DRUM_*`, `CAPB_*`), read out with `drum_post.py`. Same engine, material and reading as the fork and hub records:
PETG E 1.9 GPa, yield 45 MPa, layer tension 22.5 MPa; the figure of record is the mean of the nodes within 0.5 mm of
the worst node, with the 1 mm mean beside it. Pass mark 1.5 / 1.5 (bulk / layer tension).

## Result in one table

| Case | Load | Bulk SF (0.5 / 1 mm) | Layer SF (0.5 / 1 mm) | Verdict |
|---|---|---|---|---|
| Drum, arm forward and level (`DRUM_MX`, 2.5 mm mesh) | 330 N down, 23 N·m about X, 17 N·m yaw | 4.06 / 4.25 or better | 2.77 / 3.26 | Passes |
| Drum, arm out to the side and level (`DRUM_MZf`) | 330 N down, 23 N·m about Z, 17 N·m yaw | 1.69 / 2.49 | **1.45** / 2.47 | Just under the mark at one sharp corner |
| Drum, pitch motor at its 60 N·m peak (`DRUM_PSTALLf`) | 60 N·m about the pitch axis | **1.33** / 2.47 | **0.85** / 1.54 | Fails at one sharp corner |
| Drum, roll motor at its 60 N·m peak (`DRUM_RSTALLf`) | 60 N·m about the roll axis | 2.16 / 3.98 | **1.38** / 2.48 | Under the mark at the same corner |
| Rear cap stub, 6808 load down (`CAPB_Y`) | 495 N on the stub | 7.2 | 4.9 | Passes (nothing left out) |
| Rear cap stub, 6808 load sideways (`CAPB_X`) | 495 N on the stub | 7.5 | 4.2 | Passes (nothing left out) |

The stall cases are linear in the torque. At the motors' rated 20 N·m the pitch case reads 4.0 / 2.55 and the roll
case 6.5 / 4.1. The layer reading reaches 1.5 at **34 N·m of pitch torque** and at **55 N·m of roll torque**.

## The two places that govern

1. **The corner of the top connector window** at X 184.5, Y 473.0, Z −6.4 (the window over the roll RS03's connector
   bay, `TOPWIN`, where its front end at Z −6 meets the wall). A sharp inside corner in the drum's wall, loaded in
   tension across the layers when the drum twists about the pitch axis. It governs both stall cases. The single node
   reads 0.46 and climbs with the mesh, as a sharp corner does; the 1 mm mean (1.54) is the more stable figure.
2. **The corner where the bell meets the front lip's rear face** at X 123.2, Y 434.2, Z 28.1. It governs the sideways
   design case: 1.45 on the 0.5 mm mean, 2.47 on the 1 mm mean, 0.72 at the single node. Also a sharp corner.

A third place reads lowest on von Mises in the sideways case (1.69 / 2.49): X 118.3, Y 440.5, Z 14.0, on the bell.
The bell's root at the pad (X 109.4, Y 434, Z −24.4) reads 2.25 / 2.92.

**What would fix both:** a round of about 2 mm in each of the two corners. Neither is on a fitted face. Not drawn or
run; it needs a drum revision and a re-run of `DRUM_MZf` and `DRUM_PSTALLf`.

## Stiffness

At the sideways design load the lip moves 1.1 mm (0.86 mm down); the largest movement anywhere in the model is 2.8 mm.
The model has no motor in it, so this over-reads: the roll RS03's aluminium housing sits in the bore and is bolted to
the lip. It still says the drum, not the fork, is the soft link of the shoulder, and it bears on the 2.0 mm running
gaps (item 21).

## How the model is held and loaded, and what that leaves out

- **Held** at the pitch pad: the face at X 97 and the six M4 holes fixed, as a rigid output flange. The band round the
  pad is left out of the read-out (within r 24 of the pitch axis, X under 108.9).
- **Loaded** rigidly through the eight M4 holes in the front lip, with the load given at the arm's hub point
  (X 170.49, Y 292, Z 5.99) so the lever arms come with it. A band of 7 mm round each lip screw is left out of the
  read-out. With nothing left out the lip holes read under 1.0 in every case: that is the rigid load, not a finding,
  but **the lip's screw seats have no proper figure** (no bolted model), as the fork's seats did not before item 49.
- **The 330 N** is the arm's 310 N plus about 2 kg for the fork, RS02, hub, 6808 and roll RS03.
- **Left out, each of which helps the real part:** the roll RS03's housing in the bore; the rear cap and the 6808 taking
  a share of the fork's load; the flange ring.
- **Left out, which could hurt:** the five spoke inserts, the lug slots' fit to the cast lugs, creep at a held load
  (the shoulder has no creep mark), the as-printed strength of a 100 % infill wall against the 22.5 MPa assumed.
- **Mesh:** 2.5 mm, 369,879 nodes; the `f` cases add 0.7 mm on the small faces round the three worst places, 478,175
  nodes. Models: copies of the released parts (drum SHA-256 `929f767d…`, cap `0eb6a265…`).

## Rear cap

The stub that carries the 6808's inner race is far inside the mark at the upper-bound bearing load of
C_LOAD_SHARE.md. The cap's front face is taken as bonded to the drum; the three M2.5 screws and collars are not
modelled. The stop slot has its own record (B_ROLL_STOPS.md, `STOP_A2_CAP`).

## Flange ring

Not run. It carries no arm load: it is a 1.8 mm trim ring on five M3 screws that closes the gap to the torso's cover
and holds nothing but itself. Estimate for a knock on its rim: 20 N at the rim, 31 mm outside the screw circle, on
about 40 mm of the 1.8 mm web gives about 29 MPa in the layer plane (SF about 1.6). So it survives being handled and
would crack if the arm's weight were rested on it. No strength record is needed beyond this note.

## What this means for printing

- **For a fit and handling build:** print the drum as it is.
- **For a loaded arm:** the drum as it is carries the forward design case with room, is at the mark sideways, and does
  not carry a 60 N·m pitch stall. Either round the two corners and re-run, or limit pitch torque in software to
  about 34 N·m, as the roll joint is already limited near its stops. That choice is Joey's.

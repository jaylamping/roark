# Left shoulder: what was assumed and never checked (2026-11-13)

A first pass over CONCEPT.md, MEASUREMENTS.md, TORSO_INTERFACE.md, CAD_NOTES.md, PRINT_NOTES.md, the checks and the
look-option notes, plus a walk through the assembly: every cable through every joint, every screw with its neighbours in
place, every fit that rests on a bought part's dimension, heat, loads not run.

- **Ranked by risk to the first print and the first power-up.** 1 is worst.
- **Who settles it:** *here* = analysis in this thread; *run* = a job on holly-pc; *Joey* = a measurement or bench test;
  *other* = another thread.
- Results are filled in as items are settled.

## Ranked table

| # | Item | Where it is stated | What could go wrong | How bad | How to settle | Cost | Result so far |
|---|---|---|---|---|---|---|---|
| 1 | **Yaw dish loop has no slack storage** | CONCEPT.md "Wire passages" ("loop length for ±90 yaw is not checked") | The bundle fills the dish (13.5 mm radial, 5.5 mm axial). The exit-to-window distance changes by up to 97 mm over yaw ±90. The slack has nowhere to go but through the window or back up the exit | Stops the arm, or chafes the trunk through at 48 V | **Joey:** print and run the rig ([CABLE_LOOP_RIG.md](CABLE_LOOP_RIG.md)) | 26 g PLA, 1 h 15 min, 20 min test | Found 2026-11-13. Window at 248° passes under the exit at yaw -14°; moved to 68° (one-way loop). Slack still open. **2026-11-15:** 18 AWG decided below the yaw joint (Joey); the spiral in the dish (CABLE_TRAVEL.md, option C) is the plan, on paper ±94° at its ideal limit with nothing for slack; still to be proven on the yaw rig |
| 2 | **Yaw has no stop and no limit** | MEASUREMENTS.md "Yaw: unlimited by geometry"; SOFTWARE_HANDOFF.md has no yaw position limit; ±90 appears only as a sweep range and in the trunk plan | A runaway or a wrong zero at first power-up winds the bundle round the dish until it tears | Trunk damage, short at 48 V | **Joey / coordinator:** fix the yaw travel. Then a soft limit in SOFTWARE_HANDOFF.md, and decide whether a printed hard stop is wanted | Decision; a stop is a hub and fork change | Soft limits -85…+85 (assumed) are in SOFTWARE_HANDOFF.md. Stop options below: no hidden stop for both ends fits |
| 3 | **Motor heat into PETG** | Not stated anywhere | The RobStride ratings assume an aluminium heat sink (RS02: 6 N·m on 260 × 280 mm; RS03: 20 N·m on 215 × 220 mm; manuals section 1.2). Our mounts are PETG. The drives only fault at a thermistor reading of 135 °C (RS02) and 145 °C (RS03). PETG seats creep from about 60 °C | Seats and bosses relax; the 0.3 N·m joints loosen; continuous torque is well under the rating | **Other (software):** a temperature limit from the drive's reported temperature, well under 60 °C at the housing. **Joey:** a bench run logging temperature at a held torque | A config value; a 30 min bench run | Provisional limits (reduce from 50 °C, stop at 60 °C reported) and the bench procedure are in SOFTWARE_HANDOFF.md |
| 4 | **Hub screws too long for the RS02's thread** | A_HUB_LUGS.md "close-fit screw holes": M4 × 30, "about 8 mm of thread engages" | The RS02 drawing gives **6 × M4, depth 7 min** (manual section 1.1), and warns not to exceed the thread depth. The head seats at Y 298.1 (boss 21.76), so M4 × 30 goes in 8.24 mm. It can bottom before it clamps | Hub loose at "tight", or a damaged output | **Here**, done. **Joey:** probe one hole | 5 min | **Settled on paper:** use M4 × 30 with 1.6-2 mm under the head (two washers) for 6.2-6.6 mm, or M4 × 28. Not M4 × 30 bare unless the probe shows 9 mm or more |
| 5 | **Fork front to RS03 output: screw and pin lengths** | PRINT_NOTES.md: "6 × M4 (existing counterbores)", pins "about 8 mm" | The RS03 drawing gives **6 × M4, depth 6, blind** and **3 × Ø4, depth 7, blind**. The boss is 12.36 thick (seat Z 43.0, face Z 30.64). M4 × 20 would bottom | Fork loose on the roll output, the joint that carries the whole arm | **Here**, done | - | **Settled on paper:** M4 × 18 (5.6 mm engaged). Pins: at most 7 mm in the motor. The three Ø3.8 pin holes are in the real fork front (0 / 120 / 240°) |
| 6 | **Roll limits must exist before the first enable** | SOFTWARE_HANDOFF.md; B_ROLL_STOPS.md (layer SF 0.55-0.66 at a 60 N·m stall) | The printed stops break at a stall if the controller's 17 N·m / 1 rad/s / -9…+108° limits are missing | Broken fork rear on day one | **Other (software):** confirm the limits are in the controller, and test them on `vcan` | Software thread | Open |
| 7 | **XT30(2+2) plug's real size** | PRINT_NOTES.md; plug_pocket README ("height assumed", fold read from photos) | The plug or its folded lead does not fit the channel (r 36-50, 16.5 wide, Y 353.9-361.1) | Fork front reprint, 155 g | **Joey:** measure a real plug with its lead; try it in a printed slot | 10 min | Open |
| 8 | **Across-layer shear allowable, 13 MPa** | A_HUB_LUGS.md ("assumed"); B_ROLL_STOPS.md uses 22.5 MPa for layers | The hub's 1.60 / 1.31 rests on it. If the real figure is lower, the lugs' inner roots fail in yaw | Hub lug cracks at peak yaw torque | **Joey / arm thread:** a printed shear coupon, or the arm thread's data | A coupon and a pull test | Open |
| 9 | **The committed hub export is two revisions old** | cad/exports/shoulder (rev C+, 2026-11-11) | Someone prints it: no locating holes, short lugs | Wasted print; wrong joint | **Here:** replaced when D3c5 is released | - | Flagged in PRINT_NOTES.md |
| 10 | **Nothing has been sliced** | CONCEPT.md section 10; CAD_NOTES.md "Still open" | Supports that can't be removed; the RS02 seat is a supported face; drum skin 0.97 mm at one spot, cuff 1.48 | Reprints | **Run:** slice each part with the Bambu CLI and read supports, thin walls, time | About 1 h | **Done, first look** (below): every part slices without warnings; times and support mass listed. Supports not yet inspected for removal |
| 11 | **Re-torque after 24 h against access** | PRINT_NOTES.md; CAD_NOTES.md "Driver reach" | Assembled, only the 104° RS02 screw can be reached; the hub screws are behind the arm halves. The re-torque needs a strip-down | The low-preload joints never get their re-torque | **Here:** list which screws are reachable assembled. Then a procedure | 1 h | **Settled as a procedure** (below, and in PRINT_NOTES.md): the 24 h re-torque is done on the bench before each joint is closed in. The second re-torque is not possible on two joints without a strip-down |
| 12 | **Bundles against the RS02 in the fork** | CAD_NOTES.md "Side centre r 47" lays the bundles first; "RS02 re-clocked" fits the RS02 first | The two orders conflict. With the RS02 in, the 16 × 6 bundle may not go into the back cavity | Assembly stalls; forced cable | **Here:** section the back cavity with the RS02 in place | 1 h | **Settled on paper** (below): the bundle is fed down from the ring's open top at Y 340 after the RS02 is in and before the fork rear goes on. Hand access not tried |
| 13 | **Plugs through the channels** | CONCEPT.md assembly steps | An XT30(2+2)-F body is 16 × 6.5 × 15. It does not pass a 16 × 6 channel or the 7 × 6 tap | Wires must be threaded before they are terminated | **Here / electrical plan:** write the order (thread, then solder) into the assembly notes | - | **Settled:** in PRINT_NOTES.md. No plug or joint break can sit inside a channel, the stub or the dish |
| 14 | **Pitch loop over 270°** | CONCEPT.md, TORSO_INTERFACE.md ("flex life not checked") | Length change of about 300 mm at r 65; bend radius of a 4 mm band in a 16 mm channel | Trunk fatigue at the first joint | **Here:** length and bend radius on paper. **Joey:** a loop rig if the paper says tight | 1 h; a second rig | **Paper says it does not work as drawn** (below): 306 mm of length change, no spiral fits, and a folded loop bends 16 AWG at 6.5-9 mm. **Rank it with item 1.** Needs a rig or a redesign |
| 15 | **Roll crossing as twist in the Ø25 stub bore** | CONCEPT.md ("125° as twist", bend radii not checked) | Power above the axis, signal below: off-axis, so twist plus a swing | Chafe in the stub bore | **Here:** free length and twist per mm | 1 h | **Paper says tight** (below): 121° of roll over 18 mm of axial run between two right-angle bends, inside Ø25. **Rank it with item 1.** Needs a rig |
| 16 | **RS03 connector bays** | CONCEPT.md, MEASUREMENTS.md ("vendor bays are empty") | The top-bay window and branch are sized from the bay, not a plug | Drum reprint, 227 g | **Joey:** photo and size of the plugs seated in an RS03 | 10 min | Open |
| 17 | **RS03 output bearing rating** | C_LOAD_SHARE.md ("not published"; up to 28.6 N·m of tilt) | The roll output bearing is overloaded | Motor damage over time | **Other / vendor:** ask RobStride; the 6808 already shares the load | An email | Open |
| 18 | **Preload, creep and friction values** | A_HUB_LUGS.md (0.35 kN per screw, half after creep, μ 0.25, hook scale ±15%) | The hub-top SF falls from 1.64 to 1.41 if over-tightened; slip if under | Loose or cracked hub top | **Joey:** bench: torque, wait 24 h, re-check | Part of the first bench session | Open |
| 19 | **Fork front to RS02 body, 5 × M3** | PRINT_NOTES.md (no torque, no slip check, no length) | Carries the 17 N·m yaw reaction. The RS02 drawing gives 9 × M3, depth 8 | Yaw backlash at the motor seat | **Here:** slip check and screw length | 1 h | Length settled: M3 × 12 (5.5 mm into the motor; depth 8). Thread from the rear side to confirm on the motor. Slip check open |
| 20 | **Stop impact estimates** | B_ROLL_STOPS.md (inertia about 0.06 kg·m², stiffness "a rough estimate") | The 1 rad/s cap rests on them | Stop damage on a fast arrival | **Joey:** first stop contacts at low speed, inspect | Bench | Open |
| 21 | **Clearances are nominal CAD** | CAD_NOTES.md (2.0 mm gaps, ±0.4 sampling; deflection about 0.45) | Print tolerance and deflection eat a 2.0 mm running gap | Rub marks; not a failure | **Joey:** measure the first prints | - | Open One pair is under the rule in the model itself: drum to fork front 1.977 mm exact (loft overshoot of the r 57 crown), accepted by Joey 2026-11-18; the 2.0 mm rule is waived for this pair (CAD_NOTES, "Adopted 2026-11-17") |
| 22 | **Press fits** | CAD_NOTES.md (plugs Ø6.9 in Ø7; port cap hooks 0.8; RS02 in its bore with 0.45-0.50) | Too tight or loose as printed | Small reprints | **Joey:** try on the first prints | - | Open |
| 23 | **Insert and joint screw lengths** | PRINT_NOTES.md (six ISO 7380 M4, recess "about 3.1", no lengths) | Wrong screws on the bench; a screw into the plug channel (1.5 mm from an insert bore) | Delay; a pierced channel | **Here:** a length for each screw from the CAD | 1 h | **Done** (CAD_NOTES.md "Screw and pin lengths"). The cap's screws are 3 × M3 thread-forming at r 50, 0 / 180 / 270°: M3 × 14 or 16, never 18. The "ears at 125 / 148 / 212°" in `dims.py` (EAR_ANGLES, EAR_PCD) are left over from an earlier cap and are in no part; remove them from the script when the cap is next touched. Two more that bottom: drum on the pitch output with M4 × 18 bare, and a standard 8.1 mm insert in the fork joint |
| 24 | **Loads never run** | CAD_NOTES.md "Not analysed"; C_LOAD_SHARE.md (the fork as two bodies fails to solve) | Pitch stall (60 N·m) into the drum's pitch pad; the flange ring carrying the trunk mouth | Unknown margins on the drum | **Run:** drum pitch-pad case; fork as bonded bodies | 2-3 h of solves | Open. **First drum and cap runs 2026-12-03, not reviewed** ([DRUM_CAP_FE.md](DRUM_CAP_FE.md)): reviewed once the same day. The drum passes with the arm forward (3.95 / 2.77 / 2.64: von Mises / layer tension / shear across layers), is under the mark sideways (1.69 / 1.28 / 1.04) and at a 60 N·m pitch stall (1.33 / 0.69 / 1.19), and lower with gravity and a motor torque together; rounds in the corners do not fix it. **The drum is not for a loaded arm as it is.** The cap's stub and plate pass. The lip's screw seats and the flange ring have no run. **Drum rev B built 2026-12-03, not reviewed** (collar round the driver bore, wider housing relief, window corner rounds, three open oval windows; 229.8 g): sideways 1.93 / 1.29 / 1.45, pitch stall 1.79 / 0.94 / 1.51, roll stall 2.41 / 1.46 / 1.62; lowest combined reading 0.83 (rev A 0.56), though four combined rows read lower than rev A. Better at the worst places, still under the mark |
| 25 | **Wire gauge and crossing in the trunk plan** | Trunk plan (16 AWG to the elbow, yaw as a twist); upper-arm README (18 AWG) | The bundle tested is not the bundle built | Rig result doesn't transfer | **Other (electrical):** one definition | - | Flagged to the coordinator. **Decided 2026-11-15 (Joey):** 16 AWG to both shoulder RS03s and through the pitch and roll crossings; 18 AWG from the yaw RS02 on. Open: whether 18 AWG also replaces 20 AWG below the elbow (Joey's question); the trunk plan's files still say 16 AWG to the elbow (list in WIRING_CONSEQUENCES.md) |
| 26 | **6808 seat changes built?** | D_6808_FITS.md says "not rebuilt yet"; CAD_NOTES.md mass table implies built | If not built, the lip preloads the RS03 bearing | Bearing drag | **Here:** read the Ø52.2 bore and lip off the built parts | 15 min | Git says built (f93957c, 2026-11-11). To confirm on the STL |
| 27 | **Pitch output hole clock** | MEASUREMENTS.md (pattern 7.83 mm off at the exported clock; left side unconfirmed) | The drum doesn't bolt on | Drum reprint | **Here:** check the drum's pad holes against the placed pitch RS03 | 30 min | **Checked 2026-12-03** (DRUM_CAP_FE.md, "Pitch output hole clock"): the hole circles match (r 15.18 and r 15.2, six at 60°); the clock differs by 29°. The drum bolts on with the output turned 29° from the model's position: a pitch zero offset for the software. Left side still unconfirmed on the real motor |
| 28 | **Cover fixing and feed** | CAD_NOTES.md "Still open" (M5 pads are placeholders; T-nuts not checked; feed waits for the shell) | Cover can't be mounted | Cover reprint, 102 g | **Other (torso / shell)** | - | Open; the cover waits |
| 29 | **Shell and spine pads** | CAD_NOTES.md (arm 0.01 mm from the lower spine pad at -11) | Contact with the shell | Shell change | **Other (shell)** | - | On the shell change list |
| 30 | **Yaw zero offset** | SOFTWARE_HANDOFF.md (+40°, "the hardware has no other reference") | A wrong zero points the arm 40° or 60° off | Wrong pose; see 2 | **Other (software):** a zeroing step with a printed reference mark | - | Open |
| 31 | **FEA simplifications** | A_HUB_LUGS.md (lug bolt preload not modelled; peaks under 1.0 read as fixture artefacts) | A real peak is dismissed | Local cracking | **Run:** one case with bolt preload, if item 8 comes back low | 1 solve | Open |
| 32 | **Mass against the target** | CONCEPT.md (520 g target); CAD_NOTES.md (638.5 g, before hub D3c) | Heavier than planned. Static arm moments are 1-2.3 N·m, far under the RS03's 20 | Low | **Here:** note only | - | Shoulder is about 642 g with hub D3c |
| 33 | **Right shoulder** | CAD_NOTES.md ("a mirror, later") | Handed parts mirrored wrongly (motors, screws, socket, offset sign, window) | Low for now | **Here:** plan first | - | Plan in work |
| 34 | **The cable window cuts the two hub-screw tubes beside it** | Not stated (A_HUB_LUGS.md calls it a "small side shave") | Wall round the screw hole is 0.0-0.3 mm over the tube's lowest 4 mm, right above the head's seat ring (the ring itself is whole). Two of six hub screws, one of them a locating screw | A head that seats on half a ring at 0.3 N·m; a sliver that won't print | **Coordinator:** move the window's bore end out past the tubes (entry at r 17.2), or accept. Either needs the arm thread | A rebuild and two solves | Found 2026-11-13; in CAD_NOTES.md. Rank it about 6 |
| 35 | **The lug load was taken as uniform over the plate** | A_HUB_LUGS.md, HUBL_YAW3P38 (304 N per lug, centroid X offset 26.6) | The arm thread's contact solution puts 245 N per lug at 17 N·m, but at X offset 31.2-31.7, right at the outer end. The outer R1.2 root may govern, not the inner one | Hub lug cracks at peak yaw torque | **Run:** HUBL_YAW_COP on hub D3c6 | 1 solve | Running |
| 36 | **Arm-horizontal load and yaw torque together were never run on the D3 lugs** | A_HUB_LUGS.md (HUBS_A ran it on the rev C hub, through the lug holes and spigot) | The arm thread reads shear 1.02 at the +X lug's outer root on its coarse hub for G90 + YAW -17 | As 35 | **Run:** HUBL_G90YAW on hub D3c6, loads from the arm thread's r1g4_lug_loads.txt | 1 solve | Running |
| 37 | **"The slack feeds into the upper arm"** | Implied by the dish loop; the yaw rig was designed for it | The arm has no room for any of the 97 mm (arm thread, CABLE_SLACK.md). All three crossings (yaw, roll, pitch) lack a working way to take up their travel | First power-up tears or chafes the trunk at whichever joint moves furthest | **Joey:** travel needed at each joint. **Here:** [CABLE_TRAVEL.md](CABLE_TRAVEL.md) has the options; rigs after the choice | Decisions; three small rigs | Study written 2026-11-13. Rank it with item 1. **2026-11-15:** yaw: 18 AWG decided, spiral in the dish; pitch and roll unchanged (16 AWG) |
| 38 | **Rear cap screws: 0.7 mm of wall, and they carry the roll stop** | Not stated | The three M3 thread-forming screws go into Ø2.6 pilots at r 50 in the drum; the bore is r 48, so the pilot has 0.71-0.73 mm of wall toward the bore. The cap passes the stop's reaction to the drum through these screws: about 970 N on the worst one at a 60 N·m stall (42-57 MPa in the pilot), 275 N at the 17 N·m software limit (12-16 MPa) | The wall splits when the screw goes in; the cap works loose under stop loads | **Coordinator / Joey:** move the screws out to about r 51.5, with the cap. Part of the roll look build | Drum and cap change | Found 2026-11-13. Rank it about 6 |
| 39 | **The hub lug figures rest on the arm's section totals and on 13 MPa for shear across the layers** | A_HUB_LUGS.md, "The lug case of record" and "Combined cases at the larger of each lug's section and face total" | Hub D3c7 reads 1.58 / 1.59 in shear at the arm's section totals (271-272 N on the governing lug, G90 + yaw ∓17) and 1.42 / 1.44 at its face totals (294-299 N), which the arm says over-read by up to 11%. The 13 MPa allowable has no test behind it | A lug root cracks across the layers below the design load | **Joey:** print and break the shear-across-layers coupon. If it comes in under about 12.3 MPa, or if the face totals are to be the design load, the outer Z-facing root goes from R1.2 to about R1.6 in the next hub revision | Hub root radius | Found 2026-11-14. Decision for now: section totals are the case of record, no new hub revision; the root radius rides with any other hub change |
| 40 | **The fork never had a finite-element case. Now it has: the fork front passes, the fork rear's thin leg does not** | C_LOAD_SHARE.md (the two-body fork model failed with code 24; "the beam model below is the result") | Combined model, 2026-11-14 (`fea_shoulder.py` F2_*: fork front and fork rear as one body, boss on the RS03 output fixed, 6808 seat held radially, the design load of check (a) through the RS02 seat, 590,071 nodes, worst 0.5 mm ball). **Today's fork front: 1.74 or better everywhere** (boss root 3.90 / 3.29 forward, 3.64 / 1.84 sideways; von Mises / layer tension). **The fork rear's leg at its thin section (Y 384-392, where it holds the cable channel): 2.13 / 1.26 forward, 1.80 / 1.55 with the yaw reversed, 1.73 / 0.87 sideways.** The first read of this item (the fork front alone: 0.92 / 0.64 at the neck) was a bound that left the rear leg and the 6808 out; it was far too pessimistic and is withdrawn | The rear leg cracks across its layers at the design load, sideways case first | **Here:** a deeper or wider rear leg at Y 380-395 as a look build, re-run in the combined model. The joint between the two fork parts is solid in this model (1.40 / 2.35 at worst), so the six-screw joint still needs its own check | Fork rear leg section; the cable channel in it | Found 2026-11-14 while checking the yoke look build. **Checked the same day as a look build:** with the leg 2 mm wider each side and 2 mm deeper at Y 380 and 402 (LEG2) the thin section reads 3.22 on layer tension sideways and 5.5 forward, and nothing in the design cases is under 1.6; clearances unchanged. **Settled 2026-11-14:** adopted with the yoke; on the real set the rear leg reads 2.58 or better and nothing in the design cases is under 1.76. Details and all figures: FORK_FRONT_FE.md |
| 41 | **The six-screw joint between fork front and fork rear is solid in the model** | FORK_FRONT_FE.md (the combined model merges the two parts) | The joint region reads 1.76 / 2.62 in the design cases and **0.38 / 0.33 at a 60 N·m stall, 1.34 / 1.16 at the controller's 17 N·m** (the stop tooth's load crosses from the fork rear into the fork front there). Those are upper bounds for six M4 in heat-set inserts and a printed pad | The joint slips, gaps or cracks at the stop, at a load the rest of the fork takes | **Run:** the joint as it is (six bolt connectors with preload, contact on the pad; Intel direct sparse), forward, sideways and stop at 17 N·m | Joint pad size, screw positions, insert bosses | Found 2026-11-14. **Run the same day** (FORK_FRONT_FE.md, "The six-screw joint"): the joint is as stiff as the solid one; design loads read 2.09 or better with 200 N of preload; the stop at 17 N·m reads 1.88 / 1.34 and 2.33 / 1.41 (under 1.5 on layer tension by a little); **the preload itself overloads the 3 mm counterbore floors at 400 N per screw, so the joint screws go to 0.15 N·m**. **Settled 2026-11-14 by the structural revision** (4 mm floors on a solid 4.4 mm plate, 3 mm pad, two gussets): the bolted joint reads 3.06 under 400 N of preload alone, 2.36 or better in the design cases and **1.66 or better at the 17 N·m stop** (1.67 at 400 N); joint screws at 0.3 N·m. At a 60 N·m stall it would read about 0.47: the stall is covered by the software limit, and the bench break test settles it |
| 42 | **The driver-access bore runs through the fork front's neck beside the boss root** | PRINT_NOTES.md (Ø7, straight up, for the 104° RS02 screw) | On the real adopted set the boss root reads 3.41 / 1.93 sideways and 4.44 / 2.48 forward with the bore, against 5.8 / 2.8 and 5.9 / 4.2 on the same part without it. In the stop case the bore's edge reads **0.40 / 0.30 at 60 N·m and 1.41 / 1.06 at 17 N·m**. The earlier dome had the same bore | A crack starting at the bore under a stop load | **Here:** try the bore stopped below the neck (the driver reaching the screw through the open area above the shoulders at an angle, or a ball-end key), or a sleeve; re-run the stop case | Fork front neck | Found 2026-11-14 on the real-set runs. **Settled the same day:** the bore is replaced by a key slot on the hidden underside (a 2.5 mm ball-end key at 20°, bench only; KEY_ACCESS.png). The boss root now reads 6.65 / 3.17 or better in the design cases and 3.4 / 3.0 at the 17 N·m stop |
| 43 | **The released hub D3c7 has six slits right through its top** | Found in the section drawn for [YAW_CABLE_SECTION.png](hub_print/YAW_CABLE_SECTION.png), 2026-11-15 | The imported arm hub's top plate ends at r 19.0 between its six screw spokes; the shoulder's step ring was started at r 19.5. That leaves six arc slits 0.5 mm wide, about 40° long each, through the whole 4 mm plate: the screw plate joins the rest of the hub only by six bridges about 20° wide. The hub-top case's worst spot of record (1.47) is at the bottom of a slit | The hub top is the one joint that carries the whole arm. Away from the screw holes it reads 0.4 (shear across the layers) and 0.65 (layer tension) at the slits | **Here:** filled in the next hub revision (`hub_candidate_mod.py`, SLIT_FILL; `HUB_SLIT_FILL` in the build). Bolted case re-run: 0.4 becomes 0.8 with the slits filled alone, 1.1 with the centre 2 mm taller as well | Hub reprint, about 100 g | **The D3c7 hub now printing is good for the stage 1 fit bench only, not for a loaded arm.** A thin-gap scan of every adopted export (`gap_scan.py`, gaps under 0.8 mm) found no other slit through a part; its other hits are the pointed ends of hollows (the fork front's sleeve hollow, the drum's pockets, one corner on the fork rear) |
| 44 | **The 16 to 18 AWG step and its 10 A fuse have no reachable place** | WIRING_CONSEQUENCES.md, "The 16 to 18 AWG step and its fuse" | The step has to sit between the RS02's tap and the yaw exit: the cavity behind the yaw RS02. The splice fits; one inline fuse holder fits; neither can be reached once the fork rear is on. The RS02's own 5 A drop fuse has the same problem | A blown fuse means taking the fork rear off | **Joey and the power thread:** choose among the five options listed there | - | **Decided by Joey, 2026-11-15: option C.** The 10 A fuse (Littelfuse 0997010.WXN, MINI 58 V) goes in the upper arm just below the yaw joint and is the only fuse below the shoulder apart from the hand's 3 A; the motors' drop fuses go. The shoulder holds the splices only: they fit behind the yaw RS02 side by side with a 5 mm stagger (WIRING_CONSEQUENCES.md, "Decided 2026-11-15"). Still open: the arm's pocket (arm thread); the real XT30(2+2) plug and its lead (item 7); the splice tried by hand |
| 45 | **The roll RS03's screw ear stands in the drum's signal branch** | Wiring render thread, 2026-11-15; measured here on the adopted drum and the vendor RS03 model: [wiring/CLASH_45_drum_signal_branch.png](wiring/CLASH_45_drum_signal_branch.png) | **Real, if the ear is on the motor.** The model has a screw ear on the housing (top Y 474.1, X 147.8-156.2, Z -11.4 to 28.1). The signal branch is Z -13 to -3, so the ear fills 8.4 of its 10 mm width; about 2.0 mm of height is left over it. A 1.2 mm single passes; two singles with 1 mm to spare are 0.2 mm short; a twisted pair (2.4 mm) does not pass. The power branch beside it (16 × 6, Z -31 to -15) is clear, 9.5 mm free | The M12 CAN pair is pinched or cannot be threaded | **Joey:** look at the motor: is the ear there (it is not in MEASUREMENTS.md)? **Then:** run the CAN pair through the power branch (no part change), or deepen the signal branch by 1.5 mm (5.5 mm of drum wall is above it) | None, or a drum change before its first print | Open |
| 46 | **The trunk mouth at the flange ring is a 4.7 mm gap with two turns of about R 4** | Wiring render thread; measured here on the drum, cover and flange ring: [wiring/CLASH_46_trunk_mouth.png](wiring/CLASH_46_trunk_mouth.png) | **Real.** 4.74 mm between the end of the cover's inner wall (X 98.5) and the nose of the drum's mouth block (X 100.5, Y 475.4). The wires come down from the loop channel, pass that gap and turn back into the trunk channel 13 mm further in: an S within about 10 mm. Two 16 AWG wires (3.0 mm) pass single file with 1.7 mm to spare. The static rule for 16 AWG is 15 mm: an S of R 15 across a 13 mm offset needs 25 mm of length, which this stack-up does not have | 16 AWG silicone kinked at a clamp that moves with the pitch joint | **Here, when the pitch crossing is settled:** notch the cover's inner wall back about 12 mm at the mouth and round the block's nose: about R 8, the best this layout gives. R 15 needs the trunk channel moved outward to just under the inner wall (drum change). It does not touch the r 75 opening question (that is the outer wall) | Cover and drum, neither printed | Open; ranks with the pitch crossing |
| 47 | **The fork rear's signal channel joins the power channel in 6.5 mm of height** | Wiring render thread; measured here on the adopted fork rear: [wiring/CLASH_47_fork_rear_junction.png](wiring/CLASH_47_fork_rear_junction.png) | **Real, and not changed by the structural revision** (sections before and after coincide). The 2 mm wall between the channels ends at Y 360.5 and the single 16 × 6 channel starts at Y 354, so the signal wires move up to 11 mm sideways in 6.5 mm and the outermost one lies on the ledge's corner. The RS02's lead joins here too | 1.2 mm singles bent to about R 2 over a sharp corner | **Here, at the next fork rear revision:** end the dividing wall 12 mm higher (Y 372): about R 10 for the singles. Small, away from the joint pad; not FE-checked | Fork rear reprint | **Changed in CAD, 2026-11-17:** the adopted fork rear has the opening 18 mm high with a sloped wall end (the wall ends at Y 372.3 on the signal side). Not tried with wire |
| 48 | **Roll crossing and yaw dish, from the same wire sampling** | Wiring render thread | Roll crossing: 0.3 mm to the fork rear for a signal wire, turns 17 mm apart: known, not re-measured; the roll rig decides. Yaw dish: the third reserved pair (six stacked singles, 7.2 mm) does not fit the 5.5 mm gap; it fits with the hub's centre 2 mm taller (7.5 mm), not with 1.5 mm | - | Roll rig; Joey's decision on the taller hub centre ([hub_print/HUB_TALLER_CENTRE.png](hub_print/HUB_TALLER_CENTRE.png)) | - | Open |
| 49 | **Three bearing zones of the fork are outside the strength record** | FORK_FRONT_FE.md, "What this record does not cover" (audit of 2026-11-15) | The read-outs leave out a band round every fixed or loaded face. With nothing left out the adopted set reads **1.41** on layer tension at the RS02's seat (design load), **1.45** at the 6808 seat's edge at the 17 N·m stop, and **1.07** under a joint screw's head at the stop (1.66 of record). Those readings are at rigid loads and ties and over-read, but nothing better exists for those places | The fork front cracks at the yaw motor's screws, or the fork rear at the 6808 seat, at a load the record calls safe | **Here:** bolted model of the RS02 on the fork front (aluminium stand-in, five M3 with washers, contact, body-safe read-out), design cases and the stop, snug and heavy-handed; the 6808 seat with a stand-in outer race in contact; the six-screw joint with a washer bearing ring instead of the rigid tie | About two hours of solver time; then whatever the fork front and fork rear need, in the same revision as the 3 mm longer skirt | Open, 2026-11-15. **The fork front and fork rear are not to be printed for load before this is run** **Joint, 2026-11-15, adopted set, nothing left out:** passes with no shape change; lowest tension or shear reading 1.04 / 1.93 (stop at 17 N·m, 400 N preload; 1.29 / 2.34 at 200 N), design loads 1.50 / 2.11 or better (FORK_FRONT_FE.md, "The six-screw joint on the adopted set") |
| 50 | **A low viewer can glimpse wires under the fork's sleeve at the sides** | [hub_print/HUB_PLUS3_SKIRT.png](hub_print/HUB_PLUS3_SKIRT.png), 2026-11-15 | Round the front the skirt hides the cable gap (with the skirt 3 mm longer, as today). At the sides and the back the sleeve swells out and its underside is open: what shows is the open bottom of the cavity behind the yaw RS02, where the trunk runs to the exit. A lip on the hub's rim would drag the cable's outer turn; a floor printed in the fork front would trap the support under the sleeve hollow's roof | Wiring not hidden from every angle | **Option, not drawn:** a separate thin bottom ring on the fork (printed flat, clipped or screwed in after wiring) that closes the underside to within about 0.8 mm of the hub's rim | A small new part | Open; Joey's call whether it is wanted |
| 51 | **Where the cable leaves the fork rear for the yaw joint it has nothing to be tied to** | [wiring/WIRING_CLASHES.png](wiring/WIRING_CLASHES.png), panel 4, cut from the adopted fork rear, fork front and hub (2026-11-15) | The fork rear's cable channel ends at its underside (Y 340). From there the wires drop about 25 mm through the open cavity behind the yaw RS02 to the floor of the cable space (Y 315.4), past the notch in the cuff. No tie slot, clip or lip exists on the fork side. **Correction:** this item first said the exit had a square lower lip 1.2 mm above the floor. That was wrong: the adopted parts have no lip there (checked on the fork front's mesh: no horizontal face within 25° of the exit inside r 45) | The yaw spiral needs its fixed end clamped; a loose cable can reach the turning hub | **Here, at the next fork rear revision:** a tie slot or clip at the channel's end | Fork rear | **Changed in CAD, 2026-11-17:** the adopted fork rear has a 2 × 2 mm tie bar across the channel's mouth at the underside (Y 340 to 342). Not tried with wire or a tie |

## Settled so far

### 4. Hub screws (2026-11-13)
- **RS02 output, from the manual's outline drawing** (RS02 user manual 260713, section 1.1): 6 × M4, depth **7 min**, on Ø24;
  three Ø4 (+0.1 / 0) plain holes; 9 × M3, depth 8, on Ø73. "The screw depth should not exceed the depth of the casing thread."
- **Hub, measured on the built part:** the head bears on the boss tube's end at Y 298.1 (ring r 2.15-4.4, 46.3 mm²). The
  output face is Y 319.86. Boss 21.76.
- **M4 × 30:** 8.24 mm into the motor. That is 1.24 mm more than the depth the drawing guarantees.
- **Fix:** 1.6-2.0 mm under the head (two M4 washers, 7 mm outside diameter or less to sit on the Ø8.8 tube end), or
  M4 × 28. Engagement 6.2-6.6 mm.
- **The plain shank still locates:** the reamed length in the hub is 7.3 mm (Y 305.3-312.6), not the 10 mm the note assumed,
  so bearing at 17 N·m is 708 N / (4 × 7.3) = 24 MPa, not 17.7. Bulk SF 1.9.
- **For Joey:** probe one RS02 output hole. If it is 9 mm or deeper, M4 × 30 is fine without washers.

### 5. Fork front on the RS03 output (2026-11-13)
- **RS03 output, from the manual's outline drawing** (RS03 user manual 261013, section 1.1): 6 × M4, depth **6, blind**, on
  Ø30.36; three Ø4 (+0.1 / 0), depth **7, blind**; housing 8 × M4, depth 8, on Ø98.
- **Fork front, measured on the built part:** screw seats at Z 43.0, output face Z 30.64, boss 12.36.
- **Screws:** M4 × 18 engages 5.64 mm. M4 × 16 is short (3.6 mm); M4 × 20 bottoms.
- **Pins:** Ø4, at most 7 mm into the motor. The fork front has its three Ø3.8 (ream to 4.00) holes at 0 / 120 / 240° on
  r 15.2.

### 3. Heat (figures only, 2026-11-13)
- Rated torque is stated with a heat sink: RS02 6 N·m on 260 × 280 mm, RS03 20 N·m on 215 × 220 mm.
- Ambient range -20 to 50 °C. Winding limit 145 °C. Over-temperature fault at a thermistor reading of 135 °C (RS02) and
  145 °C (RS03).
- So the drive protects itself, not the plastic round it. The limit has to come from the controller.

### 2. Yaw stop: what fits inside the outline (2026-11-13, sketch only)

![options](yaw_stop/yaw_stop_options.png)

**Load:** 17 N·m at r 38-40 is about 430-450 N on the stop.

| Option | Where | Contact | At 17 N·m | Verdict |
|---|---|---|---|---|
| A | A fin on the hub rim against a pad inside the fork skirt, in the 2.2 mm gap (r 39.3-41.5), above the rim | 1.6 mm radial × 4 mm: 6.4 mm² | 66 MPa bearing | **No.** Good for about 4 N·m at 15 MPa |
| B | A tooth standing on the dish floor's outer margin (r 33.3-39.3, Y 318.4-322.4, 12 mm long) against the side of the yaw exit housing, which is already there and fixed | 6 × 4 = 24 mm² | 19 MPa bearing; root shear 6.2 MPa (SF 2.1 on the assumed 13); root bending 6.3 MPa (SF 3.5) | **One end only** (below). 0.4 g |
| C | A stop at the arm's collar against the skirt's lower edge | - | - | Outside the smooth outline: breaks the look rule. Arm thread's part |

**Why B gives one end only:**
- The tooth takes 6 mm of the dish's 13.5 mm width, so it must stand in the hub sector the bundle never crosses.
- With the window at 68° and the loop laid round the +X side, that sector is hub 83-172°.
- A tooth at hub 150° meets the exit housing at yaw **-93°**. Nothing in that sector can meet it on the positive side:
  the next contact is at +229°.
- The positive side is the one that matters more: there the loop gets shorter and is pulled tight from about +130°.
- Laying the loop the other way swaps the sides, not the result.

**So:** no hidden hard stop for both ends fits the present dish. What is left:
1. Soft limits, with a torque cap near them as on roll (in SOFTWARE_HANDOFF.md now, as assumed values).
2. Tooth B as a stop for the negative end only, for 0.4 g, if the hub is being rebuilt anyway.
3. A real two-ended stop needs room made for it: a wider dish (the fork skirt and the hub rim move out about 6 mm,
   which changes the outline), or a stop on the arm side.

### 10. Slicing, first look (2026-11-13)

Bambu Studio CLI with the arm's accepted PETG project as the seed (0.20 mm, 6 walls, tree supports on, brim 5), parts in
the orientations of PRINT_NOTES.md. `cad/scripts/shoulder/slice_parts.py`.

| Part | Box on the bed (mm) | Solid mass | Sliced, with support | Time | Warnings |
|---|---|---|---|---|---|
| Drum | 130.5 × 118.2 × 96.8 | 226.8 g | 236.9 g | 9 h 53 min | none |
| Fork front | 109.9 × 108.2 × 165.3 | 155.2 g | 194.7 g | 7 h 29 min | none |
| Fork rear | 73.4 × 27.8 × 119.9 | 63.7 g | 66.1 g | 2 h 58 min | none |
| Rear cap | 113.1 × 113.2 × 18.8 | 85.2 g | 78.1 g | 2 h 27 min | none |
| Flange ring | 155 × 155 × 1.8 | 29.3 g | 28.2 g | 53 min | none |
| Pitch loop cover | 151.7 × 200.7 × 38.9 | 102.2 g | 127.5 g | 3 h 47 min | none |
| Rig: fork, hub, boss, cap | up to 86 × 100 × 22 | 25.8 g | 25.9 g | 25 + 34 + 9 + 5 min of printing, about 1 h 15 on one plate | none |

- **The fork front carries about 40 g of support,** the cover about 25 g. Where it lands and whether it comes out has
  still to be looked at, part by part, in the sliced files. The fork rear is 120 mm tall on a 73 × 28 footprint.
- The hub is left out until its window is settled.
- These are a first look with the arm's settings, not print files.

### 10, continued. Where the supports land (2026-11-13)

Read from the sliced G-code (support extrusion mapped back into the robot's coordinates).

| Part | Support | Where | Comment |
|---|---|---|---|
| Fork front | 37 g | Tree supports from the bed up to 90 mm, spread over the whole footprint; half of it below 30 mm. They stand under the dome cap (it starts 55 mm above the bed), the sleeve roof and the RS02 clearance roof | The most support of any part, and it reaches the RS02 seat. Worth a support-painted project before printing |
| Pitch loop cover | 23.5 g | 84% in the first 10 mm, under the whole back wall | **The back wall is not on the bed:** the feed riser stands about 6 mm proud of it (X 69 against X 75), so the wall prints on support. Turn it over, or split the riser off. The cover waits anyway |
| Drum | 21 g | 64% in the first 10 mm at the lip end, 23% in the next 10; a little at 60-70 mm (the neck) | As expected from the concept. Removal through the bore not yet checked |
| Fork rear | 6 g | 38% in the first 10 mm (the hollow's roof at Y 340-349), the rest up the back to the tooth | As predicted |
| Rear cap | 1.8 g | All in the first 10 mm, under the plate | Fine |
| Flange ring | none | | Fine |

### 14. Pitch loop over 270° (paper, 2026-11-13)

- **Channel:** r 57.4-73.5 (16.1 radial) × 21.1 axial, round the pitch housing. The trunk enters from the fixed cover and
  leaves through the mouth on the moving flange.
- **Length change:** 270° at r 65 is **306 mm**.
- **A spiral (clock spring) cannot do it.** For a 3 mm thick bundle the wound and unwound states need
  (n + 0.75)(58.5 + 1.5 n) = n (73.5 - 1.5 n) turns to balance, which has no solution: the channel is too shallow for
  three quarters of a turn of take-up. The shell-opening study found the same for a cassette (164° in one deck).
- **A folded (rolling) loop fits in angle but not in bend radius.** Folded across the 16.1 mm radial gap, the fold's
  centre radius is 6.5 mm. Folded across the 21.1 mm axial gap, 9 mm. The 16 AWG silicone wires are 3.0 mm: 9 mm is
  their static minimum (3 × OD) and far under any flexing figure (the trunk plan uses 3 × OD = 24 mm for the 8 mm loom
  at the elbow).
- **So:** the pitch crossing has the same problem as the yaw dish, with three times the travel. A second small rig (the
  channel as two rings, the real wires) would show whether a folded loop of loose wires survives. Otherwise the channel
  needs more depth, or the pitch travel a limit.

### 15. Roll crossing in the stub bore (paper, 2026-11-13)

- **Route:** radial channel in the rear cap (centre Z -33.3, on the drum) → along the roll axis through the Ø25 stub bore
  → radial channel in the fork rear (centre Z -51.3). The axial run between the two channels is **18 mm**.
- **Travel:** -11° to +110°, so the two radial channels turn 121° against each other.
- **What the wires do:** two right-angle bends 18 mm apart, inside Ø25, with the second turning 121° round the first. The
  power pair runs 3-8 mm off the axis, so it also swings.
- **Bend radius available:** at most about 8 mm inside the bore; the 16 AWG static minimum is 9.
- **Twist:** 121° over 18 mm is 6.7° per mm. The trunk plan allows 185 mm of free length for 180° at the yaw joint.
- **So:** tight on both counts. A stub-bore rig is two printed pieces and the real wires.

### 34. Hub cable window against the boss tubes (2026-11-13)
Numbers and the table are in CAD_NOTES.md, "Hub cable window against the boss tubes".

### 11. Re-torque against access (2026-11-13)

| Joint | Reachable when assembled | So |
|---|---|---|
| Fork front → RS02 body (5 × M3) | Only the 104° screw; the drum or the cap blocks the other four | Fit the RS02 to the fork front on the bench, wait 24 h, re-torque, then fit the fork front to the drum |
| Hub → RS02 output (6 × M4) | None: the heads are inside the bore at Y 298, behind the arm halves | Fit the hub, wait 24 h, re-torque, then fit the arm halves |
| Fork front → RS03 roll output (6 × M4) | Yes, from the front through the counterbores | Both re-torques as written |
| Fork joint (6 button heads) | Yes, from the back | Both re-torques as written |
| Drum → pitch output (6 × M4) | Through the drum's outboard window; four of six at a 4° tilt with a ball-end key (CONCEPT.md) | Both re-torques, slowly |

- **The second re-torque (after the first bench session) cannot be done on the RS02 body screws or the hub screws
  without taking the arm halves off, and for the RS02 the fork front off the drum.**
- So for those two joints: either accept one re-torque and watch for backlash (SOFTWARE_HANDOFF.md already says to treat
  drift as a loose joint), or plan one strip-down after the first bench session.
- This is from the notes' own access statements. A driver-reach check for every screw in the assembled model has only
  been run for the RS02 screws.

### 12. Bundles against the RS02 in the fork (2026-11-13)

- The sleeve ring below Y 340 is a closed skin round the RS02. With the RS02 in its bore (r 39.3 in r 39.75), the cavity
  behind it (8-27 mm deep, Y 322-340) is closed on the inside.
- It stays open at the ring's flat top (Y 340) until the fork rear is fitted, and at the bottom, where the exit is.
- **So the order that works with the RS02 fitted first:** RS02 into the fork front on the bench → fork front onto the
  drum → feed the bundle down from the top of the ring, round the R 24 bend, out of the exit → fork rear on.
- The bundle is fed 18 mm down a curved pocket by hand. Nobody has tried it. If the yaw crossing becomes a spiral, the
  bundle is longer there (about 470 mm in the dish) and has to be pulled through this pocket first.

### 13. Plugs through the channels (2026-11-13)

- An XT30(2+2)-F body is 16 × 6.5 × 15 mm. The trunk channels are 16 × 6, the RS02 tap is 7 × 6, the stub bore passage
  and the dish are smaller still.
- **No plug, and no plug-in joint break, can be inside a channel, the stub or the dish.** The trunk is threaded as bare
  wire and terminated afterwards. The optional joint breaks of the trunk plan (an XT30 pair at each joint) have no place
  in this shoulder.
- The RS02's own lead is plugged at the motor end first (radially, with the fork front open) and its wires run through
  the tap.

### 16. What the strength record takes for granted about fits (2026-11-15)

- **52. The fork's strength depends on the 6808 carrying radial load with no play.** With 0.1 mm of radial clearance at
  the outer race (as drawn) the fork reads 0.3 to 0.6 at the 17 N·m roll stop and 0.5 to 0.9 under the design load, in a
  model without the RS02; with none it meets the target (D_6808_FITS.md, last section). Decided: a snug outer race,
  sized on the coupon, and a check at assembly that the race does not rock. **Coupon printed 2026-11-15: Ø52.1 as drawn
  fits (a hand push with light pressure, Joey); the housing is Ø52.1, in the adopted fork rear since 2026-11-17.** The no-rock check at assembly stays: it was not reported. Open: the model with the RS02 and the race
  together, to know how bad a loose seat really is.
- **Other places where a result on record holds a printed face as if the fit had no play** (listed, not solved):
  - **Hub in the arm:** the hub cases hold the spigot (Ø71.6) radially and the face at Y 302 axially, as if the arm's
    ring clamped it without play. The fit and the clamp are the arm thread's (shim ring, lug plates).
  - **Hub lugs:** one lug is held rigidly at its hole (said in A_HUB_LUGS.md); the pins' fit in the Ø3.8 holes is not
    modelled.
  - **Fork front on the RS03 output:** the boss face is fixed, as if the six M4 and the three Ø4 pins held it without
    slip. The pins go in reamed holes; the screws are in Ø4.5 clearance holes and are tightened by feel.
  - **Rear cap's stub in the 6808's bore:** the stub and the cap have no case with the bearing's radial reaction on
    them (tens of newtons in use, up to a few hundred at the stop). The inner race is a press fit on Ø40.0.
  - **Roll stop reaction into the drum:** taken through the three locating collars (275 N on the worst, CAD_NOTES); their
    fit in the drum is not modelled. The drum's first strength runs are of 2026-12-03 (item 24, DRUM_CAP_FE.md); they do
    not cover this reaction.
  - **Pitch side:** the drum on the pitch RS03's output and the flange ring have never been analysed; nothing there has
    a figure that could depend on a fit.
- **53. Hub: the washers' rims on the tube ends** (2026-11-15). With the six M4 washers as bodies the tube ends read 1.33
  to 1.45 in shear and, at the washer's rim, 0.86 in layer tension on the 0.5 mm ball (1.47 on 1 mm), at snug preload
  (A_HUB_LUGS.md, "The six M4 washers as bodies"). Accepted for the print in hand with "snug only, re-snug once". For the
  next hub revision: a raised land dia 8.5 × 0.5 under each washer, or the tubes at dia 12.
- **54. Fork: the 104° washer's rim** (2026-11-15). The seat candidate sf5 passes everywhere but in shear on the 0.5 mm
  ball under that rim (0.92 to 0.94 on the fine mesh, in compression; FORK_FRONT_FE.md). Accepted with the statement.
- **Sheet for Joey, 2026-11-15:** [wiring/WIRING_CLASHES.png](wiring/WIRING_CLASHES.png) shows items 45, 46, 47, 51 and 44 side by side with the proposed fix and whether each needs a shape change (45 none; 46 cover and drum, after the pitch rig; 47 and 51 fork rear; 44 a decision among five options, a shape change only for a door).
- **Fork rear follow-up candidate "fr2" for items 47 and 51 (2026-11-15):** **adopted 2026-11-17, with the housing at Ø52.1** (CAD_NOTES, "Adopted 2026-11-17", with the clearance sweep on the real set). As built for the look: sheet [wiring/FORK_REAR_WIRING_CANDIDATE.png](wiring/FORK_REAR_WIRING_CANDIDATE.png). `build_parts.py fork_rear` with `FR_JOIN_H=18 FR_TIE_BAR=1`: the opening between the signal and power channels 18 mm high with a sloped wall end (the dividing wall ends at Y 372.3 on the signal side instead of 360.3), and a 2 × 2 mm tie bar at the underside (Y 340 to 342, from the front wall to inside the outer skin, 2 mm left of the yaw axis). Below Y 349 the fork rear is a hollow shell about 40 mm wide and 8 mm deep (the exit bend), not a 16 × 6 channel: the bar crosses that hollow. 66 mm³ less plastic, 68.3 g; outline unchanged (bounds equal, the bar's end 0.7 mm inside the skin); one body, integrity check passes. Strength with both stand-ins, washers as bodies and the snug race, fork body alone, nothing left out (0.5 / 1 mm ball, layer / shear / von Mises, lowest away from the RS02 screws): roll stop at 17 N·m 1.90 / 1.90, 1.77 / 2.18, 2.15 / 2.79 against 1.85 / 1.91, 1.62 / 2.21, 2.31 / 2.94 for the adopted part; forward design load 2.16 / 2.37, 1.93 / 2.45, 2.60 / 3.10 against 1.85 / 2.24, 1.91 / 2.39, 2.45 / 3.05. No measurable change. Two earlier builds of the bar were wrong (a loose body; a 0.6 mm nub through the skin) and were corrected before any figure was taken. Not tried with wire.

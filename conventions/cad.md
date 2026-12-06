# CAD in git

**Status:** agreed by Joey, 2026-11-08. Sol 6.1 and Grok 4.6 reviewed this process over five rounds ([marengo PR #281](https://github.com/jaylamping/marengo/pull/281)) and
both agreed. This repo starts its `cad/` tree empty: files come over from marengo only when work needs them.

This page is how CAD files (SolidWorks parts, assemblies and drawings, STEP/STL exports and print files) are versioned. The
runtime never reads them (tenet 2).

## 1. What goes in git

**Git holds the design of record. The CAD workstation holds everything that led to it.**

| Versioned (binaries through Git LFS) | Ignored (stays on the CAD workstation) |
|---|---|
| The one current file of each part and assembly: the file the robot assembly or a print uses today, in its region folder | Variants, studies, test and render copies: `_wip/<topic>/` |
| The STEP/STL export of a current part that something uses (a print, a review, a URDF, another tool) | FEA and solver output: `_sim/<region>/`, `*.CWR`, `*.STE` |
| The exact 3MF of anything printed, with its G-code and settings checklist | Old copies and raw review logs: `_archive/` |
| Review packets at a gate: markdown and key renders | SolidWorks `.checkpoints/`, `~$` lock files, `Backup of *` copies |
| Vendor models, references, drawings, CAD scripts and macros | Any file at or over the size limit |

The LFS patterns are in [.gitattributes](../.gitattributes) and the ignore rules in [.gitignore](../.gitignore).

**Why:** a clone should give anyone the robot as it is now, while the experiments that led there would fill the LFS quota for
nothing.

## 2. Rules

1. **Work in `_wip/`.** New ideas, variants and experiments start there and are never committed.
   Print files that are not released (test rigs, coupons, the 3MF and G-code of a staged or superseded revision) go in
   `cad/_wip/prints/<region>/`. They are never committed, are copied between machines by hand, and move to
   `cad/prints/<region>/` only through the gate ([part-lifecycle.md](part-lifecycle.md)).
2. **Promote when chosen.** A part moves into its region folder when it is picked: it passes its gate, or an assembly or a
   print starts using it. Move and rename native files **inside SolidWorks** (Pack and Go or SOLIDWORKS Explorer), never with
   a plain file move. Rebuild and save the top assembly, stage everything, then run
   `python tools/cad/check_sw_refs.py --all` on Windows and commit with nothing saved in between: every reference of every
   tracked part, assembly and drawing must resolve to a committed or staged file in `cad/`, outside the scratch folders, and
   it refuses if a scanned file's working copy differs from its staged copy. **Why:** a plain move breaks every assembly that
   references the file, and the break only shows when someone opens it.
3. **Overwrite in place.** Region, export, print and drawing folders hold only the current version; git history is the
   version trail. No `_v2`, `_revC`, `_final`, `(2)` or `Copy of` files there.
4. **Commit at a gate, not on every save.** Commit native files at the end of a design pass or a review gate, and squash
   interim saves before pushing. **Why:** GitHub Free gives 10 GiB of LFS storage and 10 GiB of downloads a month, and every
   pushed version of a file is stored for good, even after it's overwritten.
5. **No file at or over the size limit** ([PLAN.md](../PLAN.md#repo-toolchain-ci-and-deploy)), LFS included.
   `python3 tools/check_file_sizes.py` checks the working tree, `--staged` the next commit and `--range <revs>` the commits
   being pushed; [scripts/check.sh](../scripts/check.sh) and CI run the working-tree check on every PR. Simplify or split a
   file that large, or keep it in `_wip/`. **Why:** GitHub rejects plain files of 100 MiB, and one large LFS file eats the
   quota. CI sees a file only after the push has uploaded it, so CI alone can't save the quota: check before pushing.
6. **Prints:** commit the exact 3MF that was printed, its G-code and the settings checklist, overwriting the previous print of
   that part. **Why:** the G-code is the true record of the print; Bambu Studio has changed saved 3MF settings on open.
7. **Reviews** pin the exact design they reviewed: commit the CAD first, then the packet, whose markdown carries a
   `Pinned commit: <full 40-character SHA>` line and links files by `https://github.com/jaylamping/roark/blob/<sha>/cad/...`.
   A packet holds markdown, key renders (each under about 2 MB) and small data; raw logs, prompts and bulky data stay in
   `_archive/`. **Why:** files are overwritten in place, so only a commit link still shows what was reviewed.

## 3. Folder layout

CAD lives only under `cad/`. Folders are split by body region, with a few function folders beside them. Left and right go in
the file name, not the folder. A region folder is created when its first file is committed.

```
cad/
  robot.SLDASM                root robot assembly
  # body regions: native parts and assemblies, plus .md notes
  torso/  waist/  shoulder/  upper-arm/  elbow/  forearm/  hand/  hip/  leg/  head/  neck/  shell/
  arm/                        whole-arm assemblies only
  fixtures/                   test stands, jigs and rigs (not part of the robot)
  electronics/                board models for fit checks
  # function folders
  vendor/<maker>/             purchased models (actuators, frame hardware, compute, fasteners)
  reference/                  read-only references and datum reports
  exports/<region>/           STEP/STL exported from native CAD
  prints/<region>/            3MF, G-code and settings checklist of each printed part
  reviews/<region>/<YYYYMMDD>_<topic>/   review packets
  drawings/<region>/          SLDDRW and PDF drawings
  scripts/                    CAD automation scripts and macros
  # scratch (gitignored): nothing a kept assembly references
  _wip/<topic>/  _sim/<region>/  _archive/
  _wip/prints/<region>/       print files not released yet (rule 1)
```

## 4. Names

| What | Pattern | Example |
|---|---|---|
| Part | `<region>_<part>[_left\|_right].SLDPRT` | `shoulder_pitch_bracket_left.SLDPRT` |
| Assembly | `<region>_<what>_asm.SLDASM` | `arm_left_asm.SLDASM` |
| Vendor model | `vendor_<maker>_<model>.<ext>` | `vendor_robstride_rs03.SLDPRT` |

Lower case, words joined by `_`, no robot name (tenet 7). A region whose folder has a hyphen uses `_` in file names:
`upper-arm/upper_arm_link_left.SLDPRT`.

## 5. Layout check and export records

`python3 tools/cad/check_cad_layout.py` checks the folder on disk (scratch included); `--repo` checks what git tracks, from the
index, against the rules in the index, so it works without LFS content and checks a commit by its own rules. [scripts/check.sh](../scripts/check.sh) and CI
run `--repo` and the tests in `tools/cad/`. The rules it reads live in
[cad/manifests/cad-layout.json](../cad/manifests/cad-layout.json) (folders, file types, version-copy pattern, review limits)
and [cad/manifests/cad-conventions.json](../cad/manifests/cad-conventions.json) (names). Add a region there and in section 3
before creating its folder.

It fails on: a loose file at the top of `cad/`, an unknown top-level folder or a folder name not in lower case; a file type
outside its folder's list in `cad-layout.json`; FEA output outside `_sim/`; a version copy (`_v2`, `_revC`, `_final`, `(2)`,
`Copy of`) in a region, export, print or drawing folder; a review file outside `reviews/<region>/<YYYYMMDD>_<topic>/` or over
the review file limit; a missing or malformed `exports.json`; and, in `--repo`, a CAD file outside `cad/`, a CAD file
committed as a plain blob instead of through LFS, two paths that differ only in case, or any tracked file in a scratch folder,
lock file or Explorer file. It warns on names that break section 4 (case, region prefix, robot name), review files and packets
over the warning limits, and packets with no `Pinned commit:` line. The limits are `reviewLimits` in `cad-layout.json`.

**Export records.** Each STEP/STL in `exports/` has an entry in
[cad/manifests/exports.json](../cad/manifests/exports.json): the export, its source part, configuration, export settings, and
the SHA-256 of both (for an LFS file, the `oid` in its pointer). Record one right after exporting:
`python tools/cad/record_export.py exports/<region>/<file> <region>/<part>.SLDPRT --config <name> --settings "<STEP AP214, ...>"`. The check warns when the source changed after the export
(stale) or an export has no entry, and fails when an export no longer matches its entry. **Why:** an export that silently
drifts from its part is how a print or a URDF ends up built from the wrong geometry.

## 6. Writer lock, hooks and LFS budget

**Writer lock.** Several sessions share the one checkout on the CAD workstation. Before a session opens SolidWorks to change anything in
`cad/`, it takes the lock and names itself in that shell:

```bash
python3 tools/cad/cad_lock.py acquire <name>   # prints the CAD_WRITER value to export in this shell (<name>:<token>)
python3 tools/cad/cad_lock.py refresh          # during long work, at least every few hours
python3 tools/cad/cad_lock.py release          # after the commit
```

PowerShell: `$env:CAD_WRITER = "<name>:<token>"`. The token is new on every acquire, so two sessions that pick the same name
never share the lock. Hold it too while switching branches, resetting or pulling in that checkout. The pre-commit hook refuses
a commit that touches CAD unless `CAD_WRITER` holds the lock, and refreshes it. A lock not refreshed for 4 hours is stale, even
if SolidWorks is still open: make sure that session has stopped and closed its SolidWorks, then
`acquire <name> --take-stale`. Every change to the lock runs under a short mutex file, `.cad-writer.lock.mutex`; an unreadable
lock, or a mutex left by a crash, is cleared by hand. **Why:** two sessions saving into one tree, or one committing while another is mid-save, corrupt
assemblies in ways that only show when someone opens them.

**Hooks.** Install once per clone that commits CAD, and again after `git lfs install`:

```bash
python3 tools/cad/install_hooks.py
```

pre-commit checks staged sizes and, when CAD is staged, the lock and the `--repo` layout. pre-push checks the pushed sizes and
the LFS budget for all refs of the push together, runs any `pre-push.local`, and only then runs `git lfs pre-push`, so nothing
is uploaded for a refused push; it fails if Git LFS is missing. Git LFS's stock pre-push hook is replaced; any other existing
hook is kept as `<hook>.local` and still runs. CI repeats the size and layout checks, so a `--no-verify` commit is
still caught at the PR.

All worktrees of a clone share one hooks folder, so `install_hooks.py` runs only from the main checkout and refuses in a
linked worktree. A worktree whose
branch has no `tools/cad/hooks/` (one cut before them) prints a warning and skips the CAD checks; its pre-push still runs Git
LFS. **Why:** on Joey-PC an install from a CAD worktree once broke every commit in the power-board worktrees.

**LFS budget.** The pre-push hook fails a push over the per-push or storage limit in
[cad/manifests/lfs-budget.json](../cad/manifests/lfs-budget.json): 300 MB in one push, and 8 GB stored in total, with a
warning from 6 GB. There is no monthly limit. **Why:** GitHub Free's 10 GiB of LFS storage is a running total of every
version ever pushed, not an allowance that refills each month, so the total is the figure to cap. With Joey's OK for
that one push, run `CAD_BUDGET_OK=1 git push ...` (never export it). `python3 tools/cad/lfs_budget.py report` shows the
total and what each month added.

**How it is counted.** The hook reads the LFS pointer files in git history, so it needs no LFS content. "Stored" is every
distinct LFS object reachable from the remote's branches as this clone last fetched them; a new version of a file is a new
object, and the old one still counts. The push adds the objects in its commits that the remote does not hold yet. This is
a lower bound: objects from deleted branches or rewritten history are still stored by GitHub, and with stale
remote-tracking refs it can count an object the remote already has as new. Fetch before a big push. Check the real figure
on GitHub (Settings, Billing, Git LFS) at the start of each month.

## 7. Clones and bandwidth

Install [Git LFS](https://git-lfs.com) and run `git lfs install` once per machine before adding anything under `cad/`. Without
it, `git add` stores a CAD file as a plain blob, in history for good.

Downloads have their own limit: 10 GiB a month, and every LFS download counts against it, including each clone and each
pull of new CAD on every machine (holly-pc, Joey-PC, the Mac, cloud sessions). The storage cap above does not cover this. CI checks out without LFS content, and every check here reads sizes from
the pointer files. A plain `git clone` on a machine with Git LFS installed downloads all of it, so clone with
`GIT_LFS_SKIP_SMUDGE=1 git clone ...` unless you need the CAD, then fetch only what you need:
`git lfs pull --include "cad/shoulder/**"`.

## 8. Backup

`_wip/`, `_sim/` and `_archive/` exist only on the CAD workstation. Git is not their backup, and holly-pc has no backup of
its own yet: promote a design before it would hurt to lose it. Joey-PC keeps the copies made when CAD moved to holly-pc.

## 9. CAD workstation

CAD and FEA work runs through [`cad-daddy`](https://github.com/jaylamping/cad-daddy) (pinned in
[tools/cad/cad_daddy_pin.json](../tools/cad/cad_daddy_pin.json)), either on a local Parallels Windows VM (primary on
macOS; active SolidWorks scratch stays on fast local `C:\Temp\cad-daddy\jobs\` inside the VM while scripts and promoted
artifacts sync through the shared checkout) or natively on a Windows workstation (`holly-pc` / `Joey-PC` fallback).
See [cad-workstation.md](cad-workstation.md) for the active VM lease, detached job, and permission rules.

- On native Windows workstations (`holly-pc` / `Joey-PC`), files are worked on from local disk, never over a LAN share.
- SolidWorks runs hidden by default ([cad-daddy `solidworks/RULES.md`](https://github.com/jaylamping/cad-daddy/blob/46c3609b681cae571dc7b72388e1d95c9931f3de/solidworks/RULES.md)).

### SolidWorks and Bambu Studio settings on holly-pc

holly-pc's SolidWorks is a fresh install. Its defaults differ from Joey-PC's in ways the scripts relied on without saying so
(found while rebuilding the upper arm R1, 2026-11-11). Set these in the script that exports, not by hand, and log them:

| Setting | Joey-PC (as the v26 exports show) | holly-pc default | What to do |
| --- | --- | --- | --- |
| Default part template | set, **IPS** units | **none** | Pass a template (`SW_PART_TEMPLATE`, e.g. `C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\templates\MBD\part 0051mm to 0250mm.prtdot`) and set the document to MMGS (`SetUserPreferenceInteger(263, 0, 5)`). STEP exports then come out in mm instead of inches; the geometry is the same. |
| STL: do not translate to positive space (toggle 71) | on | **off**: STLs shift by the part's negative extents | Turn it on. Anything that reads an exported STL in the CAD frame breaks otherwise. |
| STL binary (69), units (211 = mm), quality (78) | binary, mm, Fine | same | Set them anyway. Fine reproduced the v26 face counts. |
| STEP AP (75) | AP203 | AP203 | Set it anyway. |
| Simulation solver, mesher, Jacobian points | defaults | defaults | `p3_fea.py` logs them. The smoke test re-solved two Joey-PC cases within 2 %, with nearly the same node counts. |

`cad/scripts/arm/organic_master.py` does all of this at startup; copy that block into other export scripts.
The shoulder's `swk.export()` sets toggle 71 for each export and puts the old value back. **Why:** joey-vm's SolidWorks had it
off (2026-11-15): a fork rear STL came out 60.931 mm off in Z, and the mesh comparison against the candidate then ran
past its 6 GB cap before it could say so. Compare the bounds of two meshes before any surface comparison.

Bambu Studio **2.09.01.70**, the version the upper-arm slices used, is installed at `C:\Program Files\Bambu Studio`. Its GUI had
not been run, so `%APPDATA%\BambuStudio\system\BBL` didn't exist. Fall back to the presets the install ships in
`resources\profiles\BBL`. Re-slicing the reviewed ring that way reproduced the stored slice exactly (3465 s, 19.04 g).

## 10. Requirements, gate and print log

Each printed part also has a requirements spec in its region folder, a pre-print gate report and a print log in
`prints/<region>/`: [part-lifecycle.md](part-lifecycle.md). Sharing the CAD workstation between threads (worktrees,
VM leases, detached `cad job` execution, and permissions): [cad-workstation.md](cad-workstation.md).

## 11. Modelling for robust features

Lessons from scripting the arm parts through the SolidWorks API. Each one cost a rebuild or a wrong FEA result.

1. **Round shapes before they meet.** Build a plate or boss that needs rounded edges as its own body, round it while it is
   free, then combine it with the main body. Fillets on the intersection edges of merged bodies fail far more often.
2. **Outline with real lines and arcs.** Sketch profiles from lines and three-point arcs, not from point-by-point polylines:
   a polyline outline gives hundreds of edges, and fillets across them fail.
3. **End posts on the surface they meet.** A post that runs into a sloped skin ends offset from that skin face (an
   up-to-surface end with an offset), not blind or up-to-next. A flat end either leaves a gap at one edge or breaks out of the
   skin at the other.
4. **Leave 1 mm or cut clean through.** Keep every cut, recess and notch at least 1 mm from another surface, including a round
   or the inside of a skin, or take it right through. Near misses leave 0.05-0.3 mm walls and slivers that print badly and
   break FEA meshes.
5. **Relieve mouths for root fillets.** Where a lug or key with root fillets enters a slot or notch, widen the slot's mouth
   over the fillet depth plus the axial tolerance, so the fit and the contact stay off the fillet.
6. **Check a feature's direction, not just its volume.** A symmetric extrusion adds about the same volume either way; confirm
   which side its faces landed on.
7. **Check every part after every change.** Re-run the mesh, thin-wall, support and overlap checks on the split parts, not just
   on the master, after each geometry change. Fixes create new slivers somewhere else.
8. **Put FEA loads where the contact is.** Apply a contact load to a pad face over the area that really bears, pick it by a
   point on that face, and let a load connector tie only what the real part ties. List every region left out of a result and
   why, next to the result.

## 12. Bambu Studio P2S slicing and supports (PETG / PETG-HF)

Every `.3mf` sliced for the Bambu Lab P2S (`0.4 mm High Flow` nozzle) follows these rules, verified directly against `Metadata/plate_1.gcode` and on-printer prints.

1. **Stay close to Bambu's stock `0.20mm Standard @BBL P2S` preset.** Override only verified root causes. Do not shotgun-override `tree_support_wall_count`, branch diameter/angle, support line width, or support speeds — extra overrides waste `100–150 g` and hours without fixing root causes.
2. **Prefer `Textured PEI Plate` for large structural PETG / PETG-HF prints:**
   - Bambu's P2S start G-code raises the nozzle `G29.1 Z0.03` on `Cool Plate SuperTack` vs. `G29.1 Z0.01` on `Textured PEI Plate`, and SuperTack loses PETG grip locally from IPA wipes, skin oil, or leftover PLA residue.
   - Proven Layer-1 adhesion formula for `Textured PEI Plate`: **`80 °C` Layer 1 / `75 °C` body**, **`0.24 mm` initial layer height** (`initial_layer_print_height = '0.24'`), and **`245 °C` Layer 1** for PETG-HF (`255 °C` for standard PETG). Wash plates with warm Dawn dish soap + water only (never IPA on SuperTack), wipe the nozzle tip before homing, and keep any **VentoBox / aux fan off for Layers 1–3**.
3. **Mandatory support & Layer-1 root-cause fixes:**
   - `independent_support_layer_height = '0'`: Bambu's default (`1`) skips Layer 2 on supports and prints Layer 3 at `0.279 mm` (`70%` of a `0.4 mm` nozzle), causing PETG supports to under-squish and delaminate/fray. Keep supports synced at `0.20 mm`.
   - `raft_first_layer_density = '100%'` and `raft_first_layer_expansion = '5'`: Bambu's default `90%` leaves loose zigzag islands under tree bases that snag and peel on Layer 1 travels.
   - Slow Layer 1 + controlled travel + vertical Z-hop: `initial_layer_speed = ['25', '25', '25']`, `initial_layer_infill_speed = ['30', '30', '30']`, `initial_layer_travel_acceleration = ['1500', '1500', '1500']`, `travel_speed = ['500', '500', '500']` (stock `1000 mm/s` still emits `F60000` on Layer 1), `reduce_infill_retraction_mode = 'Disabled'` (Bambu Studio 2.09; replaces deprecated `reduce_infill_retraction`), `retraction_minimum_travel = ['1', '1', '1']`, and `z_hop = ['0.6', '0.6', '0.6']` with `z_hop_types = ['Normal Lift', 'Normal Lift', 'Normal Lift']`.
   - `support_type = 'tree(auto)'`, `support_style = 'tree_hybrid'` (Bambu default), `support_on_build_plate_only = '1'`. Avoid `Tree Slim` (frays in PETG) and `Normal Snug` through open truss windows (locks into PETG). `Tree Strong` is unnecessary once layer height and base density are fixed.
   - `support_threshold_angle`: use `15°` on tall truss/frame parts with `45°` diagonals so supports target flat `0°` overhangs only (saves `~130 g` vs `30°`); use `45°` only on organic/curved parts that genuinely need steeper overhang support.
   - Keep stock `support_top_z_distance = '0.2'` and `support_interface_spacing = '0.5'` (`2` interface layers) so the first overhanging roof layer does not droop (`0.24 / 0.60` causes droop). Set `support_object_xy_distance = '0.5'` for clean side release in PETG.
4. **Anti-warp for large flat PETG footprints (no full raft):**
   - Never set `raft_layers > 0` for PETG (welds to PETG and ruins mating-face flatness).
   - Use `brim_type = 'outer_only'`, `brim_width = '8'` on large footprints (`5` on medium parts; `no_brim` only where a brim flashes tight bed-face slots).
   - Keep `additional_cooling_fan_speed = 0%` (aux fan off), door closed, and `sparse_infill_pattern = 'gyroid'` for sparse infill (never `grid`, whose crossings snag PETG; `100%` solid parts use `zig-zag`).
5. **Fix Bambu's `Generic PETG HF` `220 °C` profile bug:**
   - Bambu Studio's stock `Generic PETG HF @BBL P2S 0.4 nozzle` defaults to `220 °C`, which is too cold for PETG-HF (including Inland High Speed PETG+ / eSUN PETG+HS) on a `0.4 mm High Flow` nozzle (weak Z-layer adhesion and frayed supports).
   - Set `nozzle_temperature = 245 °C` and `nozzle_temperature_initial_layer = 245 °C` (or select `Bambu PETG HF` for official Bambu spools). Standard `Generic PETG` is already `255 °C`.
6. **Slicing-script `.3mf` rules and G-code check:**
   - Speed, retraction, and lift keys (`initial_layer_speed`, `initial_layer_infill_speed`, `initial_layer_travel_acceleration`, `travel_speed`, `support_speed`, `support_interface_speed`, `retraction_minimum_travel`, `z_hop`, `z_hop_types`) are 3-element string lists in `Metadata/project_settings.config`, not scalars.
   - `different_settings_to_system` has **`N + 2`** entries for an `N`-filament project: `[0]` Process, `[1 .. N]` Filaments `1 .. N` (one entry per filament slot), and `[N + 1]` (`[-1]`) Printer. Register every overridden process key in `[0]`, every modified filament key in `[1 + i]` for each touched filament `i`, and every printer key (`z_hop`, `z_hop_types`, `retraction_minimum_travel`) in `[N + 1]`, or Bambu Studio silently resets it on open.
   - After slicing, verify in `Metadata/plate_1.gcode`: `Support` appears on Layer 2 as well as Layers 1, 3, and 4 (all `0.20 mm` on L2+), executable nozzle temp (`M104`/`M109`) is `245–255 °C` (never `220 °C`), bed temp (`M190`) matches the plate (`80 °C` Textured PEI L1), `G29.1 Z0.01` is active for Textured PEI, and `M106 P2` (aux fan) never fires during the print body.

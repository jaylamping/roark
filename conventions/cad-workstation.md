# Sharing the CAD workstation between threads

**Status:** active (authoritative for CAD workstation execution; see [cad.md section 9](cad.md#9-cad-workstation)).
Product worktrees, CAD writer locks, git hooks, and acceptance gates live in `roark` (`tools/cad/`).
SolidWorks COM/FEA helpers, detached job execution, VM leases, and workstation guards live in the pinned
[`cad-daddy`](https://github.com/jaylamping/cad-daddy) repo ([tools/cad/cad_daddy_pin.json](../tools/cad/cad_daddy_pin.json))
and are driven through the `cad` CLI (`cad contract --json`).

## 1. One worktree per thread, detached jobs through `cad`

- **Worktree:** each thread works in its own git worktree of `roark`, never directly in the main checkout:

  ```bash
  git -C /path/to/roark fetch origin
  GIT_LFS_SKIP_SMUDGE=1 git -C /path/to/roark worktree add /path/to/roark-wt/<session> -b <branch> origin/main
  ```

  `<session>` is a short lowercase name (`left-arm`, `power-board`). Pull only the LFS paths you need
  ([cad.md section 7](cad.md#7-clones-and-bandwidth)).
- **SolidWorks execution & install:** do not copy `sw_instance.py`, `swkit.py`, or `swfea.py` into `roark`.
  1. Install the `cad` CLI from the commit pinned in [tools/cad/cad_daddy_pin.json](../tools/cad/cad_daddy_pin.json):
     `uv tool install --editable /path/to/cad-daddy`.
  2. For Windows Python callers such as `tools/cad/check_sw_refs.py`, set `CAD_DADDY_ROOT=/path/to/cad-daddy` (or
     install into that interpreter with `python -m pip install -e "/path/to/cad-daddy[windows]"`). `cad_daddy.py`
     verifies the checkout commit against the pin before importing.
  3. Run `cad contract --json` for the live CLI/HTTP contract and follow `cad-daddy/skills/` and `solidworks/RULES.md`.
- **Mandatory VM leases:** every agent driving a shared Parallels CAD VM must acquire a tokenized lease with its
  originating `--thread-id` before running jobs and release it when finished:

  ```bash
  cad doctor --json
  cad vm lease acquire <session> --thread-id <thread-id> --harness <harness> --task "<what>"
  export CAD_VM_LEASE=<session> CAD_VM_LEASE_TOKEN=<owner_token>
  ```

- **Detached CAD/FEA jobs (replaces the old `fea_runner.py` proposal):** run build and FEA scripts through
  `cad job submit --script <path.py> --request-id <id>` and `cad job wait <job_id>` rather than blocking shell commands.
  The detached runner keeps active SolidWorks scratch on fast local disk (`C:\Temp\cad-daddy\jobs\` inside Windows),
  auto-beats the VM lease during long solves, survives harness timeouts, and writes structured telemetry to
  `~/.cad-daddy/logs/events.jsonl`.
- **CAD writer lock & hooks:** [cad.md section 6](cad.md#6-writer-lock-hooks-and-lfs-budget) applies to any commit
  under `cad/`. Never run `tools/cad/install_hooks.py` from a worktree; hooks are shared by every worktree of the clone.

## 2. Promotion checks owned by `roark`

Follow [cad.md section 2](cad.md#2-working-and-promoting) in exact order after exporting `.step`/`.stl` artifacts
(always in mm, model frame, `swSTLDontTranslateToPositive`):

```bash
# 1. Record the export provenance in cad/manifests/exports.json (serialized via OS lock)
python3 tools/cad/record_export.py exports/<region>/<part>.step <region>/<part>.SLDPRT --config Default --settings "STEP AP214"
# 2. Rebuild and save the top assembly after any part rename/move, then stage the promotion
git add cad/<region>/<part>.SLDPRT cad/exports/<region>/<part>.step cad/manifests/exports.json
# 3. Verify references across all staged/tracked assemblies (Windows; resolves pinned cad-daddy)
python3 tools/cad/check_sw_refs.py --all
# 4. Verify tracked CAD layout and pre-print gate reports
python3 tools/cad/check_cad_layout.py --repo
python3 tools/cad/gate.py --verify
```

## 3. What threads may run, and what needs Joey

**Routine (reversible, PR-gated):** read-only git; `git add`, `git commit`, `git push` to a non-`main` branch;
`git worktree add`; `git lfs pull/fetch/ls-files/status`; `git config --worktree`; read-only `cad` commands
(`cad doctor`, `cad contract`, `cad vm status`, `cad vm lease list`, `cad job status/list/logs/wait`); mutating only
**this thread's own** lease (`acquire`/`beat`/`release` with own token) and **this thread's own** detached jobs
(`submit`/`cancel`); and `tools/cad/` checks except `cad_lock.py acquire --take-stale`.

**Needs Joey at the keyboard (or explicit OK):**

- deleting files outside the thread's own worktree or pushing directly to `main`;
- changing shared git hooks (`tools/cad/install_hooks.py`, `git lfs install`);
- cancelling another thread's job (`cad job cancel <other-id>`), force-releasing another thread's lease
  (`cad vm lease release --force`), forcing a shared VM shutdown (`cad vm stop --force`), force-killing another
  session's SolidWorks (`cad-daddy/solidworks/sw_kill.py --force`), or taking over a stale CAD lock
  (`cad_lock.py acquire --take-stale`);
- pushing over the LFS budget (`CAD_BUDGET_OK=1`).

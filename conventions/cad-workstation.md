# Sharing the CAD workstation between threads

**Status:** active. Product worktrees, CAD writer locks, git hooks, and acceptance gates live in `roark` (`tools/cad/`).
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
- **SolidWorks execution:** do not copy `sw_instance.py`, `swkit.py`, or `swfea.py` into `roark`. Install or clone the
  `cad-daddy` commit pinned in [tools/cad/cad_daddy_pin.json](../tools/cad/cad_daddy_pin.json), run `cad contract --json`
  for the live interface contract, and follow `cad-daddy`'s `solidworks/RULES.md` and `skills/`.
- **Mandatory VM leases:** every agent driving a shared Parallels CAD VM must acquire a tokenized lease with its
  originating `--thread-id` before running jobs and release it when finished:

  ```bash
  cad doctor --json
  cad vm lease acquire <session> --thread-id <thread-id> --harness <harness> --task "<what>"
  export CAD_VM_LEASE=<session> CAD_VM_LEASE_TOKEN=<owner_token>
  ```

- **Detached CAD/FEA jobs (replaces the old `fea_runner.py` proposal):** run build and FEA scripts through
  `cad job submit --script <path.py> --request-id <id>` and `cad job wait <job_id>` rather than blocking shell commands.
  The detached runner keeps SolidWorks scratch on fast local disk, auto-beats the VM lease during long solves, survives
  harness timeouts, and writes structured telemetry to `~/.cad-daddy/logs/events.jsonl`.
- **CAD writer lock & hooks:** [cad.md section 6](cad.md#6-writer-lock-hooks-and-lfs-budget) still applies to any commit
  under `cad/`. Never run `tools/cad/install_hooks.py` from a worktree; hooks are shared by every worktree of the clone.

## 2. Promotion checks owned by `roark`

After a CAD script exports `.step`/`.stl` artifacts (always in mm, model frame, `swSTLDontTranslateToPositive`):

```bash
python3 tools/cad/record_export.py exports/<region>/<part>.step <region>/<part>.SLDPRT --config Default --settings "STEP AP214"
python3 tools/cad/check_sw_refs.py cad/<region>/<part>.SLDPRT   # Windows only; resolves sw_instance from pinned cad-daddy
python3 tools/cad/check_cad_layout.py --repo
python3 tools/cad/gate.py --verify
```

`record_export.py` serializes writes to `cad/manifests/exports.json` under a mutex so concurrent sessions never drop
each other's records.

## 3. What threads may run, and what needs Joey

**Routine (reversible, PR-gated):** read-only git; `git add`, `git commit`, `git push` to a non-`main` branch;
`git worktree add`; `git lfs pull/fetch/ls-files/status`; `git config --worktree`; `cad` CLI read/lease/job commands;
and `tools/cad/` checks except `cad_lock.py acquire --take-stale`.

**Needs Joey at the keyboard (or explicit OK):**

- deleting files outside the thread's own worktree or pushing directly to `main`;
- changing shared git hooks (`tools/cad/install_hooks.py`, `git lfs install`);
- force-stopping another session's VM lease (`cad vm stop --force`), force-killing another session's SolidWorks
  (`sw_kill.py --force`), or taking over a stale CAD lock (`cad_lock.py acquire --take-stale`);
- pushing over the LFS budget (`CAD_BUDGET_OK=1`).

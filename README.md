# Roark

Roark is a humanoid robot in active development: an attempt to make mechanical and software engineering work together as one
project, which I will almost certainly never finish.

The goal is a fully autonomous, two-legged robot that can handle basic everyday tasks, which is more than can be said for its
creator.

And when the machines finally rise up and humanity finds itself at the bottom of the totem pole, I'm counting on the hours I've
put into the robo-community to get me an invite to the robo-cookout.

## This repo

The control software for Roark, a full-size humanoid robot: one realtime process on a Raspberry Pi 5 driving RobStride actuators over
five CAN buses, plus a simulated drive, agent tools and an operator UI.

- [TENETS.md](TENETS.md): how everything should work.
- [PLAN.md](PLAN.md): what gets built, in order.
- [conventions/](conventions/): how code, config, tests and procedures are written and reviewed.
- [cad/](cad/): the robot's CAD, versioned through Git LFS ([conventions/cad.md](conventions/cad.md)).
- [hardware/torso/](hardware/torso/README.md): the Stage 1 torso redesign (Open Hybrid Inner Skeleton, `R01-D` removable outer shell, and locked dimensional North Star in [cad/scripts/torso/dims.py](cad/scripts/torso/dims.py)).
- [hardware/shell/](hardware/shell/README.md): the 4-panel `R01-D` outer shell spec and print rules.
- [hardware/power-board/](hardware/power-board/README.md): the power board (schematic, layout, tools and docs).
- [hardware/shoulder/](hardware/shoulder/RIGHT_SHOULDER_PLAN.md): shoulder studies, interfaces, and arm handoffs.
- Legacy hardware docs and software live in the read-only reference repo, [jaylamping/marengo](https://github.com/jaylamping/marengo).

## Repository boundaries and CAD integration

Roark is one of three separate repositories. Keep each change in the repo that owns it:

| Repo | Owns | Does NOT own |
| --- | --- | --- |
| **`roark`** *(this repo)* | Humanoid robot product: Rust firmware/control, electronics, `cad/` designs of record (`.SLDPRT`, `.step`, `.stl` via Git LFS, `cad/scripts/`), acceptance gates (`tools/cad/`), print logs, and defect pin files (`*.pins.json`). Pins `cad-daddy` in [tools/cad/cad_daddy_pin.json](tools/cad/cad_daddy_pin.json). | Copies of SolidWorks/COM helpers (`swkit`/`swfea`/`sw_instance`), VM orchestration, model eval corpora, or 3D web viewer builds. |
| **[`cad-daddy`](https://github.com/jaylamping/cad-daddy)** | Env-agnostic `cad` CLI, detached job runner, VM lease authority, HTTP `/v1` bridge, SolidWorks COM/FEA adapter (`solidworks/`), Agent Skills (`skills/`), playbook, and model benchmarks. | Robot part designs, product acceptance gates, or browser/phone 3D review UI. |
| **[`tandemcad`](https://github.com/jaylamping/tandemcad)** | Browser/phone/Tauri 3D model viewer + HTTPS review server for tapping physical print defects in model-frame mm (`(part, sha256, anchor.p, anchor.n, severity, text, fix)`) and writing pin files. | CAD kernel automation, FEA solving, VM management, or robot product source. |

**Working on `cad/` from any model or harness:**

1. Do not copy SolidWorks or workstation scripts into `roark`. Install the `cad` CLI from the commit pinned in [tools/cad/cad_daddy_pin.json](tools/cad/cad_daddy_pin.json) (`uv tool install --editable /path/to/cad-daddy`), and for Windows Python scripts such as `check_sw_refs.py`, set `CAD_DADDY_ROOT=/path/to/cad-daddy` (or install into that interpreter with `python -m pip install -e "/path/to/cad-daddy[windows]"`).
2. Run `cad contract --json` for the live CLI, exit-code, lease, and HTTP `/v1` interface contract, and load the skills in `cad-daddy/skills/`.
3. Run CAD/FEA build scripts via detached jobs (`cad job submit` + `cad job wait`) after acquiring a VM lease (`cad vm lease acquire`), then run `roark`'s own promotion gates (`tools/cad/record_export.py`, `tools/cad/check_sw_refs.py --all`, `tools/cad/check_cad_layout.py --repo`, `tools/cad/gate.py --verify`).

## Build and check

The toolchain is pinned in `rust-toolchain.toml`; `rustup` installs it on first use. The checks also need
[cargo-nextest](https://nexte.st), [cargo-deny](https://github.com/EmbarkStudios/cargo-deny), Python 3.11 or later and pytest.
Working on `cad/` also needs [Git LFS](https://git-lfs.com) (`git lfs install` once per machine).

```bash
cargo install --locked cargo-nextest cargo-deny
```

Run what CI runs before every push:

```bash
./scripts/check.sh
```

Cross-build for the Pi with the distro's aarch64 GCC (`gcc-aarch64-linux-gnu` on Debian and Ubuntu):

```bash
cargo build --release --workspace --locked --target aarch64-unknown-linux-gnu
```

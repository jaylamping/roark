# Upper-body MuJoCo simulation tools

Generates a stationary Stage 1 upper-body MuJoCo MJCF (bench pedestal, torso, North Star R01-D shell, and dual 5-DoF arms) directly from the repo's exported CAD STLs (`cad/exports/`), locked datums (`cad/scripts/torso/dims.py`, `cad/scripts/robot/arm_manifest.py`), and left-arm limits (`config/skeleton.yaml`, with shoulder roll clamped to the printed `-11°..+110°` hard stop in `hardware/shoulder/SOFTWARE_HANDOFF.md`). Generated meshes and XML write to gitignored `target/sim/` by default so binary STLs are never duplicated in git.

These tools are standalone MuJoCo visualization and offline physics utilities; they do not open CAN sockets or replace `sim-drive` (see `conventions/architecture.md`).

## 1. Generate MJCF and run mass / proxy self-collision audit

```bash
uv run --with mujoco --with numpy python3 tools/sim/build_mjcf.py --tabletop --audit
```

Computes per-link mass, COM, and 3×3 inertia tensors from 100% solid STL volumes (PET-GF15 `1430 kg/m³`, Al 6061 `2700 kg/m³`) plus measured RobStride actuator and `6808-2RS` bearing masses placed at their exact `arm_manifest.py` transforms (excludes print infill factor, fasteners, harnesses, and torso electronics). Runs outstretched horizontal gravity-torque checks and a 2,000-pose capsule/box proxy self-collision sweep. Right-arm joint ranges mirror the left arm as a simulation symmetry assumption (`config/skeleton.yaml` leaves right-arm `hard_rad` null until commissioned).

## 2. Interactive 3D viewer

On macOS:

```bash
uv run --with mujoco mjpython -m mujoco.viewer --mjcf=target/sim/upper_body.xml
```

On Linux:

```bash
uv run --with mujoco python3 -m mujoco.viewer --mjcf=target/sim/upper_body.xml
```

## 3. Tabletop reach sandbox (offline demo)

Ground-truth 3D object targets + damped least-squares Jacobian IK + 2-waypoint minimum-jerk MuJoCo rollout:

```bash
uv run --with mujoco --with numpy --with pillow python3 tools/sim/vision_sandbox.py --no-vlm
```

With an OpenAI-compatible VLM endpoint (pass credentials explicitly via `--api-key` or `VLM_API_KEY`):

```bash
VLM_API_KEY=... uv run --with mujoco --with numpy --with pillow python3 tools/sim/vision_sandbox.py \
  --vlm-url http://127.0.0.1:6002/v1/chat/completions --model Qwen4-35B-A3B-oQ4e-mtp
```

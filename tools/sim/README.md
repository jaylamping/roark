# Upper-body MuJoCo simulation tools

Generates a stationary Stage 1 upper-body MuJoCo MJCF (bench pedestal, torso, North Star R01-D shell, and dual 5-DoF arms) directly from the repo's exported CAD STLs (`cad/exports/`) and locked datums (`cad/scripts/torso/dims.py`, `cad/scripts/robot/arm_manifest.py`). Generated meshes and XML write to `target/sim/` by default so binary STLs are never duplicated in git.

## 1. Generate MJCF and run CAD mass / self-collision audit

```bash
uv run --with mujoco --with numpy python3 tools/sim/build_mjcf.py --tabletop --audit
```

Computes exact per-link mass, COM, and 3×3 inertia tensors from the closed binary STLs (PET-GF15 `1430 kg/m³`, Al 6061 `2700 kg/m³`) plus measured RobStride actuator and `6808-2RS` bearing masses, then checks outstretched horizontal gravity torques and runs a 2,000-pose random workspace self-collision audit.

## 2. Interactive 3D viewer

On macOS:

```bash
uv run --with mujoco mjpython -m mujoco.viewer --mjcf=target/sim/upper_body.xml
```

On Linux:

```bash
uv run --with mujoco python3 -m mujoco.viewer --mjcf=target/sim/upper_body.xml
```

## 3. Tabletop vision-to-arm closed-loop sandbox

With a local OpenAI-compatible VLM server (defaults to `http://127.0.0.1:6002/v1/chat/completions`):

```bash
uv run --with mujoco --with numpy --with pillow python3 tools/sim/vision_sandbox.py
```

Without a VLM (ground-truth 3D object targets + Jacobian IK + MuJoCo rollout):

```bash
uv run --with mujoco --with numpy --with pillow python3 tools/sim/vision_sandbox.py --no-vlm
```

## 4. RobStride `vcan` bridge (Linux)

Steps the MuJoCo upper-body plant from RobStride extended-ID CAN MIT frames on Linux `vcan` interfaces (refuses non-`vcan` devices):

```bash
# Loopback codec + MuJoCo coupling self-test (works on macOS and Linux)
uv run --with mujoco --with numpy python3 tools/sim/mujoco_vcan_bridge.py --self-test

# Live vcan bridge (Linux only, after `ip link add dev can1 type vcan && ip link set can1 up`)
uv run --with mujoco --with numpy python3 tools/sim/mujoco_vcan_bridge.py --bus can1
```

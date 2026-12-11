# Open-weights VLA, motion-translator, and router benchmarks (2026-12-10)

Benchmarked open-weights Vision-Language-Action (VLA) models, live-camera inference, closed-loop MuJoCo simulation rollouts, and natural-language pointing/routing harnesses on the dev MacBook Pro (Apple Silicon MPS/MLX, 128 GB unified memory) and the Jetson Orin Nano 8 GB Super (`MAXN_SUPER` + `jetson_clocks`, JetPack 6.2.2 / CUDA 12.6).

These are standalone benchmark and sandbox measurements. They do not change the robot's runtime architecture or control seams ([architecture.md](../../../../conventions/architecture.md)). In particular, the simulation rollouts in §§3–4 sent joint targets straight to MJCF actuators with local IK/clamping, whereas on the robot the Pi's `control` process owns joint targets, safety limits, and gravity compensation.

## Environments

- **MacBook Pro (MPS / MLX):** PyTorch `2.15.0` (MPS), LeRobot `0.7.1`, MuJoCo `4.1.0`, local `oMLX` server, `mlx-vlm`, `laya-mlx`, 128 GB unified memory. PyTorch MPS VLA runs used `float32` because PyTorch 2.15 MPS raised an `MPSNDArrayMatrixMultiplication` mixed-dtype assertion when `bfloat16`/`float16` mixed with LeRobot's internal `float32` flow-matching layers.
- **Jetson Orin Nano 8 GB Super (CUDA / TensorRT):** JetPack 6.2.2 (`R36.5.0`), CUDA `12.6.68`, TensorRT `10.3.0`, PyTorch `2.11.0`, LeRobot `0.4.4` (with `transformers@fix/lerobot_openpi` overlay required by `Ash-DROID`'s `PI05` architecture), `MAXN_SUPER` (`nvpmodel -m 2`) + `jetson_clocks` (GPU 1020 MHz, EMC 3199 MHz, CPU 1728 MHz).

## 1. Cross-machine VLA leaderboard

All runs used 224×224 RGB camera inputs, 2–3 warmup calls, synchronized device timing (`torch.mps.synchronize()` / `torch.cuda.synchronize()`), and 8–30 timed iterations. Note that MacBook Pro rows ran LeRobot `0.7.1` (FP32 MPS) while Jetson rows ran LeRobot `0.4.4` (BF16/FP16 CUDA) or standalone TensorRT `10.3.0`. `—` marks metrics not captured in that run.

| Model (Hugging Face repo) | Params | Precision / Backend | Hardware | Cameras | Denoise Steps | Prompt Len | Output Chunk | Mean Latency | p95 Latency | Chunk Rate | Action Throughput | Peak GPU Mem |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | TensorRT 10.3 `--stronglyTyped` FP16 + CUDA Graph | Jetson Orin Nano | 1 | 5 | 32 | `(15, 8)` | **123.8 ms** | **125.8 ms** | **8.08 Hz** | 121.2 steps/s | — |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | TensorRT 10.3 `--stronglyTyped` FP16 + CUDA Graph | Jetson Orin Nano | 1 | 10 | 32 | `(15, 8)` | **142.5 ms** | **144.3 ms** | **7.02 Hz** | 105.3 steps/s | — |
| `nvidia/GR00T-N1.7-3B` | 3.14B | FP32 eager (MPS) | MacBook Pro | 1 | 4 (default) | chat | `(40, 10)` | 173.7 ms | 176.5 ms | 5.76 Hz | 230.3 steps/s | 11.98 GiB |
| `lerobot/smolvla_base` | 450M | FP32 eager (MPS) | MacBook Pro | 3 | 10 (default) | 48 | `(50, 6)` | 181.1 ms | 191.7 ms | 5.52 Hz | 276.1 steps/s | 2.38 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | FP16 CUDA Graph + SDPA | Jetson Orin Nano | 1 | 5 | 32 | `(15, 8)` | 187.0 ms | 187.1 ms | 5.35 Hz | 80.2 steps/s | 2.85 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | FP16 CUDA Graph + SDPA | Jetson Orin Nano | 1 | 10 | 32 | `(15, 8)` | 209.1 ms | 209.2 ms | 4.78 Hz | 71.7 steps/s | 2.84 GiB |
| `nvidia/GR00T-N1.7-3B` | 3.14B | FP32 eager (MPS) | MacBook Pro | 3 | 4 (default) | chat | `(40, 10)` | 210.2 ms | 210.8 ms | 4.76 Hz | 190.3 steps/s | 13.03 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | FP16 CUDA Graph + live `/dev/video0` E2E | Jetson Orin Nano | 1 (USB) | 10 | 32 | `(15, 8)` | 218.0 ms | 218.9 ms | 4.59 Hz | 68.8 steps/s | 2.84 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | FP32 eager (MPS) | MacBook Pro | 3 | 5 | 200 | `(15, 8)` | 259.4 ms | — | 3.86 Hz | 57.8 steps/s | 6.87 GiB |
| `lerobot/xvla-base` | 0.88B | FP32 eager (MPS) | MacBook Pro | 3 | 10 (default) | 50 | `(30, 20)` | 263.5 ms | 266.0 ms | 3.79 Hz | 113.9 steps/s | 4.20 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | FP32 eager (MPS) | MacBook Pro | 3 | 10 | 200 | `(15, 8)` | 288.8 ms | 289.4 ms | 3.46 Hz | 51.9 steps/s | 6.87 GiB |
| `lerobot/pi05_base` | 4.14B | FP32 eager (MPS) | MacBook Pro | 3 | 5 | 200 | `(50, 32)` | 463.7 ms | — | 2.16 Hz | 107.8 steps/s | 16.24 GiB |
| `lerobot/pi05_base` | 4.14B | FP32 eager (MPS) | MacBook Pro | 3 | 10 | 200 | `(50, 32)` | 543.4 ms | 550.5 ms | 1.84 Hz | 92.0 steps/s | 16.24 GiB |
| `MultiverseComputingCAI/Ash-DROID` | 1.51B | BF16 eager (CUDA) | Jetson Orin Nano | 3 | 10 | 200 | `(15, 8)` | 883.8 ms | 886.3 ms | 1.13 Hz | 17.0 steps/s | 2.93 GiB |
| `lerobot/smolvla_base` | 450M | BF16 eager (CUDA) | Jetson Orin Nano | 3 | 10 | 48 | `(50, 6)` | 947.0 ms | — | 1.06 Hz | 52.8 steps/s | 0.97 GiB |
| `lerobot/wall-oss-0.5` | 4.16B | FP32 eager (MPS) | MacBook Pro | 2 | default (model internal) | chat | `(32, 26)` | 2,224.8 ms | 2,332.7 ms | 0.45 Hz | 14.4 steps/s | 19.40 GiB |

*TensorRT rows above did not record peak allocator GPU memory separately; compiled engine size on disk totaled `2.65 GB` across 5 engines with `3.18 GiB` OS `MemAvailable` remaining on the 8 GB Jetson.*

## 2. Jetson Orin Nano `Ash-DROID` optimization breakdown

Each row states its exact configuration on `MultiverseComputingCAI/Ash-DROID` (1.507B params, `2.81 GiB` / `3.01 GB` BF16 checkpoint payload) on the 8 GB Jetson Orin Nano Super with `jetson_clocks` active:

| Configuration | Cameras | Steps | Prompt Len | Mean Latency | p95 Latency | Chunk Rate | Finite | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stock LeRobot BF16 eager | 3 (2 + 1 empty) | 10 | 200 | 883.8 ms | 886.3 ms | 1.13 Hz | yes | `2.93 GiB` peak GPU RAM |
| Stock LeRobot BF16 eager | 3 (2 + 1 empty) | 5 | 200 | 703.2 ms | 704.1 ms | 1.42 Hz | yes | `2.93 GiB` peak GPU RAM |
| FP16 eager, drop unused `empty_camera_0` | 2 | 10 | 200 | 726.0 ms | 727.0 ms | 1.38 Hz | yes | `-158 ms` combined (`BF16→FP16` + drop empty cam) |
| FP16 eager, bypass `modeling_pi05.py:811` forced `eager` → SDPA | 2 | 10 | 200 | 694.0 ms | 694.8 ms | 1.44 Hz | yes | `-32 ms` vs FP16 eager 2-cam |
| FP16 eager + SDPA | 1 | 10 | 200 | 543.3 ms | 544.4 ms | 1.84 Hz | yes | Single-camera baseline |
| FP16 eager + SDPA | 1 | 5 | 200 | 386.0 ms | 386.7 ms | 2.59 Hz | yes | — |
| Full end-to-end `torch.cuda.CUDAGraph()` + SDPA | 2 | 10 / 5 | 200 | 404.2 / 376.4 ms | 405.3 / 377.4 ms | 2.47 / 2.66 Hz | yes | Bit-exact (`diff = 0.00e+00`) |
| Full end-to-end `torch.cuda.CUDAGraph()` + SDPA | 1 | 10 / 5 | 200 | 261.0 / 237.1 ms | 261.2 / 237.2 ms | 3.83 / 4.22 Hz | yes | Denoising: `34.0 → 5.6 ms/step` (6.1×) |
| CUDA Graph + zero-loss prompt trim (`tok=200 → 32`) | 2 | 10 / 5 | 32 | 341.8 / 315.3 ms | 342.9 / 316.0 ms | 2.93 / 3.17 Hz | yes | Drops 168 masked pad tokens |
| CUDA Graph + zero-loss prompt trim (`tok=200 → 32`) | 1 | 10 / 5 | 32 | 209.1 / 187.0 ms | 209.2 / 187.1 ms | 4.78 / 5.35 Hz | yes | `2.84 / 2.85 GiB` peak GPU RAM |
| Live `/dev/video0` (640×480 MJPG) → CUDA Graph E2E | 1 (USB) | 10 | 32 | 218.0 ms | 218.9 ms | 4.59 Hz | yes | `4.2 ms` capture/resize + `213.9 ms` H2D/GPU/D2H |
| **Full TensorRT 10.3 `--stronglyTyped` FP16 + CUDA Graph** | **1** | **10 / 5** | **32** | **142.5 / 123.8 ms** | **144.3 / 125.8 ms** | **7.02 / 8.08 Hz** | yes | 5 engines (`2.65 GB`), `3.05 s` load, `3.18 GiB` `MemAvailable`, `0.38%` rel-L2 vs PyTorch |
| TensorRT 10.3 `--fp16` (unconstrained) + CUDA Graph | 1 | 10 / 5 | 32 | 128.2 / 109.7 ms | 128.7 / 110.1 ms | 7.80 / 9.12 Hz | yes | FP16 RMSNorm overflow in layers 10–17 (`38.9%` rel-L2 drift) |
| Unfused PyTorch W8A8 INT8 (`torch._int_mm`, 283 layers) + CUDA Graph | 1 | 10 | 32 | 427.7 ms | 427.8 ms | 2.34 Hz | **no** | `1.65 GiB` GPU RAM; unfused quant/dequant doubled latency and overflowed FP16 |

## 3. Closed-loop MuJoCo + `GR00T-N1.7-3B` rollout (MacBook Pro MPS)

Closed-loop timing driving a generated 10-DoF dual-arm upper-body tabletop scene (`target/sim/upper_body_tabletop.xml`) for `3.0 s` of simulated time (`20 Hz` control = `60` control steps, `dt = 0.002 s` physics, `8`-step receding-horizon chunks = `ceil(60/8) = 8` VLA queries with the final chunk truncated to 4 steps; zero-shot pretrained weights clamped to MJCF joint limits). Note: the 3-camera row used uncommitted local extensions to `tools/sim/build_mjcf.py` adding `left_wrist_cam` and `right_wrist_cam` alongside `ego_cam`, and the 1-camera wall time (`2.133 s`) includes `~366 ms` of offscreen 4-frame hero-camera filmstrip rendering disabled in the 3-camera run.

| Cameras | Sim Time | Wall Time | Real-Time Factor | Render / Query | Preprocess | VLA Inference (mean / p95) | Physics / Ctrl Step | Peak MPS Mem | Hard Limits / Finite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (`ego_cam`) | `3.0 s` | `2.133 s` | **1.41×** | `38.5 ms` | `2.9 ms` | 177.7 / 180.0 ms | `0.24 ms` | `13.30 GiB` | pass / pass |
| 3 (`ego_cam`, `left_wrist_cam`, `right_wrist_cam`) | `3.0 s` | `2.698 s` | **1.11×** | `115.4 ms` | `4.3 ms` | 215.4 / 216.1 ms | `0.23 ms` | `13.71 GiB` | pass / pass |

## 4. Natural-language motion-translator & intent-router benchmarks (MacBook Pro)

These runs used uncommitted scratch harnesses (`head_cam` + living-room MuJoCo scene with a TV, floor lamp, potted plant, and red mug) and local `oMLX` / `mlx-vlm` / `laya-mlx` models. Harness names below are benchmark labels, not robot runtime components. Model IDs without an `org/` prefix (`Qwen4-35B-A3B-oQ4e-mtp`, `Qwen4-35B-A3B-oQ6e-mtp`, `Inkling-2-Mini-oQ4e-mtp`) are local `oMLX` server identifiers.

### 4a. Full 10-command motion-translator suite

10 commands (4 visual room-pointing + 6 body poses/gestures) using `336×252` JPEG inputs, REP-103 3D unprojection, and 5-DoF MuJoCo Jacobian IK with gravity compensation. `Collision-Free` is counted over schema-valid runs (`n / valid`).

| Harness & Model | Backend | Schema Valid | Collision-Free (of valid) | Mean Latency | Pointing Hits | Mean Aim Err to GT |
| --- | --- | --- | --- | --- | --- | --- |
| Split text-planner + pointing prompt (`Qwen4-35B-A3B-oQ4e-mtp`) | local `oMLX` | 100% (10/10) | 100% (10/10) | 772 ms | 4/4 | **2.38°** (TV `0.5°` / `5.1 cm`) |
| Split text-planner + pointing prompt (`Qwen4-35B-A3B-oQ6e-mtp`) | local `oMLX` | 100% (10/10) | 100% (10/10) | **770 ms** warm | 4/4 | 2.68° (TV `0.3°` / `4.6 cm`) |
| Single-prompt vision every turn (`Qwen4-35B-A3B-oQ4e-mtp`) | local `oMLX` | 100% (10/10) | 100% (10/10) | 1,179 ms | 4/4 | 4.52° |
| Single-prompt vision (`mlx-community/gemma-4-e4b-it-4bit`) | `mlx-vlm` | 90% (9/10) | 100% (9/9) | 1,796 ms | 0/4 *(emitted `reach_direction`)* | — |
| Single-prompt vision (`Inkling-2-Mini-oQ4e-mtp`) | local `oMLX` | 70% (7/10) | 100% (7/7) | 5,484 ms | 4/4 | 8.90° |

### 4b. Dedicated visual-pointing prompt (`336×252` JPEG, 4 room objects)

Uses a short pointing-only prompt (`Locate "<object>" -> {"pixel":[x,y]}`), separate from the multi-primitive prompt in §4a (which is why `gemma-4-e4b-it-4bit` grounded all 4 objects here despite `0/4` in §4a).

| Model | Footprint | Mean Latency | TV 3D Err | Red Mug 3D Err | Floor Lamp 3D Err | Potted Plant 3D Err | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mlx-community/Qwen3-VL-4B-Instruct-4bit` | 2.5 GB | **170 ms** (`5.9 Hz`) | `8.7 cm` | `5.1 cm` | `60.2 cm` (pole) | `17.6 cm` | Fastest standalone pointing model |
| `mlx-community/gemma-4-e4b-it-4bit` | 4.7 GB | 283 ms (`3.5 Hz`) | `17.9 cm` | `17.3 cm` | **6.2 cm** (shade) | `24.5 cm` | — |
| `Qwen4-35B-A3B-oQ4e-mtp` (pointing step) | ~20 GB | ~350 ms | **5.1 cm** | **4.8 cm** | `17.4 cm` | **15.4 cm** | Lowest mean 3D error (`10.7 cm`) |
| `mlx-community/MolmoPoint-8B-4bit` | 7.2 GB | 1,008 ms (`1.0 Hz`) | — | — | — | — | Emits custom `<POINT_i>` ViT patch tokens |

On the 3 room-scale targets (`1.8–2.2 m` away: TV, floor lamp, potted plant), monocular ray-only pointing assuming a fixed `2.0 m` depth differed from full RGB-D pointing by `0.81°`, `0.14°`, and `0.54°` max joint angle respectively.

### 4c. Lightweight intent-router benchmark (14 robot commands, zero-shot)

| Model | Params | Median Latency | Schema Valid | 4-Way Route Acc | Arm Acc | `needs_camera` Acc |
| --- | --- | --- | --- | --- | --- | --- |
| `aac6fef/laya-mlx` (`laya-mlx`) | 421M | **14.6 ms** | **100%** (discriminative) | 42.9% (6/14) | 71.4% (10/14) | 28.6% (4/14) |
| `LiquidAI/LFM2.5-350M-MLX-8bit` | 350M | 70.6 ms | 85.7% (12/14) | 50.0% (7/14) | 35.7% (5/14) | 57.1% (8/14) |

Zero-shot 350M–421M routers were fast (`14.6–70.6 ms`) but underperformed on 4-way robotics intent classification without task-specific fine-tuning.

## 5. Observations scoped to these runs

- **Memory loading on 8 GB Jetson unified RAM:** Loading `Ash-DROID` (`2.81 GiB` BF16) with `safetensors.torch.load_file` failed with `NvMapMemAllocInternalTagged error 12` (ENOMEM) because CPU allocation + OS page cache + NvMap GPU allocation exceeded `7.4 GiB` simultaneously. Constructing the network inside `torch.device("meta")`, streaming one tensor at a time with `safe_open`, and calling `os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)` every 40 tensors loaded cleanly in `9.6 s` at `2.81 GiB` GPU memory.
- **CUDA Graph capture on `Ash-DROID`:** Two obstacles prevented capture in stock code: (1) `modeling_pi05.py:811` forced `paligemma.language_model._attn_implementation = "eager"`, and (2) `ash_model.py` created a CPU list tensor for the 15-step suffix attention mask inside every denoising step. Pre-allocating the static prefix/suffix masks and timestep schedule on CUDA enabled full end-to-end graph capture with `0.00e+00` numerical diff vs eager FP16, and `p95 - mean` latency spread of `0.1–0.2 ms` on 1-camera rows (`0.7–1.1 ms` on 2-camera rows).
- **TensorRT 10.3 compilation & parity on 8 GB Jetson:** Exporting `Ash-DROID` on the 128 GB dev host and compiling on-device with `trtexec` split the 18-layer PaliGemma prefix into three engines (`prefix_p1`: layers `0–8`, `prefix_p2a`: `9–12`, `prefix_p2b`: `13–17`) alongside `siglip` (`16.44 ms` standalone) and `expert_step` (`3.65 ms/step` standalone) to stay within the 8 GB Nano's contiguous NvMap allocation limit during build. Unconstrained `--fp16` downcast Gemma RMSNorm `Pow`/`ReduceMean` ops to FP16 and drifted in layers `10–17` (`38.9%` relative L2 error on 10-step actions); `--stronglyTyped` preserved FP32 RMSNorm/Softmax while keeping all GEMMs/attention in FP16, reducing 10-step action parity to `mean_abs_diff = 0.00131` (`0.38%` relative L2) at `142.5 ms` (`7.02 Hz`) / `123.8 ms` (`8.08 Hz`), `3.05 s` load time, and `3.18 GiB` OS `MemAvailable`.
- **Gated tokenizer workarounds:** `nvidia/GR00T-N1.7-3B` weights are ungated, while its default processor references gated `nvidia/Cosmos-Reason2-2B`; pointing `Qwen3VLProcessor` at ungated `Qwen/Qwen3-VL-2B-Instruct` loaded the matching tokenizer and image processor. `lerobot/pi05_base` weights are ungated while its PaliGemma tokenizer is gated; synthetic valid token IDs (`BOS=2`, 15 prompt tokens, `PAD=0`) were used for latency timing.
- **MPS compatibility note:** `Dexmal/DM05` (5.16B params, `26.73 GiB` loaded on MPS) internally casts activations to `bfloat16` during forward execution and failed on PyTorch 2.15 Metal MPS with the same `MPSNDArrayMatrixMultiplication` mixed-dtype assertion; it was not timed on CUDA in this run.
- **Not measured here:** Task success rate / closed-loop manipulation accuracy on physical hardware, RTX 5080 TensorRT latency, and sustained multi-minute thermal soak during continuous VLA inference.

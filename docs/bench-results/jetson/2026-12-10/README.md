# Jetson Orin Nano 8 GB Super baseline benchmarks (2026-12-10)

Measured on `robot-jetson` ([jetson-setup-log.md](../../../jetson-setup-log.md)) on 2026-12-09 to 2026-12-10.

## Environment

- **Board:** Jetson Orin Nano 8 GB Dev Kit (`p3768-0000` + `p3767-0005`), stock active cooler, DC barrel supply
- **OS / SDK:** JetPack 6.2.2 (`R36.5.0`, kernel `5.15.185-tegra`), CUDA `12.6.68`, TensorRT `10.3.0.30`, Ollama `0.40.21`
- **Power mode:** `MAXN_SUPER` (`nvpmodel -m 2`). Runs marked **locked** had `sudo jetson_clocks` active (GPU 1020 MHz, EMC 3199 MHz, CPU 1728 MHz); runs marked **DVFS** did not.
- **Swap:** Default JetPack zram enabled (3.7 GiB). Each LLM/MoE run unloaded the prior model (`keep_alive: 0`) so only one model was resident (100% GPU).
- **Ollama overrides (tuned runs):** `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`.

## 1. Compute, memory bandwidth & TensorRT vision

Each row states the exact configuration tested; rows with different precision or CUDA Graph flags are separate configurations, not clock-only deltas.

| Workload | Configuration | Clocks | Result | Notes |
|---|---|---|---|---|
| CUDA D2D `cudaMemcpy` (256 MiB × 20, read + write counted) | FP/raw bytes | DVFS | **54.2 GB/s** | `2 * 256 MiB * 20 / elapsed` |
| CUDA D2D `cudaMemcpy` (256 MiB × 20, read + write counted) | FP/raw bytes | Locked | **78.4 GB/s** | +45% over DVFS (EMC 3199 MHz) |
| cuBLAS GEMM (4096×4096, 20 iters, 3 warmup) | FP16 inputs, **FP32 acc**, TensorOp | DVFS | **7.29 TFLOPS** (18.9 ms/iter) | `CUBLAS_COMPUTE_32F` |
| cuBLAS GEMM (4096×4096, 30 iters, 5 warmup) | FP16 inputs, **FP16 acc**, TensorOp | Locked | **15.36 TFLOPS** (8.9 ms/iter) | `CUBLAS_COMPUTE_16F` |
| TensorRT ResNet-50 v2 (`data:1x3x224x224`, `--warmUp=1000 --duration=5 --noDataTransfers`) | **FP16** | DVFS | **2.44 ms** mean (**409 FPS**), p99 2.45 ms | `resnet50-v2-7.onnx` |
| TensorRT ResNet-50 v2 (`data:1x3x224x224`, `--warmUp=1000 --duration=5 --noDataTransfers`) | **INT8 + FP16 + `--useCudaGraph`** | Locked | **1.227 ms** mean (**815 FPS**), p99 1.231 ms | `resnet50-v2-7.onnx`, GPU compute time only |
| TensorRT YOLOv8n (`images:1x3x640x640`, `--warmUp=1000 --duration=5 --noDataTransfers`) | **FP16 + `--useCudaGraph`** | Locked | **3.400 ms** mean (**293.9 FPS**), p99 3.408 ms | `yolov8n.onnx` (8.7 MB engine), GPU compute only |
| Live webcam YOLOv8n pipeline (`/dev/video0`, 640×480, 60 frames, Python + OpenCV + TensorRT) | **FP16** (CPU preprocess + TRT + CPU NMS) | Locked | **13.09 ms** mean (**76.4 FPS** ceiling), p99 13.21 ms | Pre 5.20 ms · TRT (H2D+GPU+D2H) 5.49 ms · NMS 2.40 ms |
| Depth Anything V2 Metric Indoor Small (518×518 ViT-S, PyTorch 2.11, 25 frames) | **FP16** (uncompiled) | Locked | **163.39 ms** GPU (**6.1 FPS**), **182.76 ms** E2E (**5.5 FPS**) | 99.1 MB GPU alloc; metric depth in meters |
| TensorRT Depth Anything V2 Metric Indoor Small (`518×518`, `--warmUp=1000 --duration=5 --noDataTransfers`) | **FP16 + `--useCudaGraph`** | Locked | **17.27 ms** GPU (**57.9 FPS**), p99 17.65 ms | 51 MB engine (`depth_v2_small_fp16.engine`); **9.5×** GPU speedup over PyTorch |
| Live TensorRT Depth Anything V2 Metric Indoor Small (640×480 E2E, 30 frames, CPU resize/norm + TRT) | **FP16** | Locked | **28.29 ms** mean (**35.4 FPS**), p99 28.76 ms | Ran concurrently with `Florence-2-Large` in unified RAM |
| NVMe sequential read (`dd if=/dev/nvme0n1 bs=4M count=256 iflag=direct`) | Temporary 256 GB Phison E12 | Locked | **1.6 GB/s** | 2280 Gen3 ×4 slot |
| `tegrastats` idle / post-load snapshot | Stock cooler | DVFS → Locked | 4.6 W idle (`46.9 °C` GPU) → `52.8 °C` GPU / `50.5 °C` CPU | Snapshot after the locked benchmark script |

## 2. Ollama LLM, MoE & live webcam VLM (locked clocks)

All runs below used `jetson_clocks`, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`, context `4096`, `temperature: 0.1`, one warmup call before timing, and 100% GPU offload verified via `ollama ps`.

- **Short command prompt (`num_predict=32`):** `'Return JSON only: {"action":"reach","target":[0.4,0.2,0.8]} for picking up a red mug on a table.'` (dense Qwen runs used `"picking up a cup."`)
- **Long generation prompt (`num_predict=128`):** `"In 4 concise bullet points, explain how a humanoid robot coordinates a 250 Hz motor controller with a 20 Hz vision-language-action model."`
- **VLM input:** Single 640×480 JPEG frame captured from `/dev/video0` (Logitech CrystalCam) with `ffmpeg`; prompt `"List objects in 8 words."` (`num_predict=32`).

| Model (exact Ollama tag) | Digest | Arch (Total / Active) | Unified RAM (`ollama ps`) | Short Cmd TTFT | Short Cmd Wall (32 tok) | Decode (tok/s) | Prompt Eval (tok/s, 128-tok run) |
|---|---|---|---|---|---|---|---|
| `granite3.1-moe:1b` | `3269ce3e31ea` | MoE (1.3B / 400M) | 1.6 GB | **42.4 ms** | **316.9 ms** | **109.8** (short) / **109.1** (long) | 2,129.2 |
| `hf.co/allenai/OLMoE-1B-7B-0125-Instruct-GGUF:Q4_K_M` | `15c5f348f7c6` | MoE (6.9B / 1.3B) | 4.5 GB | 191.9 ms (short) / 112.9 ms (long) | 684.2 ms | **65.1** (short) / **63.9** (long) | 384.2 |
| `granite3.1-moe:3b` | `b43d80d7fca7` | MoE (3.3B / 800M) | 2.2 GB | 83.9 ms | 585.0 ms | **60.0** (short) / **59.2** (long) | 993.6 |
| `qwen2.5:1.5b` | `65ec06548149` | Dense (1.5B) | 1.3 GB | 49.6 ms | 679.1 ms | 46.1 | — |
| `qwen2.5:3b` | `357c53fb659c` | Dense (3.0B) | 2.2 GB | 85.4 ms | 1,124.5 ms | 27.9 | 789.6 (DVFS 114-tok run) |
| `moondream:latest` (VLM) | `55fc3abd3867` | Vision + LM | 1.7 GB | **260.0 ms** (incl. vision encode) | **373.3 ms** (2.68 Hz) | 26.8 | — |
| `qwen2.5vl:3b` (VLM) | `fb90415cde1e` | Vision + LM (3B) | 2.7 GB | **101–113 ms** (incl. vision encode) | 1,511 ms (2D bbox JSON) | 26.5 | — |

## 3. Local PyTorch vision grounding & edge VLA (`Florence-2`, `SmolVLA`, locked clocks)

Measured in `~/venvs/vision` (`PyTorch 2.11.0`, CUDA `12.6`, uncompiled) on 640×480 `/dev/video0` frames.

| Model & Task | GPU RAM | Latency (Mean / p99) | Rate | Notes |
|---|---|---|---|---|
| `microsoft/Florence-2-large` (0.77B, FP16) · `<CAPTION_TO_PHRASE_GROUNDING>` | 1.55 GB | **1,045.9 ms** | **0.96 Hz** | Grounded llama, stool, 3D printer into distinct boxes |
| `microsoft/Florence-2-large` (0.77B, FP16) · `<OD>` (5-run warm) | 1.55 GB | **2,075.6 ms** (min 2,073.6 ms) | **0.48 Hz** | 12 detections (`door handle`, `fire alarm`, 5× `hinge`, outlet, `toy`, `vent`, `television`) |
| `microsoft/Florence-2-large` (0.77B, FP16) · `<MORE_DETAILED_CAPTION>` | 1.55 GB | 2,941.6 ms | 0.34 Hz | Single warm run |
| `microsoft/Florence-2-base` (0.23B, FP16) · `<OD>` (5-run warm) | **474.5 MB** | **445.0 ms** (min 444.2 ms) | **2.25 Hz** | **4.7× faster** than Large on `<OD>` |
| `microsoft/Florence-2-base` (0.23B, FP16) · `<CAPTION_TO_PHRASE_GROUNDING>` (5-run warm) | **474.5 MB** | **524.5 ms** | **1.91 Hz** | **2.0× faster** than Large |
| `lerobot/smolvla_base` (`SmolVLA` 450M, BF16 autocast, 15-run warm) | **0.97 GB peak** | **947.00 ms** / **948.30 ms** | **1.06 Hz** (50-step chunks = 52.8 steps/s) | 3× `256×256` camera inputs + 6-DoF state → `(1, 50, 6)` continuous actions |

## 4. Off-board LAN round-trip from Jetson `/dev/video0` (5-frame loops)

Live 640×480 frames captured and JPEG-encoded on `robot-jetson` (`2.7–3.2 ms`, `~22 KB` at quality 75), sent over home Wi-Fi to an off-board host, returning a 32-token JSON response.

| Compute Host | Server & Model | Wi-Fi RTT (4-pkt ICMP) | Mean E2E TTFT | Mean E2E Total (32 tok) | Mean Decode | Notes |
|---|---|---|---|---|---|---|
| `joey-pc` (RTX 5080, 16 GB) | Ollama `0.18.2`, `qwen2.5vl:3b` (100% GPU) | 2 ms avg (2–4 ms) | 319.4 ms | **434.9 ms (2.30 Hz)** | **283.1 tok/s** | `qwen2.5vl:7b` spilled 20% to CPU (40 tok/s, 1,370 ms E2E) due to ~4.7 GB desktop VRAM use |
| MacBook Pro (128 GB, other room) | `oMLX 0.8.5`, `Qwen4-35B-A3B-oQ4e-mtp` (35B / 3B active + MTP) | 7.6 ms avg (6.6–9.8 ms) | **249.7 ms** | **450.6 ms (2.22 Hz)** | **161.7 tok/s** | Peak 164.7 tok/s across 5 frames |
| MacBook Pro (128 GB, other room) | `oMLX 0.8.5`, `Inkling-2-Mini-oQ4e-mtp` (26.4B / 3.4B 3× looped + MTP) | 7.6 ms avg (6.6–9.8 ms) | 288.4 ms | 602.3 ms (1.66 Hz) | 103.2 tok/s | Emits thinking tokens first; peak 112.5 tok/s |
| MacBook Pro (128 GB, local frame) | `mlx-vlm 0.8.4`, `VisualInference/Molmo3-8B-MLX-4bit` (8B dense, 6.5 GB) | local | — | **619.0 ms (1.62 Hz)** (5-run warm `"Point to the dog."`) | **58.1–66.2 tok/s** (prompt **2,149 tok/s**) | Emits Molmo3 `<\|POINT_PATCH\|>`/`<\|POINT_LOC\|>` tokens (needs Molmo3 coord decoder for numeric x/y) |

## 5. Observations scoped to these runs

- **MoE vs. dense decode on this board:** `OLMoE-1B-7B` (`Q4_K_M`, 6.9B total / 1.3B active, 4.5 GB RAM) decoded 2.3× faster than dense `qwen2.5:3b` (65.1 vs. 27.9 tok/s) while staying 100% in unified RAM. Prompt eval was slower than dense `qwen2.5:3b` (384 vs. 790 tok/s), and output quality was not systematically evaluated.
- **VLM tuning effect:** `moondream` warm frame-to-text latency dropped from 830 ms (DVFS, default Ollama) to 373 ms (`jetson_clocks` + Flash Attention + Q8 KV).
- **Residency limit:** With default Ollama settings, keeping three models loaded concurrently reached `6997/7607 MiB` and spilled into zram swap. Set `OLLAMA_MAX_LOADED_MODELS=1` when testing single-model residency.
- **Closed-set vs. open-vocabulary vision:** TensorRT FP16 YOLOv8n ran at 76.4 FPS live E2E (294 FPS raw GPU) with 0.12 ms p50–p99 spread, but COCO-80 labels missed non-COCO workshop objects. `Florence-2-Large` (1.55 GB) grounded arbitrary phrases and fine fixtures locally at ~0.5–1.0 Hz.
- **Not measured here:** Larger off-board VLAs (`π0`, `GR00T`), single-camera compiled `SmolVLA`, long-run Wi-Fi tail latency, and sustained thermal soak.

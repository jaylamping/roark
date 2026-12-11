# Jetson Orin Nano thermal soak, on-device STT, and co-residency benchmarks (2026-12-11)

Follow-up measurements to the [2026-12-10 VLA benchmark report](../2026-12-10/README.md) on the Jetson Orin Nano 8 GB Super (`MAXN_SUPER` + `jetson_clocks`, JetPack 6.2.2 / `R36.5.0`, CUDA `12.6.68`, TensorRT `10.3.0`, PyTorch `2.11.0`, `ollama`).

These are standalone inference, thermal, and memory co-residency measurements. They do not change the robot's runtime architecture or control seams ([architecture.md](../../../../conventions/architecture.md)).

## 1. Five-minute continuous TensorRT `Ash-DROID` thermal soak

Ran the 5-engine `--stronglyTyped` FP16 TensorRT `Ash-DROID` pipeline (1 camera, 10 denoising steps, 32-token prompt, single `torch.cuda.CUDAGraph()`) continuously for `300 s`, logging 30-second windows alongside `/sys/devices/virtual/thermal` temperatures, INA3221 rail power (`VDD_IN`, `VDD_CPU_GPU_CV`, `VDD_SOC`), fan PWM, and `/proc/meminfo` `MemAvailable`.

- **Total chunks:** `2,090` (`31,350` action steps)
- **Overall latency:** `143.52 ms` mean, `145.47 ms` p95, `146.94 ms` max (`6.97 Hz` sustained, `finite = True`)
- **Engine load time:** `3.81 s` (`MemAvailable` before soak: `3,524 MiB`)

| Elapsed | Chunks | Mean Latency | p95 Latency | Chunk Rate | GPU Temp | CPU Temp | `VDD_IN` | `VDD_CPU_GPU_CV` | `VDD_SOC` | Fan PWM | `MemAvailable` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `0 s` *(idle)* | — | — | — | — | `51.6 °C` | `48.5 °C` | `16.18 W` | `7.25 W` | `4.13 W` | `70` | `3,524 MiB` |
| `30.1 s` | 211 | `142.53 ms` | `144.51 ms` | `7.02 Hz` | `59.5 °C` | `56.2 °C` | `20.73 W` | `9.97 W` | `4.90 W` | `110` | `3,524 MiB` |
| `60.2 s` | 211 | `142.73 ms` | `144.54 ms` | `7.01 Hz` | `62.9 °C` | `59.7 °C` | `20.81 W` | `10.11 W` | `4.94 W` | `122` | `3,524 MiB` |
| `90.3 s` | 210 | `143.20 ms` | `145.12 ms` | `6.98 Hz` | `65.2 °C` | `61.8 °C` | `20.85 W` | `10.07 W` | `4.93 W` | `135` | `3,524 MiB` |
| `120.4 s` | 210 | `143.39 ms` | `145.12 ms` | `6.97 Hz` | `66.5 °C` | `63.4 °C` | `20.85 W` | `10.03 W` | `4.93 W` | `143` | `3,523 MiB` |
| `150.4 s` | 209 | `143.61 ms` | `145.34 ms` | `6.96 Hz` | `67.3 °C` | `64.2 °C` | `20.93 W` | `10.17 W` | `4.97 W` | `149` | `3,523 MiB` |
| `180.5 s` | 209 | `143.66 ms` | `145.41 ms` | `6.96 Hz` | `68.0 °C` | `64.4 °C` | `20.90 W` | `10.09 W` | `4.93 W` | `145` | `3,523 MiB` |
| `210.6 s` | 209 | `144.03 ms` | `145.82 ms` | `6.94 Hz` | `68.3 °C` | `64.8 °C` | `20.90 W` | `10.17 W` | `4.96 W` | `145` | `3,523 MiB` |
| `240.7 s` | 209 | `144.03 ms` | `145.75 ms` | `6.94 Hz` | `68.3 °C` | `64.8 °C` | `20.90 W` | `10.09 W` | `4.96 W` | `145` | `3,523 MiB` |
| `270.8 s` | 209 | `144.00 ms` | `146.15 ms` | `6.94 Hz` | `68.5 °C` | `65.2 °C` | `20.86 W` | `9.97 W` | `4.93 W` | `145` | `3,523 MiB` |

GPU temperature plateaued at `68.5 °C` with fan PWM at `145 / 255` (`57%`), steady `~20.9 W` total board draw, `1.5 ms` (`1.0%`) latency drift over 5 minutes, and `1 MiB` `MemAvailable` drift.

## 2. On-device visual pointing via Ollama (`336×252` JPEG)

Queried local Ollama on the Jetson with the 4-object `336×252` living-room test image from the uncommitted scratch harness (1 warmup + 4 objects, `temperature = 0.0`, `num_predict = 64`):

| Model (Ollama tag) | Size | Mean Latency | Rate | Valid JSON | Notes |
| --- | --- | --- | --- | --- | --- |
| `qwen2.5vl:3b` | `3.2 GB` | `889.9 ms` | `1.12 Hz` | 4/4 | Parsed `[x, y]` for all 4 objects |
| `qwen3-vl:4b` | `3.3 GB` | `3,515.9 ms` | `0.28 Hz` | 0/4 | Default tag entered thinking mode and exhausted `num_predict = 64` |

## 3. On-device Whisper CUDA FP16 voice-to-text & co-residency

Benchmarked `openai-whisper` (FP16 CUDA, 1 warmup + 5 timed iterations) on a 16 kHz mono WAV utterance (`"point at the TV"`):

| Model | Load Time | Mean Latency | Min Latency | Transcription | Peak Torch GPU | `MemAvailable` |
| --- | --- | --- | --- | --- | --- | --- |
| `tiny.en` | `3.02 s` | `292.0 ms` | `274.5 ms` | `"point at the TV."` | `229 MB` | `5,651 MiB` |
| `base.en` | `6.10 s` | `341.1 ms` | `336.2 ms` | `"Point at the TV."` | `448 MB` | `5,295 MiB` |
| `small.en` | `15.01 s` | `548.9 ms` | `542.0 ms` | `"Point at the TV."` | `1,480 MB` | `4,144 MiB` |

Loading `whisper` `base.en` alongside all 5 TensorRT `Ash-DROID` engines in the same process transcribed in `393.2 ms` with `2,190 MiB` `MemAvailable` remaining.

## 4. Concurrent Depth + VLA + Voice co-residency in 8 GB unified RAM

Loaded `Depth-Anything-V2-Small` FP16 TensorRT (`518×518`, `51 MB` engine) and all 5 `Ash-DROID` TensorRT engines (`2.65 GB` total) into one process and captured both standalone depth and combined depth + 10-step VLA in `torch.cuda.CUDAGraph()` (30 timed runs each), then added `whisper` `base.en` in the same process:

| Configuration | Mean Latency | p95 Latency | Rate | Finite | `MemAvailable` |
| --- | --- | --- | --- | --- | --- |
| `Depth-Anything-V2-Small` TRT standalone (`518×518`) | `17.33 ms` | `17.34 ms` | `57.7 Hz` | yes | — |
| `Depth-Anything-V2-Small` + `Ash-DROID` (10 steps) TRT | `160.26 ms` | `161.85 ms` | `6.24 Hz` | yes | `3,296 MiB` |
| Triple co-residency (`Depth` TRT + `Ash-DROID` TRT + `whisper` `base.en`) | `159.3 ms` *(Depth+VLA)* | — | `6.28 Hz` | yes | `2,185 MiB` |

*(In the triple co-residency smoke check, the cold first `whisper` `base.en` call completed in `1,245.7 ms` with exact transcript `"Point at the TV."`, followed by a `159.3 ms` combined Depth+VLA CUDA Graph replay with `2,185 MiB` `MemAvailable` remaining.)*

## 5. `SmolVLA` TensorRT 10.3 `--stronglyTyped` FP16 + CUDA Graph

Exported `lerobot/smolvla_base` (450M, 50-step action chunks, 1 camera at `512×512`) as three static-shape FP16 ONNX graphs (fixed `512×512` vision positional embeddings, 16-layer Llama prefix VLM with 32 KV outputs, and causal-suffix action-expert denoising step) and compiled them on the Jetson with `trtexec --stronglyTyped --useCudaGraph --memPoolSize=workspace:512`.

- **Total engine size on disk:** `667 MB` (`189 MB` vision + `286 MB` prefix + `192 MB` expert step)
- **Cold engine load time:** `0.98 s` (`MemAvailable`: `5,778 → 5,694 MiB`; `5,326 MiB` after CUDA Graph capture and 200 inferences)
- **Per-stage GPU compute (`trtexec`, 30-run averages):** vision `25.65 ms` (`p95 = 25.81 ms`), prefix `8.26 ms` (`p95 = 8.27 ms`), expert step `4.89 ms` (`p95 = 4.89 ms`, `204.2 qps`)
- **PyTorch FP16 numerical parity (eager and single CUDA Graph identical):** `vis_out` `0.913%` rel-L2, `k_0` `0.170%`, `k_15` `1.620%`, 10-step denoised actions `x_out_10` `0.992%` rel-L2 (`max_abs = 0.01404`, `mean_abs = 0.00101`, `finite = True`)

End-to-end single-`torch.cuda.CUDAGraph()` replay (100 timed iterations after 10 warmup replays, 1 camera, 50-step chunk):

| Configuration | Mean Latency | Median | p95 | Min / Max | Chunk Rate | Action Steps/s | `MemAvailable` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `SmolVLA` TRT (10 denoising steps) | `83.15 ms` | `83.18 ms` | `83.40 ms` | `82.61 / 83.62 ms` | `12.03 Hz` | `601 steps/s` | `5,326 MiB` |
| `SmolVLA` TRT (5 denoising steps) | `58.79 ms` | `58.82 ms` | `59.07 ms` | `58.12 / 59.09 ms` | `17.01 Hz` | `850 steps/s` | `5,326 MiB` |

## 6. Four-way simultaneous co-residency in 8 GB unified RAM

Loaded all four workloads simultaneously on the Jetson — `ollama` `qwen2.5vl:3b` (`2.7 GB`, `100% GPU`, `4096` context, `keep_alive = 10m`), `Depth-Anything-V2-Small` TRT (`51 MB`), `SmolVLA` TRT (`667 MB`, both 10-step and 5-step combined Depth+VLA CUDA Graphs captured), and `whisper` `base.en` CUDA FP16 — and verified each model ran without evicting `qwen2.5vl:3b`:

| Load stage | `MemAvailable` | `SwapUsed` | Notes |
| --- | --- | --- | --- |
| Baseline | `5,704 MiB` | `266 MiB` | GPU `49.1 °C`, CPU `47.8 °C` |
| `+ ollama qwen2.5vl:3b` | `2,043 MiB` | `266 MiB` | Cold warmup `11,132 ms`, warm `1,374.6 ms` |
| `+ Depth-Anything-V2-Small` TRT | `1,805 MiB` | `266 MiB` | Zero swap growth |
| `+ SmolVLA` TRT (10- & 5-step graphs) | `769 MiB` | `319 MiB` | 3-way VLM + Depth + VLA fits with `769 MiB` headroom |
| `+ whisper base.en` CUDA FP16 | `134 MiB` | `986 MiB` | All 4 models resident (`89 MiB` avail, `1,033 MiB` swap at end) |

Measured throughput with all four models resident simultaneously (50 iterations each for Depth+SmolVLA, 3 runs each for Whisper and Ollama, followed by 20 post-VLM Depth+SmolVLA checks):

| Workload (all 4 resident) | Mean Latency | p95 / Range | Rate / Throughput | Notes |
| --- | --- | --- | --- | --- |
| `Depth` + `SmolVLA` (10 steps, single CUDA Graph) | `100.47 ms` | `p95 = 100.84 ms` | `9.95 Hz` (`498 steps/s`) | Post-VLM re-check: `100.70 ms` mean, `100.97 ms` max |
| `Depth` + `SmolVLA` (5 steps, single CUDA Graph) | `76.06 ms` | `p95 = 76.37 ms` | `13.15 Hz` (`657 steps/s`) | — |
| `whisper` `base.en` CUDA FP16 (3 s synthetic clip) | `381.0 ms` | `362.2–416.5 ms` | — | 3 runs |
| `ollama` `qwen2.5vl:3b` (`336×252` pointing JSON) | `1,410.4 ms` | `1,378.4–1,464.1 ms` | `0.71 Hz` | 3/3 valid JSON; `ollama ps` confirmed `100% GPU` after run |

End-of-run temperatures were `57.6 °C` GPU and `53.5 °C` CPU.

## 7. Direct Jetson-to-Pi gigabit Ethernet vs Wi-Fi (`api.sock` read-only `status`)

Measured read-only `status` RPC round-trip latency from the Jetson to the Pi's `/run/robot/api.sock` (`250 Hz` `runtime`, `can0`/`can1` active with `err = 0`, all 10 joints `idle` / `enabled = 0`) over SSH Unix-socket forwarding on Wi-Fi vs a dedicated point-to-point gigabit Ethernet link between the two boards:

| Transport | Raw ICMP Ping | `api.sock` `status` Median | p95 | Max | Spread (24 warm calls) |
| --- | --- | --- | --- | --- | --- |
| Wi-Fi | `~11.7 ms` | `13.07 ms` | `26.20 ms` | `212.65 ms` | `>200 ms` |
| Direct gigabit Ethernet | `0.26–0.30 ms` | `5.03 ms` | `5.07 ms` | `5.09 ms` | `0.14 ms` |

*(No drives were enabled or commanded during this test; all calls were read-only `status` queries.)*

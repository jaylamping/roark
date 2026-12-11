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

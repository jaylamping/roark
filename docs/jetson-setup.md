# Setting up the robot's Jetson Orin Nano

**Status:** brought up and benchmarked 2026-12-09/10 (Joey). Follows [conventions/remote-access.md](../conventions/remote-access.md) and [conventions/architecture.md](../conventions/architecture.md). Where this page and a convention disagree, the convention wins and this page gets fixed.

The Jetson is the on-robot perception and local inference computer. It is an `api` client to the Pi's realtime process and never owns a CAN bus ([architecture.md](../conventions/architecture.md#1-the-map)).

## 1. Hardware & storage

| Component | Spec / State (2026-12-10) | Notes |
|---|---|---|
| Board | Jetson Orin Nano 8 GB Developer Kit (`p3768-0000+p3767-0005`) | Ampere `SM 8.7`, 8 SMs, 6× Cortex-A78AE, 7.43 GiB usable unified RAM |
| Power rail | 12 V / 5 A fused on `buck12` J2 (bench: DC barrel supply) | `MAXN_SUPER` mode locks GPU to 1020 MHz, EMC to 3199 MHz, CPU to 1728 MHz |
| M.2 Key M slot | **PCIe Gen3 ×4** (`8.0 GT/s × 4`, ~3.4–3.5 GB/s real ceiling) | Gen5 NVMe drives downshift to Gen3 ×4 and draw extra heat/power; skip them |
| Current bench NVMe | 256 GB Phison E12 (`1987:5012`), **1.6 GB/s** `O_DIRECT` read | Temporary drive (~200 GB free); fine for RAM-resident benchmarks |
| Target NVMe upgrade | **1 TB Samsung 990 Pro** (Gen4 ×4, DRAM) | Saturates Gen3 ×4 (~3.4 GB/s) with top 4K random IOPS and low power. Alternatives: SK hynix Platinum P41, SK hynix Gold P31 (lowest wattage), WD Black SN850X |
| Bench test camera | Logitech CrystalCam (`046d:0894`, `/dev/video0`) | Used for VLM/vision tests; calibration rig uses Logitech BRIO |

## 2. Flashing JetPack 6.2.2 Super from `joey-pc` (WSL2 + `usbipd`)

Direct NVMe + QSPI flashing runs from `joey-pc` using the `Nvidia_SDKM_Ubuntu_22.04_JetPack_6.2.2` WSL2 distro and `usbipd-win` (5.3.0), avoiding microSD bootstrap.

### Physical recovery mode

1. Unplug DC barrel power from the Jetson.
2. Jumper **`FC REC` to `GND`** on pins 9 and 10 of the 12-pin `J14` header underneath the Orin Nano module.
3. Connect USB-C data cable from the Jetson to `joey-pc`.
4. Plug in DC power. `usbipd list` on `joey-pc` shows `0955:7523 APX` (on bus `1-4`).

### Pre-configure headless user & SSH key

In `Nvidia_SDKM_Ubuntu_22.04_JetPack_6.2.2` as `root`:

```bash
cd /home/nvidia/nvidia/nvidia_sdk/JetPack_6.2.2_Linux_JETSON_ORIN_NANO_TARGETS/Linux_for_Tegra
./tools/l4t_create_default_user.sh -u joey -n robot-jetson --accept-license
```

Copy the Mac's `~/.ssh/id_ed25519.pub` into `rootfs/home/joey/.ssh/authorized_keys` (`chown -R 1000:1000`, `chmod 700 ~/.ssh`, `chmod 600 authorized_keys`).

### Three WSL2 flashing fixes (bench lessons, 2026-12-09)

1. **Disable WSL2 USB autosuspend before flashing.** Stock WSL2 defaults to `autosuspend = 2`, which causes a 10-second `urb->status -104` timeout on `Sending bct_br`. Once `tegrarcm_v2` fails mid-handshake, the Orin Nano BootROM stays wedged until a clean DC power-cycle back into recovery mode.
   ```bash
   echo -1 > /sys/module/usbcore/parameters/autosuspend
   for f in /sys/bus/usb/devices/*/power/control; do echo on > "$f" 2>/dev/null || true; done
   ```
2. **Bind both USB identities in `usbipd` and use `--auto-attach`.** During `l4t_initrd_flash.sh`, the Jetson disconnects `0955:7523` (APX) and re-enumerates as `0955:7035` (initrd USB gadget) on the same bus ID. Both must be bound (`usbipd bind --busid 1-4`) while `usbipd attach --wsl --busid 1-4 --auto-attach` runs on Windows.
3. **Patch initrd USB gadget from RNDIS to CDC-ECM for WSL2 6.18+.** Microsoft's stock WSL2 6.18 kernel disables `CONFIG_USB_NET_RNDIS_HOST` while keeping `CONFIG_USB_NET_CDCETHER=m` (`cdc_ether`). In `tools/kernel_flash/initrd_flash/nv_enable_remote.sh` (backup saved as `.bak`), switch `functions/rndis.usb0` to `functions/ecm.usb0` and remove the RNDIS-only `os_desc` lines, **keeping `cfg_str="${cfg_str}+RNDIS+L4T${instance}"`** so `l4t_initrd_flash_internal.sh` (line 551) still matches the configuration string. Note that `--flash-only` reuses `bootloader/boot0.img` without rebuilding it, so if editing `nv_enable_remote.sh` after Step 1, repack `boot0.img` with `abootimg -x`, `cpio`, and `bootloader/mkbootimg`.

### Flash command (QSPI + NVMe, Super mode)

```bash
modprobe cdc_ether
cd /home/nvidia/nvidia/nvidia_sdk/JetPack_6.2.2_Linux_JETSON_ORIN_NANO_TARGETS/Linux_for_Tegra
ADDITIONAL_DTB_OVERLAY_OPT="BootOrderNvme.dtbo" ./tools/kernel_flash/l4t_initrd_flash.sh \
  --external-device nvme0n1p1 \
  -c tools/kernel_flash/flash_l4t_t234_nvme.xml \
  --showlogs --network usb0 \
  -p "--no-systemimg -c bootloader/generic/cfg/flash_t234_qspi.xml" \
  jetson-orin-nano-devkit-super internal
```

Pull the `FC REC` jumper before the post-flash reboot completes. Once booted, stop the `usbipd --auto-attach` process on `joey-pc` so Windows exposes the booted USB-C Ethernet gadget (`0955:7020`, `192.168.55.1`).

**Swapping to the 1 TB Samsung 990 Pro:** QSPI is already updated to JetPack 6.2.2 Super, and the generated images plus patched `boot0.img` remain cached on `joey-pc`. Re-flashing a new NVMe with `--flash-only` takes ~4 minutes.

## 3. First boot, packages, power & hardening

First-boot headless access over USB-C (before Wi-Fi/Ethernet):

```bash
ssh -J joey-pc joey@192.168.55.1
```

Once connected to Wi-Fi via `sudo nmcli dev wifi connect "<SSID>" password "<PASS>"`, the board is directly reachable on the LAN as `joey@robot-jetson.local`.

### Installed & configured (2026-12-09/10)

- **Power & clocks:** `sudo nvpmodel -m 2` (`MAXN_SUPER`) and `sudo jetson_clocks` (GPU locked 1020 MHz, EMC locked 3199 MHz, 6× CPU locked 1728 MHz).
- **AI stack:** `nvidia-jetpack` (CUDA 12.6.68, TensorRT 10.3, cuDNN 9, OpenCV 4.8, VPI 3.2, `nvidia-container-toolkit`), `jetson-stats` (`jtop`), `v4l-utils`, `ffmpeg`, `htop`. CUDA and TensorRT binaries added to `PATH` via `/etc/profile.d/cuda.sh`.
- **Ollama:** Installed natively (JetPack 6 / CUDA 12) with systemd override `/etc/systemd/system/ollama.service.d/jetson-tune.conf`:
  ```ini
  [Service]
  Environment="OLLAMA_FLASH_ATTENTION=1"
  Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
  ```
- **Accounts & SSH (matches [pi-setup.md](pi-setup.md) section 7):**
  - `joey` password rotated from initial generated password; added to `video` group.
  - `agent` user created with passwordless sudo (`/etc/sudoers.d/020_agent`).
  - `/etc/ssh/sshd_config.d/00-robot.conf` sets `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no` (`00-` prefix ensures it wins over cloud-init; verified via `sshd -T`).
- **Logs & time:** `chrony` synced (Stratum 2, ~4.5 µs offset); persistent `journald` capped at 512 MB (`/etc/systemd/journald.conf.d/robot.conf`); `unattended-upgrades` not installed.
- **Tailscale & firewall (matches [remote-access.md](../conventions/remote-access.md)):**
  - `sudo tailscale up --ssh --advertise-tags=tag:robot` and `sudo tailscale set --auto-update=false`.
  - Verified node: `robot-jetson.tail0b414.ts.net` (`100.70.236.39`), tag `tag:robot`, key expiry disabled, direct peer-to-peer reachable from Mac, outbound tailnet connections blocked by ACL.
  - `ufw` active: default deny incoming; allow `tailscale0`, LAN SSH (`22/tcp`) and mDNS (`5353/udp`), and USB-C SSH (`192.168.55.0/24`).

## 4. Benchmarks (2026-12-09/10)

All tuned numbers measured in `MAXN_SUPER` with `jetson_clocks` locked, Ollama Flash Attention + Q8 KV enabled, and each model loaded alone (100% GPU, zero swap).

### Compute, memory & TensorRT vision

| Benchmark | DVFS (`MAXN_SUPER` default) | Locked (`jetson_clocks`) | Notes |
|---|---|---|---|
| Unified RAM bandwidth (CUDA D2D) | 54.2 GB/s | **78.4 GB/s** | +45% (EMC locked 3199 MHz) |
| FP16 TensorCore GEMM (4096×4096) | 7.29 TFLOPS (FP32 acc) | **15.36 TFLOPS** (FP16 acc) | 8.9 ms/iter, GPU locked 1020 MHz |
| ResNet-50 (224×224) TensorRT 10.3 | 2.44 ms (**409 FPS**, FP16) | **1.227 ms (815 FPS, INT8 + CUDA Graph)** | p99 = 1.231 ms (4 µs jitter) |
| Power & thermals | 4.6 W idle (`46.9 °C` GPU) | `52.8 °C` GPU / `50.5 °C` CPU post-load | Well below thermal throttle |
| Local LAN RTT to `joey-pc` | — | **2 ms avg** (min 2 ms / max 4 ms) | Home 2.5G+ Wi-Fi |

### Dense vs. RAM-resident MoE & live webcam VLM

| Model | Architecture (Total / Active) | GPU RAM | TTFT | Short Output / Frame | Decode Speed | Prompt Eval |
|---|---|---|---|---|---|---|
| `granite3.1-moe:1b` | MoE (1.3B / 400M) | 1.6 GB | **42.4 ms** | **316.9 ms** (32-tok JSON) | **109.8 tok/s** | 2,129 tok/s |
| `OLMoE-1B-7B` (Q4_K_M) | MoE (6.9B / 1.3B) | 4.5 GB | 112.9 ms | 684.2 ms (32-tok JSON) | **65.1 tok/s** | 384 tok/s |
| `granite3.1-moe:3b` | MoE (3.3B / 800M) | 2.2 GB | 83.9 ms | 585.0 ms (32-tok JSON) | **60.0 tok/s** | 994 tok/s |
| `qwen2.5:1.5b` | Dense (1.5B) | 1.3 GB | 49.6 ms | 679.1 ms (32-tok JSON) | 46.1 tok/s | — |
| `qwen2.5:3b` | Dense (3.0B) | 2.2 GB | 85.4 ms | 1,124.5 ms (32-tok JSON) | 27.9 tok/s | 790 tok/s |
| `moondream` VLM | Vision + LM (live `/dev/video0`) | 1.7 GB | **260.0 ms** | **373.3 ms (2.68 Hz)** | 26.8 tok/s | — |

**Key memory constraint:** Keeping three models loaded simultaneously pushed RAM to `6997/7607 MiB` and touched swap. Production workloads on the Jetson must keep one resident model (or explicitly set `keep_alive`) so active memory stays comfortably below ~5 GiB.

## 5. Compute split & model-design takeaways (Joey, 2026-12-10)

Because the robot operates at home/office with 2 ms Wi-Fi RTT to `joey-pc` (RTX 5080, 16 GB GDDR7, ~960 GB/s, native FP4/FP8), heavy non-latency-critical or large-parameter workloads offload to `joey-pc` rather than fighting the Jetson's 7.43 GiB RAM limit.

| Tier | Host | Rate | Workload & Models |
|---|---|---|---|
| Hard realtime control & safety | Pi 5 | 250 Hz | Rust `runtime`, CAN loops, limits, gravity FF. Zero network dependency |
| Local perception & reflex | `robot-jetson` (8 GB) | 60–120+ Hz vision; 10–50 Hz local policy | TensorRT INT8/FP16 vision (YOLO, AprilTags, depth), camera compression/streaming, local fallback VLA (`SmolVLA` ~450M / `ACT` / Diffusion Policy), fast RAM-resident MoE router |
| Heavy VLA & reasoning | `joey-pc` (RTX 5080, 2 ms LAN) | 20–50 Hz action chunks; 1–5 Hz reasoning | Large generalist VLAs (`π0` / `π0.5`, `OpenVLA-OFT`, `Isaac GR00T`), sharp VLMs (`Qwen2.5-VL` / `Qwen3-VL`), large MoEs |
| Optional cloud System-2 | Cloud API | 0.5–2 Hz | `Gemini Robotics-ER 2` (`gemini-robotics-er-2-streaming-preview`) for long-horizon spatial planning and failure recovery |

### Practical rules for quantization, MoEs & NVMe offloading

- **Mixed precision for VLAs:** Quantizing the language/vision backbone to Q4/INT8 (calibrated on real robot camera frames for INT8 vision) loses very little. **Keep continuous VLA action heads and spatial projection layers in FP16**; sub-FP16 action heads introduce trajectory jitter and grasp misses while saving almost no memory.
- **RAM-resident MoEs beat dense models on Orin Nano:** Because decode is memory-bandwidth-bound, a 6.9B-total / 1.3B-active MoE (`OLMoE-1B-7B`) runs 2.3× faster than dense 3B while staying 100% in unified RAM.
- **NVMe KV-cache yes; NVMe weight streaming no (for realtime loops):** PCIe Gen3 ×4 (~3.4 GB/s) is ~25–30× slower than unified RAM (78.4 GB/s), so streaming cold model weights/experts from NVMe causes 200–800 ms jitter spikes. By contrast, **4 KiB-aligned sparse KV-cache / prefix caching** (the technique behind `MiniMax-AI/MFlashKV`) only fetches small blocks per token and pairs well with Orin Nano's unified memory (zero PCIe copy between `O_DIRECT`/`io_uring` reads and GPU) and a high-4K-IOPS NVMe like the Samsung 990 Pro.
- **Network direction with Tailscale ACL:** `tag:robot` cannot initiate outbound tailnet connections ([remote-access.md](../conventions/remote-access.md#2-the-access-policy-lives-in-git)). For the Jetson ↔ `joey-pc` 5080 inference link, either have `joey-pc` initiate the connection to `robot-jetson` or use the direct local LAN (`192.168.1.x`).

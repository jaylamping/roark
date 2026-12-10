# Jetson setup log

What was set up on the robot's Jetson Orin Nano and when ([jetson-setup.md](jetson-setup.md)). Newest first. No addresses, keys or network names here: the repo is public.

## 2026-12-09 to 2026-12-10: initial bench bring-up

| | |
|---|---|
| Board | Jetson Orin Nano 8 GB Developer Kit (`p3768-0000` + `p3767-0005`), stock active cooler |
| Storage | 256 GB NVMe (Phison E12, `1987:5012`) in the 2280 Gen3 ×4 slot; `O_DIRECT` 4 MiB sequential read measured 1.6 GB/s (temporary bench drive) |
| OS / BSP | JetPack 6.2.2 (`L4T R36.5.0`, GCID `43688277`), kernel `5.15.185-tegra`, flashed with `jetson-orin-nano-devkit-super` + `BootOrderNvme.dtbo` |
| AI stack | CUDA `12.6.68`, TensorRT `10.3.0.30`, cuDNN 9, OpenCV `4.8.0`, VPI `3.2.4`, `jetson-stats` `7.3.0`, Ollama `0.40.21` |
| Power mode | `MAXN_SUPER` (`nvpmodel -m 2`); `jetson_clocks` run manually for the benchmark session (does not persist across reboot) |
| Swap | JetPack default zram kept (`6 × 633.9 MiB`, 3.7 GiB total) |
| Tailscale | `1.106.4` (official apt repo), `tag:robot`, key expiry off, auto-update off |
| Hostname, user | `robot-jetson`, `joey` (in `video` group); account `agent` with `/etc/sudoers.d/020_agent` |
| Network | Wi-Fi on bench; USB-C gadget (`192.168.55.1`) used for initial headless login |
| Flashing host | `joey-pc`, WSL2 kernel `6.18.58.1-microsoft-standard-WSL2`, distro `Nvidia_SDKM_Ubuntu_22.04_JetPack_6.2.2`, `usbipd-win` `5.3.0` |

**Checks after bring-up:** `/` mounted on `/dev/nvme0n1p1` (233 GiB); `nvpmodel -q` reports `MAXN_SUPER`; `sshd -T` reports `passwordauthentication no` and `permitrootlogin no`; key SSH works; Tailscale joined as `tag:robot` with key expiry off, auto-update off, direct peer-to-peer ping confirmed from Mac, and outbound tailnet ping to `joey-pc` blocked by ACL; `ufw` active (incoming denied, `tailscale0` allowed, LAN SSH/mDNS and USB-C `192.168.55.0/24` SSH allowed); `chronyc tracking` synced (Stratum 2, public NTP); `nvcc --version` and `trtexec` pass; Logitech CrystalCam (`046d:0894`) verified on `/dev/video0`.

**Bench lessons learned:**

- WSL2's default `usbcore.autosuspend=2` caused a 10-second `urb->status -104` timeout on `Sending bct_br`. Setting `autosuspend=-1` and `power/control=on` after a clean recovery power-cycle fixed it.
- During `l4t_initrd_flash.sh`, the Jetson re-enumerated from `0955:7523` (APX) to `0955:7035` (initrd gadget), which required a second `usbipd bind` before `--auto-attach` attached it.
- WSL2 kernel `6.18.58.1-microsoft-standard-WSL2` has `CONFIG_USB_NET_RNDIS_HOST` disabled and `CONFIG_USB_NET_CDCETHER=m` enabled. Patching `nv_enable_remote.sh` to `functions/ecm.usb0` (keeping `+RNDIS+L4T` in `cfg_str`) and repacking `bootloader/boot0.img` allowed `l4t_initrd_flash.sh --flash-only` to complete QSPI + NVMe flashing in 4m 07s.
- Loading three Ollama models simultaneously (`qwen2.5:1.5b`, `qwen2.5:3b`, `moondream`) consumed `6997/7607 MiB` and spilled into zram swap.

**Benchmarks:** [bench-results/jetson/2026-12-10/README.md](bench-results/jetson/2026-12-10/README.md).

**Not done yet:** `apt-mark hold 'nvidia-l4t-*'` on the live board, adding `OLLAMA_MAX_LOADED_MODELS=1` to `jetson-tune.conf`, verifying Tailscale SSH check-mode login for `joey`, pointing `chrony` at the Pi's clock source, replacing the temporary 256 GB NVMe, and wired Ethernet.

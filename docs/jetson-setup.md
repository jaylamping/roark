# Setting up the robot's Jetson Orin Nano

**Status:** first version 2026-12-10 (Joey). Follows [conventions/remote-access.md](../conventions/remote-access.md), [conventions/deploy.md](../conventions/deploy.md) and [conventions/architecture.md](../conventions/architecture.md). Where this page and a convention disagree, the convention wins and this page gets fixed.

The Jetson is the robot's future perception computer, intended to talk to the Pi's runtime as an `api` client and never write to a CAN bus ([architecture.md section 1](../conventions/architecture.md#1-the-map)). This page covers bringing the board up on the bench; dated bring-up records live in [jetson-setup-log.md](jetson-setup-log.md), and benchmark records live under [bench-results/jetson/](bench-results/jetson/2026-12-10/README.md).

## 1. Hardware

- **Board:** Jetson Orin Nano 8 GB Developer Kit (`p3768-0000` carrier + `p3767-0005` module, Ampere SM 8.7, 8 SMs, 6× Cortex-A78AE, 7.43 GiB usable unified RAM).
- **NVMe slot:** The carrier has two M.2 Key-M slots: the **2280** slot is **PCIe Gen3 ×4** (~3.4–3.5 GB/s real ceiling), and the **2230** slot is **PCIe Gen3 ×2**. Install the OS NVMe in the **2280** slot. Gen5 drives downshift to Gen3 ×4 and draw extra heat/power.
- **Power:** Use the DC barrel supply on the bench. On the robot, the Jetson runs off `buck12` J2 ([REV_B_PARTS.md](../hardware/power-board/REV_B_PARTS.md), [BUCK_LAYOUT.md](../hardware/power-board/buck12/BUCK_LAYOUT.md)).
- **Cooling:** Stock active cooler fitted and unobstructed.

## 2. Flash JetPack 6.2.2 Super to QSPI and NVMe

Flashing updates the module's QSPI (Quad SPI) bootloader and formats the NVMe drive in one step. The primary path is an Ubuntu x86_64 host with NVIDIA SDK Manager or `l4t_initrd_flash.sh`. On Windows (`joey-pc`), flashing works from WSL2 using `usbipd-win` with the three WSL2 fixes below.

### Put the board in Force Recovery Mode

1. Unplug DC barrel power from the Jetson.
2. Jumper **`FC REC` to `GND`** on pins 9 and 10 of the 12-pin `J14` header underneath the Orin Nano module.
3. Connect a USB-C data cable from the Jetson's USB-C port to the flashing host.
4. Plug in DC power. On Linux, `lsusb` shows `0955:7523 NVIDIA Corp. APX` (NVIDIA's recovery bootloader interface). On Windows, `usbipd list` shows `0955:7523 APX`.
5. Remove the `FC REC` jumper once `APX` is detected, before flashing, so the post-flash reboot boots into the NVMe instead of recovery.

### Pre-configure headless user and SSH key

In the JetPack 6.2.2 (`R36.5.0`) `Linux_for_Tegra` directory as `root`:

```bash
cd /home/nvidia/nvidia/nvidia_sdk/JetPack_6.2.2_Linux_JETSON_ORIN_NANO_TARGETS/Linux_for_Tegra
./tools/l4t_create_default_user.sh -u joey -n robot-jetson --accept-license
```

`l4t_create_default_user.sh` prints the randomly generated initial password for `joey`; save it until you rotate it on first boot. Stage your Mac's public SSH key directly into the **target rootfs** (not the host's `/root/.ssh`):

```bash
install -d -m 700 -o 1000 -g 1000 rootfs/home/joey/.ssh
install -m 600 -o 1000 -g 1000 /path/to/id_ed25519.pub rootfs/home/joey/.ssh/authorized_keys
ls -la rootfs/home/joey/.ssh
```

Verify that UID 1000 matches `joey` in `rootfs/etc/passwd` before flashing.

### WSL2 + `usbipd` fixes (when flashing from Windows)

1. **Disable USB autosuspend in WSL2** (resets after `wsl --shutdown`). Linux defaults to `autosuspend = 2`, which causes a 10-second `urb->status -104` timeout during `Sending bct_br`. If `tegrarcm_v2` fails mid-handshake, power-cycle the Jetson back into recovery mode before retrying.
   ```bash
   echo -1 > /sys/module/usbcore/parameters/autosuspend
   for f in /sys/bus/usb/devices/*/power/control; do echo on > "$f" 2>/dev/null || true; done
   ```
2. **Bind both USB identities and run `--auto-attach` on Windows.** During initrd flashing, the Jetson disconnects `0955:7523` (APX) and re-enumerates as `0955:7035` (initrd USB gadget) on the same bus ID (`<busid>` from `usbipd list`).
   ```powershell
   usbipd bind --busid <busid>
   usbipd attach --wsl --busid <busid> --auto-attach
   ```
   When `0955:7035` appears for the first time as `Not shared`, run `usbipd bind --busid <busid>` again so `--auto-attach` attaches it automatically.
3. **Switch the initrd gadget from RNDIS to CDC-ECM on WSL2 6.x kernels.** Upstream Linux disabled `CONFIG_USB_NET_RNDIS_HOST` for security; check your WSL2 kernel with `zgrep CONFIG_USB_NET /proc/config.gz` (`CONFIG_USB_NET_CDCETHER=m` is present). Before generating flash images, patch `tools/kernel_flash/initrd_flash/nv_enable_remote.sh` (save a `.bak` first) to use `ecm.usb0` while keeping the `+RNDIS+L4T` configuration string that `l4t_initrd_flash_internal.sh` matches:
   ```diff
   --- a/tools/kernel_flash/initrd_flash/nv_enable_remote.sh
   +++ b/tools/kernel_flash/initrd_flash/nv_enable_remote.sh
   @@ -140,17 +140,10 @@
        cfg_str=""

        cfg_str="${cfg_str}+RNDIS+L4T${instance}"
   -    func=functions/rndis.usb0
   +    func=functions/ecm.usb0
        mkdir -p "${func}"
        ln -sf "${func}" "${cfg}"

   -    echo 1 > os_desc/use
   -    echo 0xcd > os_desc/b_vendor_code
   -    echo MSFT100 > os_desc/qw_sign
   -    echo RNDIS > "${func}/os_desc/interface.rndis/compatible_id"
   -    echo 5162001 > "${func}/os_desc/interface.rndis/sub_compatible_id"
   -    ln -sf "${cfg}" os_desc
   -
   @@ -173,9 +166,9 @@
        # enable rndis0 for usb device mode
   -    /bin/ip link set dev "$(cat functions/rndis.usb0/ifname)" up
   -    /bin/ip a add fe80::1 dev "$(cat functions/rndis.usb0/ifname)"
   -    /bin/ip a add fc00:1:1:"${instance}"::2/64 dev "$(cat functions/rndis.usb0/ifname)"
   +    /bin/ip link set dev "$(cat functions/ecm.usb0/ifname)" up
   +    /bin/ip a add fe80::1 dev "$(cat functions/ecm.usb0/ifname)"
   +    /bin/ip a add fc00:1:1:"${instance}"::2/64 dev "$(cat functions/ecm.usb0/ifname)"
   ```
   If you apply this patch after `bootloader/boot0.img` was already generated, `--flash-only` reuses the old `boot0.img`. Either run a full flash or repack `boot0.img`:
   ```bash
   WORK=/tmp/repack_boot0
   rm -rf "${WORK}" && mkdir -p "${WORK}/initrd" && cd "${WORK}"
   abootimg -x "${L4T}/bootloader/boot0.img"
   (cd initrd && zcat ../initrd.img | cpio -id && cp "${L4T}/tools/kernel_flash/initrd_flash/nv_enable_remote.sh" bin/ && chmod +x bin/nv_enable_remote.sh && find . | cpio -H newc -o | gzip -9 -n > ../initrd_new.img)
   "${L4T}/bootloader/mkbootimg" --kernel zImage --ramdisk initrd_new.img --cmdline "$(sed -n 's/^cmdline = //p' bootimg.cfg)" -o "${L4T}/bootloader/boot0.img"
   rm -rf "${WORK}"
   ```

### Run the flash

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

During initrd boot, confirm WSL sees a new USB Ethernet interface (`ip link` shows an `enx*` / `usb*` interface). After flashing completes and the Jetson reboots, stop the `usbipd --auto-attach` process on Windows so the booted USB-C gadget (`0955:7020`, `192.168.55.1`) is available to Windows.

## 3. First boot, network & packages

Before Ethernet or Wi-Fi is configured, reach the board over USB-C via `joey-pc`:

```bash
ssh -J joey-pc joey@192.168.55.1
```

1. **Rotate `joey`'s password** from the generated initial password (`passwd`) and add `joey` to `video` (`sudo usermod -aG video joey`).
2. **Verify NVMe root:** `df -h /` shows `/dev/nvme0n1p1` expanded to the full drive.
3. **Connect to Wi-Fi** (using `--ask` so the passphrase stays out of shell history) or plug in Ethernet:
   ```bash
   sudo nmcli --ask dev wifi connect "<SSID>"
   ```
   After connecting, reach the board directly on the LAN as `ssh joey@<jetson-name>.local`.
4. **Power mode:** Enable `MAXN_SUPER` (persists across reboots; raises frequency ceilings under dynamic voltage/frequency scaling, DVFS):
   ```bash
   sudo nvpmodel -m 2
   sudo nvpmodel -q
   ```
   To lock clocks at their maximum (GPU 1020 MHz, EMC external memory controller 3199 MHz, CPU 1728 MHz) for a benchmark session, run `sudo jetson_clocks`. **Note:** `jetson_clocks` does not persist across reboot unless stored and restored via a systemd unit.
5. **Install JetPack SDK and tools:**
   ```bash
   sudo apt-get update
   sudo apt-get install -y nvidia-jetpack chrony ufw v4l-utils python3-pip ffmpeg htop curl
   sudo pip3 install --no-cache-dir -U jetson-stats
   ```
   Add CUDA and TensorRT to `PATH` in `/etc/profile.d/cuda.sh`:
   ```bash
   export PATH="/usr/local/cuda/bin:/usr/src/tensorrt/bin:${PATH}"
   export LD_LIBRARY_PATH="/usr/local/cuda/lib64:${LD_LIBRARY_PATH:-}"
   ```
6. **Freeze L4T packages** ([deploy.md section 6](../conventions/deploy.md)) so `apt upgrade` cannot rewrite QSPI or the kernel unattended:
   ```bash
   sudo apt-get purge -y unattended-upgrades
   sudo apt-mark hold 'nvidia-l4t-*'
   ```
7. **Swap:** JetPack 6 enables zram swap by default (6 zram partitions, 3.7 GiB total). Unlike the Pi's realtime runtime, the Jetson is non-realtime; leave zram enabled unless a workload requires disabling it, and verify benchmark runs do not spill into swap.

## 4. Accounts, SSH, journald, Tailscale, firewall & time

Follow the same conventions as [pi-setup.md sections 6–10](pi-setup.md) and [remote-access.md](../conventions/remote-access.md):

1. **Accounts & SSH:** Create `agent` with passwordless sudo (`/etc/sudoers.d/020_agent`, checked with `visudo -cf`), and write `/etc/ssh/sshd_config.d/00-robot.conf` (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`). Reload `ssh` and confirm with `sudo sshd -T | grep -i -E '^(passwordauthentication|permitrootlogin)'`.
2. **Journald:** Cap persistent logs at 512 MB in `/etc/systemd/journald.conf.d/robot.conf` ([pi-setup.md section 6](pi-setup.md#6-journald)).
3. **Tailscale:** Confirm `tag:robot` is in `tagOwners` and has an `ssh` rule in the tailnet policy ([pi-setup.md section 8](pi-setup.md#8-tailscale)), then install from Tailscale's official apt repository and join:
   ```bash
   curl -fsSL https://tailscale.com/install.sh | sh
   sudo tailscale up --ssh --advertise-tags=tag:robot
   sudo tailscale set --auto-update=false
   ```
   Approve the node in the Tailscale admin console and confirm `tag:robot` and disabled key expiry.
4. **Firewall (`ufw`):** Scope SSH and mDNS to the LAN subnet (matching [pi-setup.md section 9](pi-setup.md#9-firewall)), plus optional bench-only USB-C fallback:
   ```bash
   sudo ufw default deny incoming
   sudo ufw default allow outgoing
   sudo ufw allow in on tailscale0
   sudo ufw allow from <lan-subnet> to any port 22 proto tcp
   sudo ufw allow from <lan-subnet> to any port 5353 proto udp
   sudo ufw allow from 192.168.55.0/24 to any port 22 proto tcp   # bench USB-C gadget fallback
   sudo ufw --force enable
   ```
5. **Time (`chrony`):** Check `chronyc tracking`. On the bench, `chrony` syncs to public NTP pools; when deployed alongside the Pi without internet, point `chrony` at the Pi's clock source ([PLAN "Observability"](../PLAN.md#observability-tenet-8)).

## 5. Optional: Ollama (local LLM/VLM benchmarking)

Ollama binds to `127.0.0.1:11434` by default (local only). To enable Flash Attention, Q8 KV cache (requires Flash Attention), and single-model residency in unified RAM, add `/etc/systemd/system/ollama.service.d/jetson-tune.conf`:

```ini
[Service]
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
```

Then `sudo systemctl daemon-reload && sudo systemctl restart ollama`.

## 6. Checks when done

- `df -h /` shows `/dev/nvme0n1p1` mounted as `/` and expanded.
- `nvpmodel -q` reports `MAXN_SUPER`.
- `apt-mark showhold` includes `nvidia-l4t-*`.
- `sudo sshd -T | grep -i -E '^(passwordauthentication|permitrootlogin)'` reports `no` for both; key SSH works.
- `tailscale status --json` shows `Tags: ["tag:robot"]`, `KeyExpiry: null`, and auto-update off; Tailscale SSH check mode works for `joey`.
- `sudo ufw status verbose` shows incoming denied, `tailscale0` allowed, and SSH/mDNS scoped to `<lan-subnet>`.
- `chronyc tracking` is synced.
- `nvcc --version` and `/usr/src/tensorrt/bin/trtexec --help` succeed.

## Sources

- NVIDIA Jetson Linux R36.5 Quick Start (Orin Nano Super NVMe/QSPI): https://docs.nvidia.com/jetson/archives/r36.5/DeveloperGuide/IN/QuickStart.html
- NVIDIA Jetson Orin Nano Dev Kit Carrier Board Hardware Layout (M.2 2280 ×4 / 2230 ×2, J14 recovery): https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html
- NVIDIA Jetson Linux R36.5 Power Management (`nvpmodel`, `jetson_clocks`): https://docs.nvidia.com/jetson/archives/r36.5/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html
- NVIDIA SDK Manager WSL2 notes: https://docs.nvidia.com/sdk-manager/wsl-systems/
- Ollama environment configuration: https://github.com/ollama/ollama/blob/main/envconfig/config.go

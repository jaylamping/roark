# Pi setup log

What was set up on the robot's Pi and when ([pi-setup.md](pi-setup.md) section 13). Newest first. No addresses, keys or
network names here: the repo is public.

## 2026-12-10: PREEMPT_RT default boot, CAN FD HAT bench, first runtime deploy

- **Default kernel switched to `PREEMPT_RT`:** backed up `/boot/firmware/config.txt` to `config.txt.before-robot-kernel`,
  added `kernel=kernel8_rt.img` ([pi-setup.md](pi-setup.md) section 3), and rebooted. Verified
  `6.18.60+rpt-rpi-v8-rt #1 SMP PREEMPT_RT Debian 1:6.18.60-1+rpt1 (2026-11-03) aarch64`, `throttled=0x0`, Active Cooler
  spinning under load (~2500 RPM, peak `58.7 °C`), and both `mcp251xfd` channels (`can0` on `spi0.0`, `can1` on `spi1.0`)
  probed cleanly with realtime SPI message pumps.
- **CAN interface bench:** ran `can-bench` (`e6732961d1e328b9c61a652bc54e147ca1adb6d0`) on the Waveshare 2-CH CAN FD HAT
  (`can0` ↔ `can1` loopback, 6 slots @ 250 Hz): 10-min quiet, 60 s bus-off short, 1-hour loaded soak, and 5-min loaded run
  with `kworker/R-spi*-mcp251xfd_wq` promoted to `SCHED_FIFO 85`. Results in
  [bench-results/can-interfaces/2026-12-10/README.md](bench-results/can-interfaces/2026-12-10/README.md); raw `ticks.csv`
  kept under `/var/lib/robot/can-bench/2026-12-10/`.
- **First release deployed:** installed CI's `pi-binaries` release `4c0eacbad41540724a08921377bd9737c10f585c` via
  `deploy/deploy.sh` into `/opt/robot/releases/<rev>` with atomic `/opt/robot/current` symlink, `/etc/robot/skeleton.yaml`,
  `systemd-networkd` `.link`/`.network` files (`can0` and `can1` `carrier configured`), `cpu-governor.service`,
  `candump@can0.service`, `candump@can1.service`, and `runtime.service` (`SCHED_FIFO 80`/`79`, memory locked, watchdog `1s`,
  nothing enabled).
- **Still not done:** NVMe drive + separate `/var/lib/robot` partition, wired Ethernet, `tag:agent` tailnet ACLs.

## 2026-11-13: reflash for the new stack

| | |
|---|---|
| Board | Raspberry Pi 5, Active Cooler, Waveshare 2-CH CAN FD HAT (MCP2518FD) on the header |
| Storage | SD card, 128 GB. No NVMe yet: `/var/lib/robot` is a folder on `/`, `BOOT_ORDER` left at `0xf461` |
| OS | Raspberry Pi OS Lite 64-bit, Debian 13 (trixie), image `2026-10-06-raspios-trixie-arm64-lite` |
| Kernel | `6.18.60+rpt-rpi-2712` after the one full-upgrade, then held |
| Bootloader | 2026/10/30 (was 2025/12/08), `PSU_MAX_CURRENT=5000` |
| Tailscale | 1.104.7, `tag:robot`, key expiry off, auto-update off |
| Hostname, user | `robot-pi`, `joey`; accounts `robot` and `agent` |
| Network | Wi-Fi |
| Set up with | `deploy/pi-setup.sh`, then `tailscale up` and a reboot by hand |

The old card (the legacy stack) was imaged whole before the wipe; the image and the files pulled from it are kept off
the repo.

**Checks after the reboot** (pi-setup.md "Checks when done"): `throttled=0x0`; no swap; `/` mounted `noatime`; kernel,
firmware and EEPROM packages held; password SSH refused, key SSH works; the Pi is on the tailnet as `tag:robot`;
`can0` (`spi0.0`) and `can1` (`spi1.0`) on driver `mcp251xfd`, 40 MHz clock, both reporting "MCP2518FD ... successfully
initialized", left down; `vcan` loaded; chrony synced; no failed units. `ufw status verbose`: active, incoming denied,
allowed in: everything on `tailscale0`, and SSH and mDNS from the LAN's IPv4 subnet, IPv6 link-local and the LAN's IPv6 /64.

**Different from pi-setup.md, or learned:**

- The customisation (hostname, user, key, Wi-Fi) went in as a cloud-init seed on the boot partition, which is how
  Raspberry Pi Imager does it for trixie images. The image was written raw and read back against its hash.
- `tag:robot` was not in the tailnet policy, so the first `tailscale up` failed with "requested tags [tag:robot] are
  invalid or not permitted". Section 8 now says to add it first.
- With `tailscale up --ssh`, SSH over the tailnet is refused until the policy has an `ssh` rule for `tag:robot`; plain
  OpenSSH to the tailnet address is refused too, because Tailscale answers port 22 there.
- The firewall needs mDNS (UDP 5353) from the LAN, or `robot-pi.local` stops resolving. The script and section 9 have it.
- The script's SSH rule for IPv6 names the LAN's current prefix, which the ISP can change. Then SSH over global IPv6
  is refused until the script is run again (a second run leaves the packages alone); IPv4, link-local and the tailnet are unaffected.
- A cable from the Pi straight to a PC gives no address without connection sharing on the PC. Use the router or a switch.
- The Wi-Fi link dropped for short spells during setup. Wired Ethernet is the plan for the robot.
- `can-bench` was not installed by the script (no binary beside it). It was installed afterwards from CI's `pi-binaries`
  artifact, checksum checked, and has not been given a bus.
- The script that ran is the one at 6a516b6. Later changes to it (the `agent` sudoers file, `00-robot.conf` for sshd, the
  once-only upgrade, the file writes by rename) have not run on a Pi; the sudoers file and `00-robot.conf` were
  put in by hand afterwards, and `sshd -T` shows passwords and root logins off.
- `systemd-networkd` is not enabled: `deploy/` has no `.link` or `.network` files for the buses yet, so the bus names
  follow probe order (`can0` on `spi0.0`, `can1` on `spi1.0` on this boot).

**Added after setup, 2026-11-13:** the RT kernel packages `linux-image-rpi-v8-rt`, `linux-base-rpi-v8-rt`,
`linux-image-6.18.60+rpt-rpi-v8-rt` and `linux-base-6.18.60+rpt-rpi-v8-rt` (1:6.18.60-1+rpt1), installed for the
[kernel comparison](bench-results/realtime/2026-11-13-kernel-compare/README.md) and held. They put `kernel8_rt.img` and
`initramfs8_rt` on the boot partition. The default boot is unchanged: the stock kernel, with no `kernel=` line in
`config.txt`.

**Realtime baseline:** [bench-results/realtime/2026-11-13](bench-results/realtime/2026-11-13/README.md). One hour of
`cyclictest` under `stress-ng`, stock kernel, governor `performance`: worst latency 294 µs, peak 62 °C, no throttling.

A first run that morning does not count: the cooler's fan was not turning (0 RPM while the kernel drove it), the Pi
reached 81 °C and throttled, and the worst latency was 614 µs. Nothing in software was stopping the fan; it turned again
after the board was handled and power-cycled, and the exact fault was not recorded. The CAN HAT then failed to answer on
the next boot ("Failed to detect MCP251xFD" on both channels) until it was refitted on the header.
After any work on the board, check the fan's RPM and both `mcp251xfd` lines in `dmesg`.

**Not done yet:** the NVMe drive, wired Ethernet, the `tag:agent` rules in the
tailnet policy (remote-access.md section 2).

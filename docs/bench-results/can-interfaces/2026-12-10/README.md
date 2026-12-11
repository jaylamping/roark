# CAN interface bench: Waveshare 2-CH CAN FD HAT (MCP2518FD), 2026-12-10

Procedure: [docs/can-interface-comparison.md](../../../can-interface-comparison.md) (PLAN item 5).

## Setup

| | |
|---|---|
| Board | Raspberry Pi 5 (4 GB), Active Cooler, Waveshare 2-CH Isolated CAN FD HAT (MCP2518FD + MCP2562FD) |
| Kernel | `6.18.60+rpt-rpi-v8-rt #1 SMP PREEMPT_RT Debian 1:6.18.60-1+rpt1 (2026-11-03) aarch64` |
| Driver | `mcp251xfd` (`can0` on `spi0.0`, `can1` on `spi1.0`, 40 MHz clock, hardware timestamps `yes`) |
| Link settings | `bitrate 1000000 sample-point 0.75`, `restart-ms 0`, `txqueuelen 10` |
| Bus wiring | Short twisted pair `can0` ↔ `can1` (`H`, `L`, `GND`), both 120 Ω jumpers on, no drives connected |
| `can-bench` build | `e6732961d1e328b9c61a652bc54e147ca1adb6d0` |
| Governor | `performance` on all cores |
| Raw `ticks.csv` location | On `robot-pi` under `/var/lib/robot/can-bench/2026-12-10/` |

Responder ran on `can0` (`chrt -f 80 taskset -c 2`), host on `can1` (`chrt -f 80 taskset -c 3`), at 250 Hz, 6 slots (12 frames per tick), 60 % collect deadline (`2400 µs`), `1000 µs` send window. Loaded runs used `taskset -c 0-1 stress-ng --vm 2 --vm-bytes 50% --cpu 2`.

## Summary

| Run | Duration | Wake late p50 / p99.9 / max (µs) | Round trip p50 / p99.9 / max (µs) | By 2400 µs deadline | Missing / late | Kernel errors / drops / overruns | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| `mcp2518fd-6slot-quiet` | 10 min | 3 / 7 / 1106 | 1944 / 2283 / 2374 | 99.9986 % | 0 / 0 | 0 / 0 / 0 | FAIL (1 wake past send window; SD flush) |
| `mcp2518fd-busoff` | 60 s | 2 / 6 / 32 | 1927 / 2294 / 2319 | 29.06 % (shorted) | — | 0 / 0 / 0 (restarts 0) | Expected BUS-OFF latch |
| `mcp2518fd-6slot-loaded` | 1 h | 6 / 47 / 2676 | 2094 / 2872 / 3605 | 96.5401 % | 18640 / 18640 | 0 / 0 / 0 | FAIL (deadline, late, 9 wakes) |
| `mcp2518fd-6slot-loaded-rtwq` | 5 min | 5 / 51 / 498 | 1655 / 3147 / 3779 | 94.1853 % | 568 / 568 | 0 / 0 / 0 | FAIL (deadline, late) |

Thermals during the 1-hour loaded soak ([temp-fan-loaded.txt](temp-fan-loaded.txt)): peak `58.7 °C`, fan steady ~`2500 RPM`, `throttled=0x0` throughout.

## Findings

1. **Zero packet loss across ~6 million frames.** Across the 10-minute quiet run (900k frames), 1-hour loaded soak (5.4M frames) and 5-minute RT-workqueue run (450k frames), kernel counters showed **0 RX errors, 0 dropped, 0 `over_errors`, 0 error frames and 0 TX queue full**. Every late reply still arrived (`missing == late`). The MCP2518FD's 2 KB FIFO eliminates the MCP2515 drop mode.
2. **Clean BUS-OFF latch with no self-restart.** Shorting `CAN_H` to `CAN_L` for ~2 s at ~20 s logged `error frames 2, bus-off 1, restarts 0` and left both `can0` and `can1` in `can state BUS-OFF (berr-counter tx 256 rx 0) restart-ms 0` until reset with `ip link set ... down/up`.
3. **SD-card writeback stalled `can-bench`'s inline CSV writer.** In the quiet run, `ticks.csv` was written directly to `/var/lib/robot` (SD card). The only two wake spikes occurred at tick 60,947 (`915 µs`, ~4.0 MB) and tick 121,423 (`1106 µs`, ~8.0 MB); every other tick had `p99.9 = 7 µs` and `max` round trip `2374 µs`. Writing `ticks.csv` to `/dev/shm` during the run eliminated those stalls (`max = 32 µs` in the 60 s run, `max = 498 µs` in the 5-min loaded run). The real `runtime` never writes to disk on a realtime thread.
4. **`mcp251xfd` TX workqueues default to `SCHED_OTHER` (`TS`).** On `PREEMPT_RT`, `kworker/R-spi0.0-mcp251xfd_wq` and `kworker/R-spi1.0-mcp251xfd_wq` ran at normal `TS` priority on cores 0 and 1 alongside `stress-ng`. Promoting them and the four `irq/*spi*` threads to `SCHED_FIFO 85` cut loaded median round trip by `439 µs` (`2094 → 1655 µs`) and kept wake jitter under `500 µs` (`0` wakes past send window).
5. **Loaded tail on 6-slot self-loopback.** Even with `mcp251xfd_wq` at `FF 85`, `p99.9` round trip reached `3147 µs` under `stress-ng --vm`. Two contributors remain to evaluate:
   - `spi0` and `spi1` message-pump threads stayed at `FF 50` (below `can-bench`'s `FF 80`), and RP1 SPI interrupts (`irq/118`, `irq/119`) stayed on core 0.
   - Self-loopback on one Pi doubles SPI traffic: 6 slots = 12 frames = 24 SPI transactions per 4 ms tick through one RP1 PCIe bridge. Real drives answer in MCU hardware without a second SPI HAT on the Pi, and the arm buses carry 5 slots.

## Files

- [identify.txt](identify.txt): `uname -a`, `ip -details link show` for `can0`/`can1`, `dmesg | grep -i mcp251`, and `/sys/class/net/can*/device`
- [mcp2518fd-6slot-quiet-summary.txt](mcp2518fd-6slot-quiet-summary.txt): 10-minute quiet run summary
- [mcp2518fd-busoff-summary.txt](mcp2518fd-busoff-summary.txt): 60-second bus-off short test summary
- [mcp2518fd-6slot-loaded-summary.txt](mcp2518fd-6slot-loaded-summary.txt): 1-hour loaded soak summary
- [mcp2518fd-6slot-loaded-rtwq-summary.txt](mcp2518fd-6slot-loaded-rtwq-summary.txt): 5-minute loaded run with RT `mcp251xfd_wq`
- [temp-fan-loaded.txt](temp-fan-loaded.txt), [stress-ng-loaded.txt](stress-ng-loaded.txt): 1-hour thermal/fan/throttle log and `stress-ng` output

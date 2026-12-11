# Milestone 1 bench verification: 3 loose drives on `can1` (2026-12-11)

Bench bring-up and safety proofs for PLAN Milestone 1 items (b), (c), (d), and (e) on real RobStride actuators.

## Setup

| | |
|---|---|
| Host | `robot-pi` (Raspberry Pi 5, 4 GB, Active Cooler, `6.18.60+rpt-rpi-v8-rt #1 SMP PREEMPT_RT`) |
| CAN interface | Waveshare 2-CH Isolated CAN FD HAT (`mcp251xfd`), `can1` (`spi1.0`), 1 Mbit/s, sample point 0.75, `restart-ms 0`, `txqueuelen 10`, 120 Ω at both ends |
| Runtime build | `164fd9257907f9bd9ea5328c5a4c6286f2f5f0a0` (`SCHED_FIFO 80`/`79`, memory locked, 250 Hz, watchdog 1 s) |
| Skeleton | `/etc/robot/skeleton.yaml` (`sha256 939509ca20133306ace3b9673925b3e335ae151215fc9fb4f742bd284faea007`, `bench_24v` `[22.0, 26.0] V`) |
| Drives on `can1` | `id 11` `left_shoulder_pitch` (RS03, UID `457b30020c323817`, moved `1 -> 11`); `id 12` `left_shoulder_roll` (RS03, UID `a74030020c343701`, moved `8 -> 12`); `id 13` `left_upper_arm_yaw` (RS02, UID `6069302110703015`, moved `127 -> 13`) |
| Supply | 24 V bench supply (read back `24.25 V`), loose drives on pad, commissioning caps (zero gains / zero torque MIT hold) |
| Raw `candump` archive | On `robot-pi` under `/var/lib/robot/bench-soak/2026-12-11/active-3drive-60s.candump.log` |

## Results

### 1. Milestone 1(b): scan, set-ID, preflight, and live safety refusals

- `robot-cli scan can1` discovered all three drives cleanly with zero collisions; `set-id` moved them to `11`, `12`, `13` and confirmed each UID alone at its new ID.
- Preflight refused `enable` when `skeleton.yaml` was `bench_48v` (`Vbus { read: 24.25 V, window: [44.0, 52.0] }`).
- With `bench_24v` and all three UIDs recorded in `config/skeleton.yaml`, `robot-cli enable left_shoulder_pitch left_shoulder_roll left_upper_arm_yaw` passed preflight (`host.identity`, VBUS, damper `0`, `canTimeout = 1000` write + post-Run readback, commissioning caps) and enabled all three together.
- While active, `runtime` refused double-enable (`Busy`), `scan` (`BusNotIdle`), `set-id` (`BusNotIdle`), and wrong `skeleton_sha256` (`SkeletonMismatch`).

### 2. Milestone 1(c): 3-drive 250 Hz latency & jitter (60 s active soak, 45,000 MIT round-trips)

Measured from `candump -L -x can1` with all three drives enabled at 250 Hz (`4000 µs` period, `2400 µs` collect deadline):

| Drive | Samples | RTT p50 (µs) | RTT p99 (µs) | RTT p99.9 (µs) | RTT max (µs) | TX period jitter p99 / max (µs) |
|---|---:|---:|---:|---:|---:|---:|
| `id 11` (`left_shoulder_pitch`, RS03) | 15,000 | 578 | 851 | 857 | 878 | 11 / 181 |
| `id 12` (`left_shoulder_roll`, RS03) | 15,000 | 431 | 576 | 692 | 719 | 145 / 566 |
| `id 13` (`left_upper_arm_yaw`, RS02) | 15,000 | 431 | 593 | 606 | 629 | 281 / 568 |

- **45,000 / 45,000 (100.0000 %)** answered; `0` unmatched RX, `0` unanswered, `0` kernel RX/TX errors or drops, `berr-counter tx 0 rx 0` (`ERROR-ACTIVE`).
- Drive temperatures stayed `22–23 °C`.

### 3. Milestone 1(c): 1-hour idle soak (`2026-12-11T10:52:49Z` to `2026-12-11T11:52:50Z`)

- `runtime.service` ran 900,296 ticks at 250 Hz (`tick 286,743 -> 1,187,039`) with all three drives powered and idle on `can1`.
- **0 error frames, 0 RX dropped/overruns, 0 TX errors, `bus_off=false`, `berr-counter tx 0 rx 0` (`ERROR-ACTIVE`)** across all 12 5-minute samples ([soak-1h-samples.txt](soak-1h-samples.txt)), [soak-1h-before.txt](soak-1h-before.txt), and [soak-1h-after.txt](soak-1h-after.txt).
- `robot-cli scan can1` returned all three drives (`11`, `12`, `13`) identically before and after the hour.
- `throttled=0x0` throughout; Pi temp `47.2–48.8 °C`.

### 4. Milestone 1(d): `kill -9` while enabled (1-drive and 3-drive)

- Sending `kill -9` to `runtime` while all three drives were enabled dropped the drives limp via `canTimeout = 1000` (50 ms).
- `ExecStopPost` (`robot-cli disable`) sent `Disable` (fault-clear unset) and `active reporting off` (type 24) to all three drives, confirmed in `candump`:
  - `id 11`: `stopped; 1 Disables, Reset read at 1.1 ms, 1 reporting off, last at 55.4 ms`
  - `id 12`: `stopped; 1 Disables, Reset read at 1.1 ms, 1 reporting off, last at 55.4 ms`
  - `id 13` (RS02): `stopped; 6 Disables, Reset read at 21.4 ms, 1 reporting off, last at 75.7 ms`
- `systemd` restarted `runtime.service` 2 s later with `limb left_arm (can1): idle` and nothing enabled.

### 5. Milestone 1(e): power-cycle while enabled & encoder repeatability

- Cutting 24 V while `left_shoulder_pitch` was enabled tripped `DriveFault { slot: 0 }` (undervoltage) and latched `left_arm` into `stopped`. After restoring 24 V, `enable` was refused until `robot-cli clear left_arm`, after which full preflight re-ran and enabled cleanly.
- Raw encoder position repeatability across a full 24 V power cycle (pre-`Set Zero`, PLAN item 1 threshold `< 0.5°` / `0.0087 rad`):
  - `id 11` (RS03): `-0.078 -> -0.075 rad` (`0.003 rad` / `0.17°`)
  - `id 12` (RS03): `+1.443 -> +1.441 rad` (`0.002 rad` / `0.11°`)
  - `id 13` (RS02): `+3.038 -> +3.038 rad` (`0.000 rad` / `0.00°`)

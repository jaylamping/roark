# Jetson `api` client and telemetry recorder

Python client for the Pi `runtime`'s local Unix-domain `api` socket (`crates/api`) and a time-synced MCAP session recorder for Jetson-side perception, voice, VLM, and VLA workloads.

## What it does

- **`api_client.py`:** Speaks the exact newline-delimited JSON protocol of `crates/api` (`MAX_LINE_BYTES = 65536`, explicit deadlines, strict request/response `id` matching, `skeleton_sha256` on mutating requests, omitted on `status` and `stop`).
- **`telemetry.py`:** Writes `<base_dir>/<UTC>/session.json` (linked to the Pi's `session_dir`, `skeleton_sha256`, and `chronyc tracking`) and `jetson.mcap` (standard MCAP, JSON message encoding) stamped on `chrony`-disciplined `CLOCK_REALTIME` so Jetson and Pi MCAP files open aligned in Foxglove.

## Must never

- Open a CAN socket or talk directly to drives (tenet 5).
- Send raw joint targets to drives; every target a drive receives is computed by `control` on the Pi ([architecture.md](../../conventions/architecture.md)).
- Expose an unauthenticated TCP motion port on the Pi ([remote-access.md](../../conventions/remote-access.md)).

## Connecting the Jetson to the Pi over direct Ethernet

1. **Clock sync (`chrony`, tenet 8):** Configure the Pi to serve NTP over the dedicated point-to-point Ethernet interface (`allow <jetson-eth-ip>/32`, `local stratum 10`, UDP 123 allowed on that interface only) and point the Jetson's `chrony` at `<pi-eth-ip>` (`iburst minpoll 2 maxpoll 4 prefer`). Both boards stay sub-millisecond aligned even offline.
2. **Socket forwarding:** Forward `/run/robot/api.sock` from the Pi to a local Unix socket on the Jetson over SSH on the dedicated Ethernet link:

```bash
ssh -N -L /tmp/robot-api.sock:/run/robot/api.sock <user>@<pi-eth-host>
```

3. **Read-only status check and MCAP recording:**

```bash
python3 -m tools.jetson --socket /tmp/robot-api.sock status --poll-hz 20 --count 50 --record-dir /var/lib/robot/jetson-sessions
```

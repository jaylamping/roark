# Jetson deployment templates

Repeatable config templates for pairing the Jetson Orin Nano with the Pi 5 over a dedicated point-to-point gigabit Ethernet link:

- **`10-robot-eth-pi.conf.example`** and **`10-robot-eth-jetson.conf.example`:** `chrony` drop-ins so the Jetson disciplines its clock directly from the Pi (even offline, tenet 8).
- **`robot-api-tunnel.service`** and **`jetson-eth.env.example`:** unprivileged systemd unit (`User=robot-jetson`, `Group=robot`, `UMask=0007`) that forwards the Pi's `/run/robot/api.sock` to `/run/robot/api.sock` on the Jetson over SSH on the dedicated Ethernet link, without exposing an unauthenticated TCP port ([remote-access.md](../../conventions/remote-access.md)).

## Mandatory security prerequisite on the Pi

Before enabling this tunnel, **configure `--operator-uid <human-operator-uid>` on the Pi's `runtime.service`** (different from `PI_SSH_USER`'s UID on the Pi). When `--operator-uid` is omitted, `bins/runtime` authorizes every peer UID for `enable` and `clear`. With `--operator-uid` set to the human operator's UID, the Pi's `api` server refuses `enable` and `clear` from the Jetson tunnel identity with `RefusalCode::Unauthorized` while still allowing read-only `status` and `stop`. Verify that `enable` and `clear` return `unauthorized` from the Jetson before relying on the tunnel.

## Install summary

1. Configure a dedicated `/30` point-to-point Ethernet link between Pi and Jetson with `ipv4.never-default yes` (so Wi-Fi and Tailscale routes stay untouched).
2. Install the two `chrony` drop-ins at `/etc/chrony/conf.d/10-robot-eth.conf`, allow TCP 22 and UDP 123 from the Jetson's Ethernet IP on the Pi's `eth0` in `ufw`, and restart `chrony` on both boards. Verify source selection with `chronyc sources` (`^*` locked to the Pi) and measure offset/uncertainty with `chronyc tracking` (`System time` and `RMS offset`).
3. Create the `robot` group and unprivileged `robot-jetson` user on both boards, add Jetson inference users to group `robot`, and generate a dedicated SSH keypair on the Jetson (never copy an operator's personal key onto the robot). Authorize the key on the Pi for `robot-jetson`.
4. Pin the verified Pi SSH host key in `/etc/robot/known_hosts` (readable by `robot-jetson`; required because `robot-api-tunnel.service` runs with `BatchMode=yes` and `StrictHostKeyChecking=yes`).
5. Populate `/etc/robot/jetson-eth.env` from `jetson-eth.env.example` (`chown root:robot`, `chmod 0640`), install `robot-api-tunnel.service` to `/etc/systemd/system/`, and enable it:

```bash
sudo mkdir -p /var/lib/robot/jetson-sessions
sudo chown root:robot /var/lib/robot/jetson-sessions
sudo chmod 0770 /var/lib/robot/jetson-sessions
sudo systemctl daemon-reload
sudo systemctl enable --now robot-api-tunnel.service
```

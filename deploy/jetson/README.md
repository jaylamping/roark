# Jetson deployment templates

Repeatable config templates for pairing the Jetson Orin Nano with the Pi 5 over a dedicated point-to-point gigabit Ethernet link:

- **`10-robot-eth-pi.conf.example`** and **`10-robot-eth-jetson.conf.example`:** `chrony` drop-ins so the Jetson disciplines its clock directly from the Pi (`<1 ms` alignment even offline, tenet 8).
- **`robot-api-tunnel.service`** and **`jetson-eth.env.example`:** systemd unit that forwards the Pi's `/run/robot/api.sock` to `/run/robot/api.sock` on the Jetson over SSH on the dedicated Ethernet link, keeping motion authority on the Pi without exposing an unauthenticated TCP port ([remote-access.md](../../conventions/remote-access.md)).

## Install summary

1. Configure a dedicated `/30` point-to-point Ethernet link between Pi and Jetson with `ipv4.never-default yes` (so Wi-Fi and Tailscale routes stay untouched).
2. Install the two `chrony` drop-ins at `/etc/chrony/conf.d/10-robot-eth.conf`, allow TCP 22 and UDP 123 from the Jetson's Ethernet IP on the Pi's `eth0` in `ufw`, and restart `chrony` on both boards. Verify with `chronyc sources` on the Jetson (`^*` locked to the Pi).
3. Create a dedicated SSH keypair on the Jetson (never copy an operator's personal key onto the robot), authorize it on the Pi for socket forwarding, populate `/etc/robot/jetson-eth.env` from `jetson-eth.env.example`, install `robot-api-tunnel.service` to `/etc/systemd/system/`, and enable it:

```bash
sudo mkdir -p /var/lib/robot/jetson-sessions
sudo systemctl daemon-reload
sudo systemctl enable --now robot-api-tunnel.service
```

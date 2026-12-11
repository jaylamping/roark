# Hand and P1 Forearm Architecture Study (2026-12-11)

Pinned commit: 435b5177772821f83fc06134c61edbebc3e69edd

## Summary

Architecture trade study for Roark's anthropomorphic 5-finger hands, 2-DOF parallel wrist, and proximal-`RS00` forearm redesign (5'0" / `1,524 mm` scale, `210 mm` forearm, `RS02` elbow `6 N.m` continuous, 1 Mbps CAN 2.0B at `250 Hz`).

### Decisions locked

1. **Forearm yaw relocation — Option P1 (`2x 6713-2RS` coaxial around static `RS00`):**
   - Moves `RS00` to `Y = 76.0..128.1 mm` with twin coaxial `6713-2RS` (`65x80x7 mm`, `26 mm` span) and a `Y = 68 mm` `6x M3` swappable lower-forearm cartridge flange.
   - Keeps locked PR #109 upper arm and Matte-Black elbow discs untouched while opening an **`83 mm` (`~300 cm³`)** rotating lower-forearm actuator bay.
   - See [forearm_requirements.md](../../../forearm/forearm_requirements.md).
2. **Actuator ecosystem — All-Feetech `HLS` behind one CAN bridge node:**
   - `6x Feetech HLS3606M-C002` (fingers + 2-DoF thumb) + `2x Feetech HLS3915M-C001` (2-DOF parallel differential wrist), both with hardware constant-force mode and magnetic encoders, driven by one `48 V -> 12 V / 6 V` + CAN 2.0B forearm PCB (`can0` ID `6` / `can1` ID `16`, keeping each arm at **6 CAN nodes** / `56 %` bus load at `250 Hz`).
3. **Layout 2A — All 8 servos in P1 forearm, ultra-slim motor-free rigid 4-bar hand:**
   - `6x Ø1.6 mm` PTFE micro-Bowden sheaths cross the hollow 2-DOF U-joint wrist (decoupling wrist pitch/roll from finger curl with `~5 %` friction loss) and terminate at floating MCP drive levers inside a `19 mm`-thick, `~175 g` palm.
   - Rigid spring-preloaded underactuated 4-bar linkages inside the fingers eliminate fingertip tendon stringing while preserving adaptive object wrap.
   - Verified 4-bar synthesis (`mu_min = 44.5 deg` Loop 1, `60.9 deg` Loop 2): [solve_4bar.py](../../../scripts/hand/solve_4bar.py).
   - Full spec and Phase 1 bench rig gate: [hand_requirements.md](../../../hand/hand_requirements.md).

## Concept renders and SolidWorks verification

- **Forearm P1 vs. P2 X-Ray Packaging:** [forearm_p1_vs_p2_xray.jpg](forearm_p1_vs_p2_xray.jpg)
- **Forearm P1 vs. P2 North Star Exterior:** [forearm_p1_vs_p2_exterior.jpg](forearm_p1_vs_p2_exterior.jpg)
- **Layout 2A Forearm, 2-DOF Wrist, and Ultra-Slim Hand (Exterior & X-Ray):** [layout_2a_hand_wrist.jpg](layout_2a_hand_wrist.jpg)
- **Option P1 Forearm Real SolidWorks STLs (7 parts, 349.3 g solid PET-GF15):** [forearm_p1_stl_renders.png](forearm_p1_stl_renders.png)
- **Phase 1 Single-Finger + 60 deg Bowden Bench Rig Real SolidWorks STLs (9 parts, 17.7 g finger):** [phase1_rig_renders.png](phase1_rig_renders.png)
- **Option P1 5 kg + 14 N.m SolidWorks FEA Results (min Bulk SF 2.96, min Layer SF 9.58, all PASS):** [fea_p1_results.json](fea_p1_results.json)

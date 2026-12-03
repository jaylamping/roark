# How this stack compares with current humanoid practice

**Status:** survey of published practice and standards as of 2026-12-02, read against `main` at 6a80410. This page
records what the field does and what it means in numbers for this stack. The decisions it raises are in
[PLAN, Open with Joey](../PLAN.md#open-with-joey) items 4, 9, 16 and 17 to 21.

## Summary

From the CAN wire up to the stop latch, this stack matches what working humanoid labs ship, and in places it goes
further than any published open platform. The timing model (one 1 Mbps CAN bus per limb, a 250 Hz tick, the PD law inside
the drive) is close to identical to Berkeley Humanoid Lite's. The layered safety, fault injection and recording are more
thorough than what full-size research deployments describe.

Above the bus there is little yet: no robot model in this repo, a per-joint simulated plant, no control mode beyond a
slack hold, and no path for a learned policy. That is tenet 4 at work. The actuator test stand (PLAN item 7) is aimed
where current sim-to-real research says to aim.

One finding conflicts with the plan. Every stop here ends with the drives limp. That is right for an arm resting on a
pad, and wrong for a robot that balances: recent deployment reports and the draft ISO standard for dynamically stable
robots treat a power-cut stop on a balancing robot as a hazard in its own right (Open with Joey 16 and 17).

## What the field does

### Joint control: a slow policy over a fast drive PD

Learned humanoid controllers split the work in two. A policy at tens of hertz sends joint position targets, and a PD
law inside each drive turns them into torque at a much higher rate. The MIT-mode frame this stack already sends carries
exactly that command (target position and velocity, kp, kd, feed-forward torque).

| Platform | Policy rate | Where PD runs | Joint bus | Source |
|---|---|---|---|---|
| Berkeley Humanoid Lite | 25 Hz | Drive | Four 1 Mbps CAN 2.0 buses, one per limb, through USB adapters; actuator traffic at 250 Hz | [Chi 2025](https://doi.org/10.15607/rss.2025.xxi.062) |
| Booster T1 (Booster Gym) | 50 Hz | Motor driver; velocity and feed-forward targets zero | Not stated | [Wang 2025](https://doi.org/10.48550/arXiv.2506.15132) |
| Arcadian | 50 Hz | Drive (PD with feed-forward) | CAN FD, two USB adapters (arms; legs and waist) | [Shen 2026](https://doi.org/10.48550/arXiv.2611.29868) |
| Agility Digit | 50 Hz | 1 kHz joint PD | Not stated | [Radosavovic 2024](https://doi.org/10.1126/scirobotics.adi9579) (not read in full) |
| Unitree H1-2 | 50 to 67 Hz balance controller | Motor firmware at 500 Hz | Vendor | [Conway 2026](https://doi.org/10.48550/arXiv.2611.15928) |

Higher-end research robots, such as the original Berkeley Humanoid (the lab's robot before the Lite), use EtherCAT
instead of CAN. Nothing in the policy
rates above asks for more than one classic CAN bus per limb can carry at 250 Hz.

### Stopping a robot that balances

The most detailed account of runtime safety on a full-size humanoid, an open ROS 2 stack for the Unitree H1-2
([Conway 2026](https://doi.org/10.48550/arXiv.2611.15928)), routes every joint command through an independent process
that enforces position, velocity and torque limits at 90 % of the vendor's figures, stops on a stale state estimate or
a lost heartbeat, and polls a wired e-stop. Its findings:

- Its e-stop is IEC 60204-1 Category 0 (torque off). Pressed on a standing robot, it removes balance control and the
  70 kg robot falls, releasing about 600 J into whatever it hits first.
- The safety layer's own limits trigger the same stop. An elbow torque cap chosen for manipulation was exceeded by
  footstrike spikes during walking, with the arm touching nothing, which would have cut torque to the legs mid-stride.
- Limits and stop behaviour therefore have to be designed together. The authors propose a ladder: freeze the task while
  the balance controller keeps running; a controlled descent when the hazard is the base; damping as the last level; a
  power cut only once the robot is restrained or on the ground. Until then, a tether or hoist.

Other work points the same way. A humanoid e-stop has to run a fallback controller toward a minimum-risk posture, and a
learned monitor can say whether that fallback will still succeed from the current state
([Sun 2026](https://doi.org/10.48550/arXiv.2603.22703)). In one simulation study, always damping produced catastrophic
contacts in 5.4 % of episodes against 1.4 to 1.7 % when a stop was attempted, as reported by Conway et al.
([Long 2026](https://doi.org/10.48550/arXiv.2609.02358) (not read in full)). Unitree's own reinforcement-learning
deployment falls back to a damping-only state (kp zero) on any safety violation, rather than cutting torque.

Standards: ISO/CD 25785-1, a committee draft, is the first ISO safety standard written for industrial mobile robots with
actively controlled stability, bipeds included; robots outside industrial settings fall under ISO 13482. Conway et al.
name it as the natural place for a stop hierarchy. The IEEE Humanoid Study Group named physical stability its top
humanoid safety concern.

### Simulation and actuator identification

The usual route to humanoid locomotion is reinforcement learning in massively parallel simulation, with domain
randomization and an identified actuator model, checked in a second simulator before hardware
([Ha 2025](https://doi.org/10.1177/02783649241312698) (not read in full);
[Gu 2026](https://doi.org/10.1126/scirobotics.aed3973) (not read in full)). Booster trains in Isaac Gym, checks in MuJoCo
and Webots, and randomizes link masses, joint friction and damping, and 0 to 20 ms of command latency. Arcadian trains in
Isaac Lab and verifies both its locomotion policy and its arm teleoperation in MuJoCo before the robot.

Actuator identification has two lines. The actuator network of [Hwangbo 2019](https://doi.org/10.1126/scirobotics.aau5872)
(not read in full) learns a black-box model from excitation data, which is what marengo's
[sim-to-real-loop.md](https://github.com/jaylamping/marengo/blob/main/hardware/docs/sim-to-real-loop.md) section 2.3
designs T6 for. Parametric fits are the other: PACE identifies per-joint armature, viscous damping, Coulomb friction and
encoder bias, plus one global delay, from 20 to 60 s chirps on a robot whose base is held in the air, using encoders
only and fitting with CMA-ES against parallel simulated rollouts
([Bjelonic 2026](https://doi.org/10.1177/02783649261459628)). Arcadian fits armature, Coulomb and viscous friction per
motor model on a dynamometer. Both write their results straight into the simulator's joint parameters, as PLAN item 7's
output already intends.

### Above the whole-body controller

The stack the field is converging on puts a vision-language model at about 10 Hz over an action model at about 120 Hz
([NVIDIA 2025](https://doi.org/10.48550/arXiv.2503.14734) (not read in full)), which commands a learned whole-body
controller that takes root velocities, keypoints or joint goals
([He 2024](https://doi.org/10.48550/arXiv.2410.21229) (not read in full);
[Liao 2025](https://doi.org/10.48550/arXiv.2508.08241) (not read in full)). Manipulation data comes from teleoperation
([Ze 2025](https://doi.org/10.48550/arXiv.2505.02833) (not read in full); Arcadian's VR arms, tracked with differential
inverse kinematics and gravity feed-forward from the arm's URDF). This stack's map already has off-Pi clients send goals,
with every joint target computed on the Pi, which is the same seam.

### Realtime Linux

PREEMPT_RT has been in mainline Linux since 6.12. The measured numbers for this Pi are in
[the kernel comparison](bench-results/realtime/2026-11-13-kernel-compare/README.md) and PLAN item 3.

## This stack against it

| Area | The field | This stack | Match |
|---|---|---|---|
| Joint control split | Policy at about 50 Hz, PD in the drive | 250 Hz tick sending MIT frames; only a zero-gain hold so far | Matches |
| Joint bus | 1 Mbps CAN per limb (low cost), CAN FD, EtherCAT (high end) | Classic 1 Mbps CAN, one bus per limb, 250 Hz | Matches its class; 250 Hz is the ceiling (below) |
| Realtime OS | PREEMPT_RT | Measured on the Pi; kernel choice open (Open with Joey 9); SCHED_FIFO and `mlockall` not in `runtime` yet | Half done |
| Low-level safety | Independent safety layer: limits, stale state, heartbeat, wired e-stop | Drive timeout and caps, host rules with stable IDs, the independent `ExecStopPost` disable, no bypasses | Further than published |
| Stop behaviour | Moving from power-cut stops to a ladder ending in damping | Every stop is a Disable (limp) | Conflicts for legs |
| Simulation | Train in Isaac Lab or MuJoCo; sim-to-sim before hardware | `sim-drive`'s per-joint plant on `vcan`; no model file in this repo | Not started |
| Actuator identification | Armature, friction, bias and delay fitted from logged motion | Test stand T1 to T6 planned (item 7) | Aimed right, not built |
| Learning and autonomy | Learned whole-body controller under an action model; teleoperation for data | Not started; goals, not joint targets, from off-Pi clients | Seam matches |
| Recording | MCAP, Foxglove | MCAP per session, `candump` black box, skeleton hash and git revision | Further than published |
| Testing | Simulation in the loop | Fault injection against simulated drives on `vcan` in CI, codec vectors over every 16-bit code | Further at the low level |
| Middleware | ROS 2 on most open platforms | Plain Rust threads and lock-free rings | Chosen difference |

The Berkeley Humanoid Lite paper describes no watchdog or safety layer. The H1-2 stack has the host-side checks this
stack has, but neither the drive-side host-loss timeout read back before every enable nor a disable that runs after the
controller dies.

## CAN capacity at 1 Mbps

RobStride drives use classic CAN 2.0B with 29-bit identifiers at 1 Mbps. Each tick, each drive takes one MIT command and
one status reply. An extended frame with 8 data bytes is 131 bits before bit stuffing and at most 160 bits after
worst-case stuffing. The load figures add one slow parameter exchange per tick. Computed 2026-12-02 from the frame
format; adapter and driver latency are not included (that is what `can-bench` measures, item 5).

| Tick rate | Drives per bus | Bus load, no stuffing | Bus load, worst stuffing |
|---|---|---|---|
| 250 Hz | 5 | 39.3 % | 48.0 % |
| 250 Hz | 6 | 45.9 % | 56.0 % |
| 250 Hz | 7 | 52.4 % | 64.0 % |
| 250 Hz | 8 | 59.0 % | 72.0 % |
| 500 Hz | 5 | 78.6 % | 96.0 % |
| 500 Hz | 6 | 91.7 % | 112.0 % |
| 1000 Hz | 5 | 157.2 % | 192.0 % |

At 250 Hz the collect deadline is 2,400 µs after the scheduled tick start (`can::Timing::at_hz`, 60 % of the period). The
motion exchange alone takes 1,572 to 1,920 µs of wire time with six drives, 1,834 to 2,240 µs with seven and 2,096 to
2,560 µs with eight. Adding each kernel's measured worst wake from the kernel comparison, the latest a reply can arrive is:

| Drives per bus | Stock kernel | Stock, isolated cores | RT kernel | RT, isolated cores |
|---|---|---|---|---|
| 5 | 2,276 µs, fits | 1,853 µs, fits | 1,716 µs, fits | 1,758 µs, fits |
| 6 | 2,596 µs, misses | 2,173 µs, fits | 2,036 µs, fits | 2,078 µs, fits |
| 7 | 2,916 µs, misses | 2,493 µs, misses | 2,356 µs, fits | 2,398 µs, fits |
| 8 | 3,236 µs, misses | 2,813 µs, misses | 2,676 µs, misses | 2,718 µs, misses |

So 250 Hz is where this stack stays: it suits drive-side PD at the policy rates above, and seven drives is the most a
bus carries inside its collect deadline on any measured kernel. Milestone 5's "under 70 % per bus" holds for seven drives
or fewer.

## Prior art to mine

- **marengo's sim-to-real plan.** [sim-to-real-loop.md](https://github.com/jaylamping/marengo/blob/main/hardware/docs/sim-to-real-loop.md)
  section 5 lists the software side of the loop: MJCF actuator parameters and a control delay, real-to-sim replay with a
  per-joint gap score, randomization from measured spread, a second simulator, hardware in the loop and automatic
  scoring. This stack has carried over hardware in the loop (`sim-drive`, item 4) and the test stand (item 7) so far.
- **marengo's robot model.** A left-arm URDF generated from the SolidWorks layout
  (`hardware/designs/left-arm/urdf/`), and an MJCF that mirrors the bench URDF (`assets/mjcf/`). Facts to carry over
  through [cad.md](../conventions/cad.md), not code to copy.
- **K-Scale Labs.** Its K-Bot humanoid used RobStride parts. The company shut down in late 2025 and published its designs
  and code.

## Sources

Papers (DOI links). "Not read in full" marks a paper judged from its abstract or a summary only.

- Bjelonic, Tischhauser, Hutter 2026, *Towards bridging the gap: systematic sim-to-real transfer for diverse legged robots*, IJRR. https://doi.org/10.1177/02783649261459628
- Chi et al. 2025, *Demonstrating Berkeley Humanoid Lite*, RSS. https://doi.org/10.15607/rss.2025.xxi.062
- Conway et al. 2026, *Runtime safety and emergency stops on a full-size humanoid*. https://doi.org/10.48550/arXiv.2611.15928
- Gu et al. 2026, *Evolution of humanoid locomotion control*, Science Robotics (not read in full). https://doi.org/10.1126/scirobotics.aed3973
- Ha et al. 2025, *Learning-based legged locomotion: state of the art and future perspectives*, IJRR (not read in full). https://doi.org/10.1177/02783649241312698
- He et al. 2024, *HOVER* (not read in full). https://doi.org/10.48550/arXiv.2410.21229
- Hwangbo et al. 2019, *Learning agile and dynamic motor skills for legged robots*, Science Robotics (not read in full). https://doi.org/10.1126/scirobotics.aau5872
- Liao et al. 2025, *BeyondMimic* (not read in full). https://doi.org/10.48550/arXiv.2508.08241
- Long et al. 2026, *Humanoid safe stop via learned stoppability value* (not read in full). https://doi.org/10.48550/arXiv.2609.02358
- NVIDIA 2025, *GR00T N1* (not read in full). https://doi.org/10.48550/arXiv.2503.14734
- Radosavovic et al. 2024, *Real-world humanoid locomotion with reinforcement learning*, Science Robotics (not read in full). https://doi.org/10.1126/scirobotics.adi9579
- Shen et al. 2026, *Arcadian: open-source humanoid ecosystem*. https://doi.org/10.48550/arXiv.2611.29868
- Sun et al. 2026, *Learning safe-stoppability monitors for humanoid robots*. https://doi.org/10.48550/arXiv.2603.22703
- Wang et al. 2025, *Booster Gym*. https://doi.org/10.48550/arXiv.2506.15132
- Ze et al. 2025, *TWIST: teleoperated whole-body imitation system* (not read in full). https://doi.org/10.48550/arXiv.2505.02833

Standards, vendors and other pages:

- ISO/CD 25785-1 record: https://www.iso.org/standard/91469.html
- IEEE Humanoid Study Group report: https://www.therobotreport.com/ieee-study-group-publishes-framework-for-humanoid-standards/
- PREEMPT_RT in mainline: https://en.wikipedia.org/wiki/PREEMPT_RT
- RobStride protocol summary (CAN 2.0B, 29-bit IDs, 1 Mbps): https://wiki.seeedstudio.com/robstride_control/
- Unitree RL deployment state machine (damping-only fallback): https://deepwiki.com/unitreerobotics/unitree_rl_lab/5.3-fsm-states-basic-control
- K-Scale Labs shutdown: https://www.therobotreport.com/6-lessons-learned-watching-a-robotics-startup-die-from-the-inside/

**How the papers were read:** Conway 2026 and Shen 2026 from their own full text; Chi 2025, Wang 2025, Bjelonic 2026 and
Sun 2026 from an automatic summary of their full text, so check an exact number against the paper before reusing it.
ISO/CD 25785-1 is a paywalled draft, judged from its public scope only.

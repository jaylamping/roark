# control

## What it does

Pure, allocation-free per-joint control modes designed for the `runtime` control thread (standalone library at this head; not yet wired into `bins/runtime`):

- Converts joint-space impedance targets (`position`, `velocity`, `kp`, `kd`, `torque_ff`, with a monotonic `expires_at_ns` deadline; PLAN Open #19) into motor-space `robstride::MitCommand`s using the skeleton's `direction` and `zero_rad`.
- Enforces `host.soft_limit` (PLAN items 1 & 6: explicit `soft_rad`, or `hard_rad` inset by 3° supervised / 5° unattended; fails closed on collapsed windows, unattended missing limits, outward approach speed past the braking margin, and measured overruns even on `Neutral`/`Expired` ticks), `host.total_torque` on the **wire-quantized** MIT command (`robstride::MitRange::code` → `value`), model MIT range checks, and `host.sign`.
- Returns a zero-gain neutral MIT command automatically at or after expiry (`now_ns >= expires_at_ns`, matching `can::Batch`).

## Must never

- Open a CAN socket, perform I/O, allocate in the tick, or read wall/monotonic clocks directly.
- Clamp an out-of-range target, emit an unencodable `MitCommand`, or bypass `host.soft_limit` or `host.total_torque` checks.

## Talks to

Uses `robstride`, `safety`, and `skeleton`; standalone at this head (will be called by `runtime`'s control thread once gain modes are wired). See the [architecture map](https://github.com/jaylamping/roark/blob/main/conventions/architecture.md).

## Using it

```rust
use control::{ControlMode, JointTarget, MeasuredState, StepCommand, Supervision, step_joint};
use robstride::{NewtonMeters, NmPerRad, NmSecPerRad, RadPerSec, Radians};

let skel = skeleton::parse(concat!(
    "schema: 2\n",
    "name: test\n",
    "power: { source: bench_24v, vbus_v: [22, 26], current_budget_a: 30 }\n",
    "buses: { can1: { bitrate_bps: 1000000, sample_point: 0.75, driver: mcp251xfd, adapter_serial: null } }\n",
    "limbs:\n",
    "  left_arm:\n",
    "    joints:\n",
    "      - { name: left_j0, actuator: rs03, bus: can1, id: 11, uid: null, direction: 1, zero_rad: 3.0, ",
    "reference_pose: null, hard_rad: [-1.0, 1.0], soft_rad: [-0.8, 0.8], ",
    "torque_cap_nm: 10.0, current_cap_a: 5.0, speed_cap_rad_s: 2.0 }\n",
    "  right_arm: { joints: [] }\n",
    "  waist: { joints: [] }\n",
    "  left_leg: { joints: [] }\n",
    "  right_leg: { joints: [] }\n",
))
.unwrap();
let joint = &skel.limbs[0].joints[0];
let target = JointTarget {
    position: Radians::new(0.2).unwrap(),
    velocity: RadPerSec::new(0.0).unwrap(),
    kp: NmPerRad::new(20.0).unwrap(),
    kd: NmSecPerRad::new(1.0).unwrap(),
    torque_ff: NewtonMeters::new(0.0).unwrap(),
    expires_at_ns: 100_000_000,
};
let meas = MeasuredState {
    position_motor: Radians::new(3.1).unwrap(),
    velocity_motor: RadPerSec::new(0.0).unwrap(),
};
let out = step_joint(joint, Supervision::Supervised, ControlMode::Impedance(target), meas, 50_000_000).unwrap();
assert!(matches!(out, StepCommand::Active(_)));
```

#![doc = include_str!("../README.md")]
#![warn(clippy::wildcard_enum_match_arm, clippy::as_conversions)]

use core::f64::consts::PI;

use robstride::{MitCommand, NewtonMeters, NmPerRad, NmSecPerRad, RadPerSec, Radians};
use safety::RuleId;
use skeleton::{Joint, Window};

/// Default soft-limit inset inside `hard_rad` for supervised runs (PLAN item 1: 3°).
const SUPERVISED_INSET_RAD: f64 = 3.0 * PI / 180.0;

/// Default soft-limit inset inside `hard_rad` for unattended runs (PLAN item 1: 5°).
const UNATTENDED_INSET_RAD: f64 = 5.0 * PI / 180.0;

/// Whether a human operator is actively attending the run (PLAN item 1).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Supervision {
    /// Attended bench or calibration run (3° default soft-limit inset).
    Supervised,
    /// Unattended run such as calibration C3 (5° default soft-limit inset).
    Unattended,
}

/// One joint-space impedance target (PLAN Open #19).
///
/// Published at or below the 250 Hz tick rate and held until `expires_at_ns`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct JointTarget {
    /// Desired joint position (output-joint coordinates).
    pub position: Radians,
    /// Desired joint velocity (output-joint coordinates).
    pub velocity: RadPerSec,
    /// Position gain Kp (must be >= 0).
    pub kp: NmPerRad,
    /// Velocity gain Kd (must be >= 0).
    pub kd: NmSecPerRad,
    /// Feed-forward torque in joint space.
    pub torque_ff: NewtonMeters,
    /// Monotonic deadline (ns) after which the target expires to neutral.
    pub expires_at_ns: u64,
}

/// Latest motor-side feedback from the drive.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MeasuredState {
    /// Latest motor-side position.
    pub position_motor: Radians,
    /// Latest motor-side velocity.
    pub velocity_motor: RadPerSec,
}

/// Active per-joint control mode.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ControlMode {
    /// Zero gains and zero torque.
    Neutral,
    /// Hold a joint-space impedance target until its monotonic deadline.
    Impedance(JointTarget),
}

/// Motor-space command emitted for the tick.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum StepCommand {
    /// Active checked MIT command in motor coordinates.
    Active(MitCommand),
    /// Mode is `Neutral`; neutral MIT command emitted.
    Neutral(MitCommand),
    /// Target deadline passed (`now_ns > expires_at_ns`); neutral MIT command emitted.
    Expired(MitCommand),
}

impl StepCommand {
    /// The motor-space MIT command to queue on the bus.
    #[must_use]
    pub const fn mit(self) -> MitCommand {
        match self {
            Self::Active(c) | Self::Neutral(c) | Self::Expired(c) => c,
        }
    }
}

/// Safety or input violation that refuses a control tick.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum ControlViolation {
    /// Joint has no verified `direction` or `zero_rad`, so joint-space targets cannot be mapped.
    UncommissionedJoint,
    /// Non-zero feed-forward torque requested without a verified joint sign (`host.sign`).
    FeedForwardWithoutSign,
    /// Negative `kp` or `kd` gain.
    NegativeGain,
    /// Desired velocity magnitude exceeds the joint's effective speed cap.
    SpeedExceedsCap {
        /// Requested joint velocity magnitude (rad/s).
        requested_rad_s: f64,
        /// Effective speed cap (rad/s).
        cap_rad_s: f64,
    },
    /// Target joint position lies outside the active soft limits (`host.soft_limit`).
    TargetOutsideSoftLimit {
        /// Requested joint position (rad).
        target_rad: f64,
        /// Active lower soft limit (rad).
        lower_rad: f64,
        /// Active upper soft limit (rad).
        upper_rad: f64,
    },
    /// Measured joint position is already past the active soft limits (`host.soft_limit`).
    MeasuredOutsideSoftLimit {
        /// Measured joint position (rad).
        measured_rad: f64,
        /// Active lower soft limit (rad).
        lower_rad: f64,
        /// Active upper soft limit (rad).
        upper_rad: f64,
    },
    /// Predicted total torque `kp*(q_des - q) + kd*(dq_des - dq) + tau_ff` exceeds the joint cap (`host.total_torque`).
    TorqueExceedsCap {
        /// Predicted total torque (N·m).
        predicted_nm: f64,
        /// Effective torque cap (N·m).
        cap_nm: f64,
    },
    /// Computed motor-space value was non-finite.
    NonFinite,
}

impl ControlViolation {
    /// The PLAN item 6 safety rule associated with this violation, if any.
    #[must_use]
    pub const fn rule(self) -> Option<RuleId> {
        match self {
            Self::TargetOutsideSoftLimit { .. } | Self::MeasuredOutsideSoftLimit { .. } => {
                Some(RuleId::HostSoftLimit)
            }
            Self::TorqueExceedsCap { .. } => Some(RuleId::HostTotalTorque),
            Self::FeedForwardWithoutSign => Some(RuleId::HostSign),
            Self::UncommissionedJoint
            | Self::NegativeGain
            | Self::SpeedExceedsCap { .. }
            | Self::NonFinite => None,
        }
    }
}

/// Neutral MIT command (zero gains, zero torque, zero target).
#[must_use]
#[expect(clippy::expect_used, reason = "0.0 is finite")]
#[expect(
    clippy::missing_panics_doc,
    reason = "0.0 is finite so expect never panics"
)]
pub fn neutral_mit() -> MitCommand {
    MitCommand {
        position: Radians::new(0.0).expect("0.0 is finite"),
        velocity: RadPerSec::new(0.0).expect("0.0 is finite"),
        kp: NmPerRad::new(0.0).expect("0.0 is finite"),
        kd: NmSecPerRad::new(0.0).expect("0.0 is finite"),
        torque: NewtonMeters::new(0.0).expect("0.0 is finite"),
    }
}

/// Active soft limits for `joint` under `supervision` (PLAN item 1):
/// the tighter of `hard_rad` inset by 3° (supervised) / 5° (unattended) and `soft_rad`, if set.
/// Returns `None` if `hard_rad` is not set or the inset collapses the window.
#[must_use]
pub fn soft_limits(joint: &Joint, supervision: Supervision) -> Option<Window<Radians>> {
    let hard = joint.hard_rad?;
    let inset = match supervision {
        Supervision::Supervised => SUPERVISED_INSET_RAD,
        Supervision::Unattended => UNATTENDED_INSET_RAD,
    };
    let mut lower = hard.lower.get() + inset;
    let mut upper = hard.upper.get() - inset;
    if let Some(soft) = joint.soft_rad {
        if soft.lower.get() > lower {
            lower = soft.lower.get();
        }
        if soft.upper.get() < upper {
            upper = soft.upper.get();
        }
    }
    if lower >= upper {
        return None;
    }
    Some(Window {
        lower: Radians::new(lower)?,
        upper: Radians::new(upper)?,
    })
}

/// Evaluate one control tick for `joint` at monotonic time `now_ns`.
///
/// # Errors
/// Returns [`ControlViolation`] when a safety rule (`host.soft_limit`, `host.total_torque`, `host.sign`)
/// or target bound refuses the command.
pub fn step_joint(
    joint: &Joint,
    supervision: Supervision,
    mode: ControlMode,
    measured: MeasuredState,
    now_ns: u64,
) -> Result<StepCommand, ControlViolation> {
    let target = match mode {
        ControlMode::Neutral => return Ok(StepCommand::Neutral(neutral_mit())),
        ControlMode::Impedance(t) => t,
    };

    if now_ns > target.expires_at_ns {
        return Ok(StepCommand::Expired(neutral_mit()));
    }

    if target.kp.get() < 0.0 || target.kd.get() < 0.0 {
        return Err(ControlViolation::NegativeGain);
    }

    if target.torque_ff.get().abs() > 0.0 && joint.direction.is_none() {
        return Err(ControlViolation::FeedForwardWithoutSign);
    }

    let (Some(direction), Some(zero)) = (joint.direction, joint.zero_rad) else {
        return Err(ControlViolation::UncommissionedJoint);
    };

    let caps = joint.caps();
    let req_speed = target.velocity.get().abs();
    if req_speed > caps.speed.get() {
        return Err(ControlViolation::SpeedExceedsCap {
            requested_rad_s: req_speed,
            cap_rad_s: caps.speed.get(),
        });
    }

    let sign = direction.sign();
    let q_meas = sign * (measured.position_motor.get() - zero.get());
    let dq_meas = sign * measured.velocity_motor.get();

    if let Some(limits) = soft_limits(joint, supervision) {
        let lower = limits.lower.get();
        let upper = limits.upper.get();
        let q_des = target.position.get();
        if q_des < lower || q_des > upper {
            return Err(ControlViolation::TargetOutsideSoftLimit {
                target_rad: q_des,
                lower_rad: lower,
                upper_rad: upper,
            });
        }
        if q_meas < lower || q_meas > upper {
            return Err(ControlViolation::MeasuredOutsideSoftLimit {
                measured_rad: q_meas,
                lower_rad: lower,
                upper_rad: upper,
            });
        }
    }

    let tau_pred = target.kp.get() * (target.position.get() - q_meas)
        + target.kd.get() * (target.velocity.get() - dq_meas)
        + target.torque_ff.get();
    if !tau_pred.is_finite() {
        return Err(ControlViolation::NonFinite);
    }
    if tau_pred.abs() > caps.torque.get() {
        return Err(ControlViolation::TorqueExceedsCap {
            predicted_nm: tau_pred,
            cap_nm: caps.torque.get(),
        });
    }

    let pos_motor = Radians::new(zero.get() + sign * target.position.get())
        .ok_or(ControlViolation::NonFinite)?;
    let vel_motor =
        RadPerSec::new(sign * target.velocity.get()).ok_or(ControlViolation::NonFinite)?;
    let tau_motor =
        NewtonMeters::new(sign * target.torque_ff.get()).ok_or(ControlViolation::NonFinite)?;

    Ok(StepCommand::Active(MitCommand {
        position: pos_motor,
        velocity: vel_motor,
        kp: target.kp,
        kd: target.kd,
        torque: tau_motor,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture_joint(direction: Option<&str>, soft: Option<&str>, torque_cap: &str) -> Joint {
        let dir_yaml = direction.unwrap_or("null");
        let soft_yaml = soft.unwrap_or("null");
        let yaml = format!(
            concat!(
                "schema: 2\n",
                "name: fixture\n",
                "power: {{ source: bench_24v, vbus_v: [22, 26], current_budget_a: 30 }}\n",
                "buses: {{ can1: {{ bitrate_bps: 1000000, sample_point: 0.75, driver: mcp251xfd, adapter_serial: null }} }}\n",
                "limbs:\n",
                "  left_arm:\n",
                "    joints:\n",
                "      - {{ name: j0, actuator: rs03, bus: can1, id: 11, uid: null, direction: {dir}, zero_rad: 3.0, ",
                "reference_pose: null, hard_rad: [-1.0, 1.0], soft_rad: {soft}, ",
                "torque_cap_nm: {cap}, current_cap_a: 5.0, speed_cap_rad_s: 2.0 }}\n",
                "  right_arm: {{ joints: [] }}\n",
                "  waist: {{ joints: [] }}\n",
                "  left_leg: {{ joints: [] }}\n",
                "  right_leg: {{ joints: [] }}\n",
            ),
            dir = dir_yaml,
            soft = soft_yaml,
            cap = torque_cap,
        );
        let skel = skeleton::parse(&yaml).unwrap();
        skel.limbs.first().unwrap().joints.first().unwrap().clone()
    }

    fn target(pos: f64, vel: f64, kp: f64, kd: f64, ff: f64, exp: u64) -> JointTarget {
        JointTarget {
            position: Radians::new(pos).unwrap(),
            velocity: RadPerSec::new(vel).unwrap(),
            kp: NmPerRad::new(kp).unwrap(),
            kd: NmSecPerRad::new(kd).unwrap(),
            torque_ff: NewtonMeters::new(ff).unwrap(),
            expires_at_ns: exp,
        }
    }

    /// Guards: safety - `host.soft_limit` refuses targets and measured positions past the soft inset (PLAN item 6).
    #[test]
    fn soft_limit_refuses_target_and_measured_outside_bounds() {
        let j = fixture_joint(Some("1"), None, "10.0");
        let sup = soft_limits(&j, Supervision::Supervised).unwrap();
        let unatt = soft_limits(&j, Supervision::Unattended).unwrap();
        assert!(unatt.lower.get() > sup.lower.get());
        assert!(unatt.upper.get() < sup.upper.get());

        let meas_ok = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(), // q_joint = 0.0
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let err = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.99, 0.0, 10.0, 1.0, 0.0, 100)),
            meas_ok,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostSoftLimit));
        assert!(matches!(
            err,
            ControlViolation::TargetOutsideSoftLimit { .. }
        ));

        let meas_past = MeasuredState {
            position_motor: Radians::new(3.98).unwrap(), // q_joint = 0.98 > 1.0 - 3deg
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let err = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.5, 0.0, 10.0, 1.0, 0.0, 100)),
            meas_past,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostSoftLimit));
        assert!(matches!(
            err,
            ControlViolation::MeasuredOutsideSoftLimit { .. }
        ));
    }

    /// Guards: safety - `host.total_torque` refuses commands whose predicted total torque exceeds the joint cap (PLAN item 6).
    #[test]
    fn total_torque_refuses_command_above_cap() {
        let j = fixture_joint(Some("-1"), Some("[-0.8, 0.8]"), "5.0");
        // direction = -1, zero = 3.0 -> motor 3.0 is joint 0.0.
        let meas = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        // kp * (0.3 - 0.0) + ff = 20 * 0.3 + 0 = 6.0 N·m > 5.0 N·m cap.
        let err = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.3, 0.0, 20.0, 0.5, 0.0, 100)),
            meas,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostTotalTorque));
        assert!(matches!(err, ControlViolation::TorqueExceedsCap { .. }));

        // Within cap: 10 * 0.3 + 1.0 = 4.0 N·m <= 5.0 N·m; verify reversed motor mapping.
        let out = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.3, 0.5, 10.0, 0.5, 1.0, 100)),
            meas,
            50,
        )
        .unwrap();
        assert!(matches!(out, StepCommand::Active(_)));
        let cmd = out.mit();
        // q_motor = 3.0 + (-1)*0.3 = 2.7, dq_motor = -0.5, tau_motor = -1.0
        assert!((cmd.position.get() - 2.7).abs() < 1e-12);
        assert!((cmd.velocity.get() - (-0.5)).abs() < 1e-12);
        assert!((cmd.torque.get() - (-1.0)).abs() < 1e-12);
    }

    /// Guards: safety - expired impedance targets drop to neutral and `host.sign` blocks feed-forward without direction (PLAN Open #19, item 6).
    #[test]
    fn expired_target_returns_neutral_and_missing_sign_blocks_ff() {
        let j = fixture_joint(Some("1"), Some("[-0.8, 0.8]"), "10.0");
        let meas = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let out = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.2, 0.0, 10.0, 1.0, 0.0, 100)),
            meas,
            101,
        )
        .unwrap();
        assert_eq!(out, StepCommand::Expired(neutral_mit()));

        let unverified = fixture_joint(None, None, "10.0");
        let err = step_joint(
            &unverified,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.0, 0.0, 0.0, 0.0, 0.5, 100)),
            meas,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostSign));
        assert_eq!(err, ControlViolation::FeedForwardWithoutSign);
    }
}

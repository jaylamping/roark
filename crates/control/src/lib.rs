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

/// Conservative braking deceleration (rad/s²) used for the distance-based soft-limit approach
/// speed ceiling `v_max = sqrt(2 * a * dist)` (PLAN Open #13).
const APPROACH_DECEL_RAD_S2: f64 = 4.0;

/// Whether a human operator is actively attending the run (PLAN item 1).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Supervision {
    /// Attended bench or calibration run (3° default soft-limit inset).
    Supervised,
    /// Unattended run such as calibration C3 (5° default soft-limit inset).
    Unattended,
}

/// Active soft-limit state for one joint under a given [`Supervision`] mode.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum SoftLimits {
    /// Neither `hard_rad` nor `soft_rad` is set (only permitted while attended at commissioning caps).
    Unbounded,
    /// `hard_rad` (or `soft_rad`) collapsed to an empty window (`lower >= upper`) after the inset.
    Collapsed,
    /// Active `[lower, upper]` soft-limit window in joint coordinates.
    Window(Window<Radians>),
}

/// One joint-space impedance target (PLAN Open #19).
///
/// Published at or below the 250 Hz tick rate and held while `now_ns < expires_at_ns`
/// (matching `can::Batch` expiry semantics where `now_ns >= expires_at_ns` is expired).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct JointTarget {
    /// Desired joint position (output-joint coordinates).
    pub position: Radians,
    /// Desired joint velocity (output-joint coordinates).
    pub velocity: RadPerSec,
    /// Position gain Kp (must be >= 0 and within the model's MIT range).
    pub kp: NmPerRad,
    /// Velocity gain Kd (must be >= 0 and within the model's MIT range).
    pub kd: NmSecPerRad,
    /// Feed-forward torque in joint space.
    pub torque_ff: NewtonMeters,
    /// Monotonic deadline (ns); `now_ns >= expires_at_ns` expires to neutral.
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
    /// Active checked, model-encodable MIT command in motor coordinates.
    Active(MitCommand),
    /// Mode is `Neutral`; neutral MIT command emitted.
    Neutral(MitCommand),
    /// Target deadline passed (`now_ns >= expires_at_ns`); neutral MIT command emitted.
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
    /// Unattended motion requested on a joint with no `hard_rad` (PLAN item 1 requires attendance).
    UnattendedWithoutLimits,
    /// Soft-limit inset collapsed `hard_rad` to an empty window (`lower >= upper`).
    CollapsedSoftLimit,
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
    /// Desired velocity toward a soft limit exceeds the distance-based braking ceiling (PLAN Open #13).
    ApproachSpeedExceedsMargin {
        /// Requested speed toward the soft limit (rad/s).
        requested_rad_s: f64,
        /// Maximum allowed approach speed at the current distance (rad/s).
        max_rad_s: f64,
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
    /// Wire-effective motor command falls outside the actuator model's MIT range or is unvouched.
    CommandOutOfModelRange,
    /// Wire-quantized total torque `kp_eff*(q_eff - q) + kd_eff*(dq_eff - dq) + tau_eff` exceeds the joint cap (`host.total_torque`).
    TorqueExceedsCap {
        /// Predicted wire-effective total torque (N·m).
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
            Self::TargetOutsideSoftLimit { .. }
            | Self::MeasuredOutsideSoftLimit { .. }
            | Self::ApproachSpeedExceedsMargin { .. }
            | Self::CollapsedSoftLimit
            | Self::UnattendedWithoutLimits => Some(RuleId::HostSoftLimit),
            Self::TorqueExceedsCap { .. } => Some(RuleId::HostTotalTorque),
            Self::FeedForwardWithoutSign => Some(RuleId::HostSign),
            Self::UncommissionedJoint
            | Self::NegativeGain
            | Self::SpeedExceedsCap { .. }
            | Self::CommandOutOfModelRange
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
#[must_use]
pub fn soft_limits(joint: &Joint, supervision: Supervision) -> SoftLimits {
    let Some(hard) = joint.hard_rad else {
        return match joint.soft_rad {
            Some(soft) => SoftLimits::Window(soft),
            None => SoftLimits::Unbounded,
        };
    };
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
        return SoftLimits::Collapsed;
    }
    match (Radians::new(lower), Radians::new(upper)) {
        (Some(l), Some(u)) => SoftLimits::Window(Window { lower: l, upper: u }),
        _ => SoftLimits::Collapsed,
    }
}

/// Check the measured joint position backstop unconditionally (even on neutral or expired ticks).
fn check_measured_limits(
    joint: &Joint,
    limits: SoftLimits,
    measured: MeasuredState,
) -> Result<(), ControlViolation> {
    let (Some(direction), Some(zero)) = (joint.direction, joint.zero_rad) else {
        return Ok(());
    };
    let q_meas = direction.sign() * (measured.position_motor.get() - zero.get());
    match limits {
        SoftLimits::Unbounded => Ok(()),
        SoftLimits::Collapsed => Err(ControlViolation::CollapsedSoftLimit),
        SoftLimits::Window(win) => {
            let lower = win.lower.get();
            let upper = win.upper.get();
            if q_meas < lower || q_meas > upper {
                Err(ControlViolation::MeasuredOutsideSoftLimit {
                    measured_rad: q_meas,
                    lower_rad: lower,
                    upper_rad: upper,
                })
            } else {
                Ok(())
            }
        }
    }
}

/// Validate motor-space command against model MIT ranges and check `host.total_torque` on the
/// wire-quantized values the drive will execute (`robstride::MitRange::code` -> `value`).
fn check_wire_torque(
    joint: &Joint,
    cmd: MitCommand,
    measured: MeasuredState,
    torque_cap_nm: f64,
) -> Result<(), ControlViolation> {
    let scales = joint
        .actuator
        .mit_scales()
        .map_err(|_| ControlViolation::CommandOutOfModelRange)?;
    let pos_eff = scales.position.value(
        scales
            .position
            .code(cmd.position.get())
            .ok_or(ControlViolation::CommandOutOfModelRange)?,
    );
    let vel_eff = scales.velocity.value(
        scales
            .velocity
            .code(cmd.velocity.get())
            .ok_or(ControlViolation::CommandOutOfModelRange)?,
    );
    let pos_gain_eff = scales.kp.value(
        scales
            .kp
            .code(cmd.kp.get())
            .ok_or(ControlViolation::CommandOutOfModelRange)?,
    );
    let vel_gain_eff = scales.kd.value(
        scales
            .kd
            .code(cmd.kd.get())
            .ok_or(ControlViolation::CommandOutOfModelRange)?,
    );
    let tau_eff = scales.torque.value(
        scales
            .torque
            .code(cmd.torque.get())
            .ok_or(ControlViolation::CommandOutOfModelRange)?,
    );

    let tau_pred = pos_gain_eff * (pos_eff - measured.position_motor.get())
        + vel_gain_eff * (vel_eff - measured.velocity_motor.get())
        + tau_eff;
    if !tau_pred.is_finite() {
        return Err(ControlViolation::NonFinite);
    }
    if tau_pred.abs() > torque_cap_nm {
        return Err(ControlViolation::TorqueExceedsCap {
            predicted_nm: tau_pred,
            cap_nm: torque_cap_nm,
        });
    }
    Ok(())
}

/// Evaluate one control tick for `joint` at monotonic time `now_ns`.
///
/// The measured soft-limit backstop (`host.soft_limit`) is evaluated on every tick, including
/// `Neutral` and `Expired`, so a joint drifting past its limit is never masked.
///
/// # Errors
/// Returns [`ControlViolation`] when a safety rule (`host.soft_limit`, `host.total_torque`, `host.sign`),
/// approach margin, or model encoding bound refuses the command.
pub fn step_joint(
    joint: &Joint,
    supervision: Supervision,
    mode: ControlMode,
    measured: MeasuredState,
    now_ns: u64,
) -> Result<StepCommand, ControlViolation> {
    let limits = soft_limits(joint, supervision);
    check_measured_limits(joint, limits, measured)?;

    let target = match mode {
        ControlMode::Neutral => return Ok(StepCommand::Neutral(neutral_mit())),
        ControlMode::Impedance(t) => t,
    };
    if now_ns >= target.expires_at_ns {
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
    check_target_limits(limits, supervision, target, q_meas)?;

    let cmd = MitCommand {
        position: Radians::new(zero.get() + sign * target.position.get())
            .ok_or(ControlViolation::NonFinite)?,
        velocity: RadPerSec::new(sign * target.velocity.get())
            .ok_or(ControlViolation::NonFinite)?,
        kp: target.kp,
        kd: target.kd,
        torque: NewtonMeters::new(sign * target.torque_ff.get())
            .ok_or(ControlViolation::NonFinite)?,
    };
    check_wire_torque(joint, cmd, measured, caps.torque.get())?;
    Ok(StepCommand::Active(cmd))
}

fn check_target_limits(
    limits: SoftLimits,
    supervision: Supervision,
    target: JointTarget,
    q_meas: f64,
) -> Result<(), ControlViolation> {
    match limits {
        SoftLimits::Collapsed => Err(ControlViolation::CollapsedSoftLimit),
        SoftLimits::Unbounded => {
            if supervision == Supervision::Unattended {
                Err(ControlViolation::UnattendedWithoutLimits)
            } else {
                Ok(())
            }
        }
        SoftLimits::Window(win) => {
            let lower = win.lower.get();
            let upper = win.upper.get();
            let q_des = target.position.get();
            if q_des < lower || q_des > upper {
                return Err(ControlViolation::TargetOutsideSoftLimit {
                    target_rad: q_des,
                    lower_rad: lower,
                    upper_rad: upper,
                });
            }
            let dq_des = target.velocity.get();
            if dq_des > 0.0 {
                let max_approach = (2.0 * APPROACH_DECEL_RAD_S2 * (upper - q_meas).max(0.0)).sqrt();
                if dq_des > max_approach {
                    return Err(ControlViolation::ApproachSpeedExceedsMargin {
                        requested_rad_s: dq_des,
                        max_rad_s: max_approach,
                    });
                }
            } else if dq_des < 0.0 {
                let max_approach = (2.0 * APPROACH_DECEL_RAD_S2 * (q_meas - lower).max(0.0)).sqrt();
                if (-dq_des) > max_approach {
                    return Err(ControlViolation::ApproachSpeedExceedsMargin {
                        requested_rad_s: -dq_des,
                        max_rad_s: max_approach,
                    });
                }
            }
            Ok(())
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture_joint(
        actuator: &str,
        direction: Option<&str>,
        hard: Option<&str>,
        soft: Option<&str>,
        torque_cap: &str,
    ) -> Joint {
        let dir_yaml = direction.unwrap_or("null");
        let hard_yaml = hard.unwrap_or("null");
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
                "      - {{ name: j0, actuator: {act}, bus: can1, id: 11, uid: null, direction: {dir}, zero_rad: 3.0, ",
                "reference_pose: null, hard_rad: {hard}, soft_rad: {soft}, ",
                "torque_cap_nm: {cap}, current_cap_a: 5.0, speed_cap_rad_s: 2.0 }}\n",
                "  right_arm: {{ joints: [] }}\n",
                "  waist: {{ joints: [] }}\n",
                "  left_leg: {{ joints: [] }}\n",
                "  right_leg: {{ joints: [] }}\n",
            ),
            act = actuator,
            dir = dir_yaml,
            hard = hard_yaml,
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

    /// Guards: safety - `host.soft_limit` refuses targets, outward boundary velocity, collapsed windows, unattended missing limits, and measured overruns even on neutral/expired ticks (PLAN items 1 & 6, Open #13).
    #[test]
    fn soft_limit_enforces_insets_collapse_boundary_and_measured_backstop() {
        let j = fixture_joint("rs03", Some("1"), Some("[-1.0, 1.0]"), None, "10.0");
        let sup = match soft_limits(&j, Supervision::Supervised) {
            SoftLimits::Window(w) => w,
            other @ (SoftLimits::Unbounded | SoftLimits::Collapsed) => {
                assert!(matches!(other, SoftLimits::Window(_)));
                return;
            }
        };
        let unatt = match soft_limits(&j, Supervision::Unattended) {
            SoftLimits::Window(w) => w,
            other @ (SoftLimits::Unbounded | SoftLimits::Collapsed) => {
                assert!(matches!(other, SoftLimits::Window(_)));
                return;
            }
        };
        assert!((sup.lower.get() - (-1.0 + SUPERVISED_INSET_RAD)).abs() < 1e-12);
        assert!((unatt.upper.get() - (1.0 - UNATTENDED_INSET_RAD)).abs() < 1e-12);

        // Collapsed hard window (4 deg total) must fail closed, never disable checks.
        let collapsed = fixture_joint("rs03", Some("1"), Some("[-0.03, 0.03]"), None, "10.0");
        assert_eq!(
            soft_limits(&collapsed, Supervision::Supervised),
            SoftLimits::Collapsed
        );
        let meas_zero = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let err = step_joint(
            &collapsed,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.0, 0.0, 10.0, 1.0, 0.0, 100)),
            meas_zero,
            50,
        )
        .unwrap_err();
        assert_eq!(err, ControlViolation::CollapsedSoftLimit);
        assert_eq!(err.rule(), Some(RuleId::HostSoftLimit));

        // Missing hard_rad is refused for unattended runs.
        let no_hard = fixture_joint("rs03", Some("1"), None, None, "10.0");
        let err = step_joint(
            &no_hard,
            Supervision::Unattended,
            ControlMode::Impedance(target(0.0, 0.0, 10.0, 1.0, 0.0, 100)),
            meas_zero,
            50,
        )
        .unwrap_err();
        assert_eq!(err, ControlViolation::UnattendedWithoutLimits);

        // Outward velocity right at the upper soft limit is refused.
        let meas_at_upper = MeasuredState {
            position_motor: Radians::new(3.0 + sup.upper.get() - 1e-6).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let err = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(sup.upper.get(), 0.5, 10.0, 1.0, 0.0, 100)),
            meas_at_upper,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostSoftLimit));
        assert!(matches!(
            err,
            ControlViolation::ApproachSpeedExceedsMargin { .. }
        ));

        // Measured overrun past soft limit is caught even on Neutral and Expired ticks.
        let meas_past = MeasuredState {
            position_motor: Radians::new(3.98).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        for (mode, now) in [
            (ControlMode::Neutral, 50),
            (
                ControlMode::Impedance(target(0.0, 0.0, 10.0, 1.0, 0.0, 100)),
                100,
            ),
        ] {
            let err = step_joint(&j, Supervision::Supervised, mode, meas_past, now).unwrap_err();
            assert_eq!(err.rule(), Some(RuleId::HostSoftLimit));
            assert!(matches!(
                err,
                ControlViolation::MeasuredOutsideSoftLimit { .. }
            ));
        }
    }

    /// Guards: safety - `host.total_torque` checks wire-quantized MIT values and refuses commands outside model MIT ranges (PLAN item 6).
    #[test]
    fn total_torque_checks_quantized_wire_command_and_model_ranges() {
        // Quantization regression: RS03 at representable feedback 3.0 rad, kp = 5000,
        // unquantized error 0.00025 rad -> 1.25 N·m < 1.5 N·m, but wire quantization rounds
        // position up by ~0.0003836 rad -> 1.918 N·m > 1.5 N·m cap.
        let j_q = fixture_joint(
            "rs03",
            Some("1"),
            Some("[-1.0, 1.0]"),
            Some("[-0.8, 0.8]"),
            "1.5",
        );
        let scales = robstride::Model::Rs03.mit_scales().unwrap();
        let exact_motor = scales.position.value(scales.position.code(3.0).unwrap());
        let meas_q = MeasuredState {
            position_motor: Radians::new(exact_motor).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let q_joint_exact = exact_motor - 3.0;
        let err = step_joint(
            &j_q,
            Supervision::Supervised,
            ControlMode::Impedance(target(q_joint_exact + 0.00025, 0.0, 5000.0, 0.0, 0.0, 100)),
            meas_q,
            50,
        )
        .unwrap_err();
        assert_eq!(err.rule(), Some(RuleId::HostTotalTorque));
        assert!(matches!(err, ControlViolation::TorqueExceedsCap { .. }));

        // Out-of-model-range Kp (RS03 max 5000, RS02 max 500) must be refused even at zero error.
        let err = step_joint(
            &j_q,
            Supervision::Supervised,
            ControlMode::Impedance(target(q_joint_exact, 0.0, 5001.0, 0.0, 0.0, 100)),
            meas_q,
            50,
        )
        .unwrap_err();
        assert_eq!(err, ControlViolation::CommandOutOfModelRange);

        // Reversed direction motor mapping within cap.
        let j_rev = fixture_joint(
            "rs03",
            Some("-1"),
            Some("[-1.0, 1.0]"),
            Some("[-0.8, 0.8]"),
            "5.0",
        );
        let meas_rev = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        let out = step_joint(
            &j_rev,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.3, 0.5, 10.0, 0.5, 1.0, 100)),
            meas_rev,
            50,
        )
        .unwrap();
        assert!(matches!(out, StepCommand::Active(_)));
        let cmd = out.mit();
        assert!((cmd.position.get() - 2.7).abs() < 1e-12);
        assert!((cmd.velocity.get() - (-0.5)).abs() < 1e-12);
        assert!((cmd.torque.get() - (-1.0)).abs() < 1e-12);
    }

    /// Guards: safety - expiry boundary (`now_ns >= expires_at_ns`) drops to zero-gain neutral and `host.sign` blocks feed-forward without direction (PLAN Open #19, item 6).
    #[test]
    fn expiry_boundary_drops_to_zero_neutral_and_missing_sign_blocks_ff() {
        let j = fixture_joint(
            "rs03",
            Some("1"),
            Some("[-1.0, 1.0]"),
            Some("[-0.8, 0.8]"),
            "10.0",
        );
        let meas = MeasuredState {
            position_motor: Radians::new(3.0).unwrap(),
            velocity_motor: RadPerSec::new(0.0).unwrap(),
        };
        // Exact equality `now_ns == expires_at_ns` is expired (matches `can::Batch`).
        let out = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.2, 0.0, 10.0, 1.0, 0.0, 100)),
            meas,
            100,
        )
        .unwrap();
        assert!(matches!(out, StepCommand::Expired(_)));
        let cmd = out.mit();
        assert!(cmd.kp.get().abs() < 1e-12);
        assert!(cmd.kd.get().abs() < 1e-12);
        assert!(cmd.torque.get().abs() < 1e-12);

        // One nanosecond before deadline is still active.
        let active = step_joint(
            &j,
            Supervision::Supervised,
            ControlMode::Impedance(target(0.2, 0.0, 10.0, 1.0, 0.0, 100)),
            meas,
            99,
        )
        .unwrap();
        assert!(matches!(active, StepCommand::Active(_)));

        let unverified = fixture_joint("rs03", None, Some("[-1.0, 1.0]"), None, "10.0");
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

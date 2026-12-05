//! A drive that reboots as it takes its Enable, on `vcan`: the runtime's `canTimeout` read-back once the drive is in Run.

use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

use can::{LimbState, Snapshot};
use runtime::{Clear, Enable, EnableRefused, EnableReply, Realtime, Reply, Runtime, RuntimeConfig};
use safety::EnableFailure;
use sim_drive::{Fault, Trigger, ensure_vcan, serve};
use skeleton::LimbName;

use super::{Flags, drives, enable_reply, replies, skeleton_path, until};
use crate::common::{self, HZ};

/// Guards: safety - `drive.can_timeout`, read once more after Run (PLAN Open with Joey 21): a drive that reboots as it
/// takes its Enable, after its preflight passed, is put in Run with `canTimeout` back at 0 and nothing else on the bus
/// to say so; its read-back finds it, the enable fails with the limb stopped under `drive.can_timeout`, and a clear and
/// a new enable (whose preflight writes 1000 again) enable the arm.
#[test]
#[expect(clippy::too_many_lines, reason = "one run, start to end")]
fn a_drive_that_reboots_into_its_enable_stops_its_limb_on_vcan() {
    let path = skeleton_path();
    let skeleton = skeleton::load(&path).unwrap();
    let names: Vec<&str> = skeleton.buses.iter().map(|b| b.name.as_str()).collect();
    for name in names.iter().copied() {
        ensure_vcan(name).unwrap();
    }
    let root =
        std::env::temp_dir().join(format!("sim-suite-runtime-reboot-{}", std::process::id()));
    let stop_sim = AtomicBool::new(false);
    std::thread::scope(|scope| {
        let flags = [&stop_sim];
        let _flags = Flags(&flags);
        let can0 = scope.spawn(|| {
            let mut sim = drives(&skeleton, "can0");
            serve("can0", &mut sim, &stop_sim, &mut |_| {})
        });
        let can1 = scope.spawn(|| {
            // The left arm's drives 11 and 12 come first on can1. Drive 12 reboots as it takes its first Enable: its
            // preflight has passed, and nothing it sends says it rebooted.
            let mut sim = drives(&skeleton, "can1");
            sim[1]
                .schedule(Trigger::OnEnable(1), Fault::Reboot)
                .unwrap();
            serve("can1", &mut sim, &stop_sim, &mut |_| {})
        });

        let mut runtime = Runtime::start(&RuntimeConfig {
            skeleton: path.clone(),
            sessions: root.clone(),
            hz: HZ,
            operator: "sim-suite".to_owned(),
            git_revision: "test".to_owned(),
            views: true,
            realtime: Realtime::Off,
        })
        .unwrap();
        let plans = runtime.info().plans.clone();
        let left = plans[1].limb_index(LimbName::LeftArm).unwrap();
        let left_is =
            |s: &Snapshot, state: LimbState| s.limb(left).is_some_and(|l| l.state == state);
        let end = Instant::now() + Duration::from_secs(20);
        let mut newest = vec![None; plans.len()];
        assert!(
            until(&mut runtime, &mut newest, end, |_, s| s.tick >= 20),
            "{newest:?}"
        );
        let both = ["arm_a_one", "arm_a_two"];
        let a_two = runtime
            .joints(["arm_a_two"])
            .unwrap()
            .iter()
            .next()
            .unwrap();
        let joints = runtime.joints(both).unwrap();
        assert!(runtime.enables.push(Enable { tag: 1, joints }).is_ok());
        let rebooted = enable_reply(&mut runtime, 1, end);
        assert!(
            matches!(
                rebooted,
                Some(EnableReply {
                    outcome: Err(EnableRefused::Sequence {
                        joint,
                        failure: EnableFailure::CanTimeoutLost { read },
                        stopped: true,
                    }),
                    ..
                }) if joint == a_two && read == robstride::CanTimeout::OFF
            ),
            "{rebooted:?}"
        );
        assert!(
            until(&mut runtime, &mut newest, end, |bus, s| bus == 0
                || left_is(s, LimbState::Stopped)),
            "{newest:?}"
        );

        // Cleared, the arm enables: the new preflight writes canTimeout again, and it reads back 1000 in Run.
        assert!(
            runtime
                .clears
                .push(Clear {
                    tag: 2,
                    limb: LimbName::LeftArm
                })
                .is_ok()
        );
        assert_eq!(
            replies(&mut runtime, 1, end),
            [Reply {
                tag: 2,
                limb: LimbName::LeftArm,
                bus: Some(1),
                outcome: Ok(())
            }]
        );
        let joints = runtime.joints(both).unwrap();
        assert!(runtime.enables.push(Enable { tag: 3, joints }).is_ok());
        assert_eq!(
            enable_reply(&mut runtime, 3, end),
            Some(EnableReply {
                tag: 3,
                outcome: Ok(())
            })
        );

        let session = runtime.session().to_path_buf();
        let exit = runtime.end().unwrap();
        assert!(exit.control.error.is_none(), "{:?}", exit.control);
        let events = common::events(&session);
        assert_eq!(
            common::of_kind(&events, telemetry::EventKind::EnableRefused),
            [common::Brief {
                joint: Some("arm_a_two"),
                limb: Some("left_arm"),
                rule: Some("drive.can_timeout"),
                reason: Some("sequence"),
                tag: Some(1),
                ..common::Brief::default()
            }],
            "{events:?}"
        );

        stop_sim.store(true, Ordering::Release);
        can0.join().unwrap().unwrap();
        can1.join().unwrap().unwrap();
    });
    let _ = std::fs::remove_dir_all(&root);
}

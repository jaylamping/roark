//! End-to-end `api` Unix-domain socket test against `runtime` and `sim-drive` on `vcan`.
#![cfg(target_os = "linux")]

#[expect(dead_code, reason = "each test file uses some of the shared helpers")]
mod common;

use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread::{self, JoinHandle};
use std::time::{Duration, Instant};

use api::{
    ApiResult, ClientError, Command, RefusalCode, Request, ScanEntryKind, Scope, send_request,
};
use common::HZ;
use robstride::Uid;
use runtime::{ApiServer, ApiServerConfig, Realtime, Runtime, RuntimeConfig};
use sim_drive::{SimDrive, ensure_vcan, serve};
use skeleton::Skeleton;

const TIMEOUT: Duration = Duration::from_secs(10);

fn skeleton_path() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../../bins/runtime/tests/skeleton.yaml")
}

#[expect(
    clippy::unwrap_used,
    reason = "sim-drive test harness; serve must succeed for the test to mean anything"
)]
fn start_sims(skeleton: &Skeleton, stop: &Arc<AtomicBool>) -> Vec<JoinHandle<()>> {
    ["can0", "can1"]
        .into_iter()
        .map(|bus| {
            let mut bus_drives: Vec<SimDrive> = skeleton
                .limbs
                .iter()
                .flat_map(|limb| &limb.joints)
                .filter(|joint| joint.bus.as_ref().is_some_and(|b| b.as_str() == bus))
                .map(|joint| {
                    let id = joint.id.get();
                    SimDrive::new(
                        robstride::Drive::new(joint.id, joint.actuator),
                        Uid([b's', b'i', b'm', 0, id, 0, 0, 0]),
                        u64::from(id),
                    )
                })
                .collect();
            let flag = Arc::clone(stop);
            thread::spawn(move || {
                serve(bus, &mut bus_drives, &flag, &mut |_| {}).unwrap();
            })
        })
        .collect()
}

fn call(
    sock: &Path,
    id: &str,
    sha: Option<&str>,
    command: Command,
) -> Result<ApiResult, ClientError> {
    let req = Request {
        id: id.to_owned(),
        client: "sim-test".to_owned(),
        skeleton_sha256: sha.map(str::to_owned),
        command,
    };
    send_request(sock, &req, TIMEOUT).map(|r| r.result)
}

fn first_joint_on_bus(skeleton: &Skeleton, bus: &str) -> Option<(String, String)> {
    skeleton.limbs.iter().find_map(|l| {
        l.joints
            .iter()
            .find(|j| j.bus.as_ref().is_some_and(|b| b.as_str() == bus))
            .map(|j| (l.name.as_str().to_owned(), j.name.as_str().to_owned()))
    })
}

fn wait_limb_stopped(sock: &Path, limb: &str, deadline: Instant) -> bool {
    let mut seq = 0u64;
    while Instant::now() < deadline {
        seq += 1;
        if let Ok(ApiResult::Status(s)) = call(sock, &format!("poll-{seq}"), None, Command::Status)
            && s.limbs
                .iter()
                .filter(|l| l.limb == limb)
                .all(|l| l.state == "stopped")
        {
            return true;
        }
    }
    false
}

fn check_enabled_reply_age(sock: &Path, joint_name: &str) -> Result<f64, String> {
    let ApiResult::Status(s) =
        call(sock, "4b", None, Command::Status).map_err(|e| e.to_string())?
    else {
        return Err("expected Status reply".to_owned());
    };
    let j = s
        .joints
        .iter()
        .find(|j| j.joint == joint_name)
        .ok_or_else(|| format!("joint {joint_name} missing from status"))?;
    if j.mode.as_deref() != Some("run") {
        return Err(format!("expected mode=run, got {:?}", j.mode));
    }
    j.reply_age_ms
        .ok_or_else(|| "reply_age_ms missing".to_owned())
}

/// Guards: protocol - the local Unix-domain api socket serves status, scan, enable, stop, clear, and enforces `skeleton_sha256` on mutating requests (PLAN item 3a).
/// Guards: bug - `reply_age_ms` saturated to `u32::MAX / 1000` when compared against raw `CLOCK_MONOTONIC` instead of the session epoch (bench session `2026-12-11T10:00:22Z`).
#[test]
fn api_socket_round_trips_against_sim_drive() {
    ensure_vcan("can0").unwrap();
    ensure_vcan("can1").unwrap();

    let path = skeleton_path();
    let skeleton = skeleton::load(&path).unwrap();
    let dir = std::env::temp_dir().join(format!("roark-sim-api-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    let sock = dir.join("api.sock");

    let stop_sims = Arc::new(AtomicBool::new(false));
    let sims = start_sims(&skeleton, &stop_sims);

    let config = RuntimeConfig {
        skeleton: path,
        sessions: dir.join("sessions"),
        hz: HZ,
        operator: "sim-test".to_owned(),
        git_revision: "test-rev".to_owned(),
        views: true,
        realtime: Realtime::Off,
    };
    let runtime = Runtime::start(&config).unwrap();
    let server = ApiServer::spawn(
        runtime,
        ApiServerConfig {
            socket: sock.clone(),
            operator_uid: None,
            hz: u32::try_from(HZ).unwrap(),
            build: "test-rev".to_owned(),
        },
        Arc::new(AtomicBool::new(false)),
    )
    .unwrap();

    let status = match call(&sock, "1", None, Command::Status).unwrap() {
        ApiResult::Status(s) => Some(s),
        _ => None,
    }
    .unwrap();
    assert_eq!(status.build, "test-rev");
    assert_eq!(status.buses.len(), 2);
    let sha = status.skeleton_sha256;

    let mismatch = call(
        &sock,
        "2",
        Some("wrong"),
        Command::Scan { bus: "can1".into() },
    )
    .unwrap();
    assert!(matches!(
        mismatch,
        ApiResult::Refused {
            code: RefusalCode::SkeletonMismatch,
            ..
        }
    ));

    let scan = call(&sock, "3", Some(&sha), Command::Scan { bus: "can1".into() }).unwrap();
    assert!(matches!(
        scan,
        ApiResult::Scanned { ref bus, ref entries }
            if bus == "can1" && entries.iter().any(|e| matches!(e.kind, ScanEntryKind::Single { .. }))
    ));

    let (limb_name, joint_name) = first_joint_on_bus(&skeleton, "can1").unwrap();
    let enabled = call(
        &sock,
        "4",
        Some(&sha),
        Command::Enable {
            joints: vec![joint_name.clone()],
        },
    )
    .unwrap();
    assert!(matches!(enabled, ApiResult::Enabled { .. }));
    let age_ms = check_enabled_reply_age(&sock, &joint_name).unwrap();
    assert!((0.0..500.0).contains(&age_ms), "unexpected age {age_ms} ms");

    let stopped = call(
        &sock,
        "5",
        None,
        Command::Stop {
            scope: Scope::Robot,
        },
    )
    .unwrap();
    assert!(matches!(stopped, ApiResult::Stopped { .. }));
    assert!(wait_limb_stopped(
        &sock,
        &limb_name,
        Instant::now() + Duration::from_secs(2)
    ));

    let cleared = call(&sock, "6", Some(&sha), Command::Clear { limb: limb_name }).unwrap();
    assert!(matches!(cleared, ApiResult::Cleared { .. }));

    server.stop().unwrap().end().unwrap();
    stop_sims.store(true, Ordering::Release);
    for sim in sims {
        sim.join().unwrap();
    }
    let _ = std::fs::remove_dir_all(&dir);
}

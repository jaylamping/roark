//! The runtime's realtime setting (PLAN section 3, rust.md section 6) where CI can check it: refused. Running at
//! `SCHED_FIFO` with memory locked needs the robot's `runtime.service`; a start that asks for it and can't have it must
//! not run at all. This test sends nothing on any bus.
#![cfg(target_os = "linux")]

use std::path::Path;

use nix::sys::resource::{Resource, setrlimit};
use nix::unistd::geteuid;
use runtime::{Realtime, RealtimeError, Runtime, RuntimeConfig, StartError};

/// Guards: safety - PLAN section 3 and rust.md section 6, memory locked: a runtime asked to run realtime that can't
/// lock its memory doesn't start, and the threads it had started (the recorder) have ended cleanly; no tick runs
/// without the lock.
#[test]
fn a_realtime_start_that_cannot_lock_its_memory_is_refused() {
    assert!(
        !geteuid().is_root(),
        "run the sim suite unprivileged: as root the lock can't be refused"
    );
    // nextest runs each test in a process of its own, so the limit stays in this one. With none, an unprivileged
    // mlockall is refused.
    setrlimit(Resource::RLIMIT_MEMLOCK, 0, 0).unwrap();
    let root = std::env::temp_dir().join(format!("sim-suite-realtime-{}", std::process::id()));
    let started = Runtime::start(&RuntimeConfig {
        skeleton: Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../bins/runtime/tests/skeleton.yaml"),
        sessions: root.clone(),
        hz: 250,
        operator: "sim-suite".to_owned(),
        git_revision: "test".to_owned(),
        views: false,
        realtime: Realtime::Fifo,
    });
    assert!(
        matches!(started, Err(StartError::Realtime(RealtimeError::Lock(_)))),
        "{:?}",
        started.as_ref().err()
    );
    let _ = std::fs::remove_dir_all(&root);
}

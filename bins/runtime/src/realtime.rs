//! (rt) The realtime setting (PLAN section 3, rust.md section 6): the process's memory locked, and every bus thread
//! and the control thread at `SCHED_FIFO`. [`Runtime::start`](crate::Runtime::start) applies it before tick 0, so with
//! [`Realtime::Fifo`] no tick runs without it, and a start that can't have it is refused with every thread it started
//! ended. Pinning to cores waits for the isolation the measurement decides (deploy.md section 5).

use std::os::unix::thread::JoinHandleExt as _;
use std::thread::JoinHandle;

use nix::errno::Errno;
use nix::sys::mman::{MlockAllFlags, mlockall};
use thread_priority::unix::{
    RealtimeThreadSchedulePolicy, ThreadSchedulePolicy, set_thread_priority_and_policy,
};
use thread_priority::{ThreadPriority, ThreadPriorityValue};

/// Whether the runtime runs realtime.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Realtime {
    /// Memory locked and the bus and control threads at `SCHED_FIFO`, or no start. The robot's setting:
    /// `runtime.service` grants it (`LimitMEMLOCK`, `LimitRTPRIO`, `CAP_IPC_LOCK`, `CAP_SYS_NICE`).
    Fifo,
    /// Neither: every thread at the scheduler's default. For the sim suite and a run by hand off the robot, where the
    /// tick's timing isn't what is being tested.
    Off,
}

/// Each bus thread's `SCHED_FIFO` priority: the priority the realtime measurements ran `cyclictest` at
/// (docs/bench-results/realtime), above `PREEMPT_RT`'s interrupt threads (50 by default). Whether the CAN
/// controller's interrupt thread needs raising above it is for `can-bench` to measure.
pub const BUS_PRIORITY: u8 = 80;

/// The control thread's `SCHED_FIFO` priority: one below the buses, so its decision never delays a bus's send window.
pub const CONTROL_PRIORITY: u8 = 79;

/// Why the realtime setting couldn't be applied.
#[derive(Debug, thiserror::Error)]
pub enum RealtimeError {
    /// `mlockall` was refused.
    #[error(
        "can't lock memory ({0}): run under runtime.service (LimitMEMLOCK, CAP_IPC_LOCK), or with --no-realtime off \
         the robot"
    )]
    Lock(Errno),
    /// A thread's `SCHED_FIFO` priority was refused.
    #[error(
        "can't run thread {thread} at SCHED_FIFO {priority} ({reason}): run under runtime.service (LimitRTPRIO, \
         CAP_SYS_NICE), or with --no-realtime off the robot"
    )]
    Priority {
        /// The thread's name.
        thread: String,
        /// The priority asked for.
        priority: u8,
        /// The scheduler's answer.
        reason: String,
    },
}

/// With [`Realtime::Fifo`], lock every page the process has and will have: no page fault in a tick. Called before the
/// realtime threads are spawned, so their stacks are locked as they are made.
pub(crate) fn lock_memory(realtime: Realtime) -> Result<(), RealtimeError> {
    match realtime {
        Realtime::Fifo => mlockall(MlockAllFlags::MCL_CURRENT | MlockAllFlags::MCL_FUTURE)
            .map_err(RealtimeError::Lock),
        Realtime::Off => Ok(()),
    }
}

/// With [`Realtime::Fifo`], put a thread just spawned at `SCHED_FIFO` `priority`, before its first tick (the
/// schedule's origin is `ORIGIN_PERIODS` out).
pub(crate) fn raise<T>(
    realtime: Realtime,
    thread: &JoinHandle<T>,
    priority: u8,
) -> Result<(), RealtimeError> {
    if realtime == Realtime::Off {
        return Ok(());
    }
    let refused = |reason: String| RealtimeError::Priority {
        thread: thread.thread().name().unwrap_or("unnamed").to_owned(),
        priority,
        reason,
    };
    let value = ThreadPriorityValue::try_from(priority).map_err(refused)?;
    set_thread_priority_and_policy(
        thread.as_pthread_t(),
        ThreadPriority::Crossplatform(value),
        ThreadSchedulePolicy::Realtime(RealtimeThreadSchedulePolicy::Fifo),
    )
    .map_err(|e| {
        refused(if let thread_priority::Error::OS(code) = e {
            Errno::from_raw(code).to_string()
        } else {
            e.to_string()
        })
    })
}

//! Starting and ending the runtime on Linux: the session, one bus thread per planned bus and the control thread, all on
//! one schedule origin, wired with bounded rings made before the first tick.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::thread::JoinHandle;
use std::time::Duration;

use can::{BusConfig, BusExit, BusLinks, BusRunError, Counters, Snapshot, Timing, TimingError};
use rtrb::{Consumer, Producer, RingBuffer};
use safety::Cause;
use skeleton::JointName;
use telemetry::{
    BusInfo, RING_BATCHES, RING_EVENTS, RecordError, Recorder, Recording, Session, SessionInfo,
    SkeletonRef, Stage,
};

use crate::clock::{Schedule, mono_now, wall_ns};
use crate::control::{self, BusEnds, ControlExit, ControlLinks, View};
use crate::dispatch::BusOrders;
use crate::enable::{Enable, EnableReply, SLOW_RING, SlowEnds};
use crate::events::Events;
use crate::identity::{IdentityReply, IdentityRequest};
use crate::latch::StopLatch;
use crate::plan::{BusPlan, PlanError, offline, plan};
use crate::realtime::{self, BUS_PRIORITY, CONTROL_PRIORITY, Realtime, RealtimeError};
use crate::request::{Clear, Reply, Scope};
use crate::roster::{JointSet, Roster, TooManyJoints, UnknownJoint};

/// Ring sizes: a tick's worth of traffic with room to spare. The bus takes the newest batch, so a few are plenty.
const COMMANDS: usize = 4;
/// Snapshots from a bus: control reads every tick, so a few cover a late pass.
const SNAPSHOTS: usize = 8;
/// Orders to a bus, and re-arm answers back.
const ORDERS: usize = 16;
/// Clears and enables in, their replies and views out.
const REQUESTS: usize = 64;
/// Scans and set-IDs in, and their replies out: one runs at a time, and a reply holds a whole scan's table.
const IDENTITY: usize = 4;
/// How far out the schedule's origin is, in periods: time for every thread to be spawned and asleep before tick 0 (a
/// spawn takes far less than a period), and short enough that nobody waits on it. A thread that starts late anyway runs
/// from the tick in progress and counts the ones it missed.
const ORIGIN_PERIODS: u64 = 4;

/// How the runtime is started.
#[derive(Clone, Debug)]
pub struct RuntimeConfig {
    /// The skeleton file (`config/skeleton.yaml`).
    pub skeleton: PathBuf,
    /// Where sessions are recorded (`/var/lib/robot/sessions` on the Pi).
    pub sessions: PathBuf,
    /// Ticks a second, every bus alike (250 by default, PLAN item 3).
    pub hz: u64,
    /// Who started it, for the session's header.
    pub operator: String,
    /// The git revision the binary was built from, with `-dirty` if the tree had changes.
    pub git_revision: String,
    /// Whether anyone reads [`Runtime::views`]; without a reader control doesn't make them.
    pub views: bool,
    /// Memory locked and the bus and control threads at `SCHED_FIFO` ([`Realtime::Fifo`], the robot's), or neither.
    pub realtime: Realtime,
}

/// Why the runtime didn't start. Nothing is left running when it doesn't.
#[derive(Debug, thiserror::Error)]
pub enum StartError {
    /// The skeleton didn't load.
    #[error("the skeleton didn't load: {0}")]
    Skeleton(#[from] skeleton::LoadError),
    /// The skeleton's buses can't be run.
    #[error(transparent)]
    Plan(#[from] PlanError),
    /// The skeleton has more joints than the runtime holds.
    #[error(transparent)]
    Roster(#[from] TooManyJoints),
    /// The tick rate gives timing the bus layer refuses.
    #[error("{hz} Hz: {source}")]
    Timing {
        /// The rate asked for.
        hz: u64,
        /// Why it's refused.
        source: TimingError,
    },
    /// The session couldn't be started or recorded.
    #[error("the session couldn't start: {0}")]
    Record(#[from] RecordError),
    /// A thread couldn't be started.
    #[error("a thread couldn't start: {0}")]
    Thread(io::Error),
    /// The monotonic clock couldn't be read for the schedule.
    #[error("the clock couldn't be read: {0}")]
    Clock(io::Error),
    /// A bus thread couldn't be started.
    #[error(transparent)]
    Bus(#[from] BusRunError),
    /// [`Realtime::Fifo`] was asked for and refused.
    #[error(transparent)]
    Realtime(#[from] RealtimeError),
    /// The start failed, and ending the threads already started didn't end cleanly either. They have all ended.
    #[error("{error}; ending the threads already started: {unwind}")]
    Unwound {
        /// Why the start failed.
        error: Box<StartError>,
        /// How the unwind failed.
        unwind: EndError,
    },
}

/// What the runtime started with, for its startup log (logging.md section 4: startup logs what was checked).
#[derive(Clone, Debug)]
pub struct StartInfo {
    /// The bus threads, in the order replies and views name them.
    pub plans: Vec<BusPlan>,
    /// Each bus socket's settings as the session records them (bitrate, timestamps, receive and error filters), in plan
    /// order.
    pub sockets: Vec<BusInfo>,
    /// Each bus socket's receive buffer as the kernel reports it, in plan order.
    pub receive_buffer_bytes: Vec<usize>,
    /// Each bus's interface as checked against the skeleton, in plan order.
    pub interfaces: Vec<can::Interface>,
    /// The joints on no bus.
    pub offline: Vec<JointName>,
    /// Every joint, where it is wired and what its preflight checks, in the order enables and their replies name them.
    pub roster: Roster,
    /// The skeleton file and the hash of exactly the bytes loaded.
    pub skeleton: SkeletonRef,
    /// The session's directory.
    pub session: PathBuf,
    /// The session's monotonic clock origin (same epoch as `Snapshot` `read_ns` timestamps).
    pub epoch: telemetry::Epoch,
}

/// A running runtime: stops, clears, enables, scans and set-IDs in, their replies and each bus's newest snapshot out.
pub struct Runtime {
    /// The operator's clears. Each is answered once per bus its limb is on (by the bus, or refused `Busy`, `BusEnded`
    /// or `Ending`), or once with no bus when the limb is on none (`Offline`). A clear pushed after the run has
    /// [`finished`](Runtime::finished) gets no reply: nobody takes it.
    pub clears: Producer<Clear>,
    /// The answers to clears.
    pub replies: Consumer<Reply>,
    /// The operator's enables, of joints named by [`Runtime::joints`]. Each is answered once: enabled and held, or
    /// refused. An enable pushed after the run has [`finished`](Runtime::finished) gets no reply.
    pub enables: Producer<Enable>,
    /// The answers to enables.
    pub enable_replies: Consumer<EnableReply>,
    /// The operator's scans and set-IDs, run one at a time, in turn, and never beside an enable. Each is answered once.
    /// One pushed after the run has [`finished`](Runtime::finished) gets no reply.
    pub identity: Producer<IdentityRequest>,
    /// The answers to scans and set-IDs.
    pub identity_replies: Consumer<IdentityReply>,
    /// Each bus's newest snapshot, once a tick, when [`RuntimeConfig::views`] asked for them.
    pub views: Option<Consumer<View>>,
    stops: Arc<StopLatch>,
    finished: Arc<AtomicBool>,
    progress: Arc<AtomicU64>,
    info: StartInfo,
    threads: Threads,
}

/// The tick at `hz`, checked.
fn checked_timing(hz: u64) -> Result<Timing, StartError> {
    let timing = Timing::at_hz(hz);
    timing
        .check()
        .map_err(|source| StartError::Timing { hz, source })?;
    Ok(timing)
}

/// How one bus thread ended.
#[derive(Debug)]
pub struct BusEnd {
    /// The interface.
    pub name: String,
    /// Its last snapshot; `None` if it ended before its first tick.
    pub last: Option<Snapshot>,
    /// Its counters as it ended.
    pub counters: Counters,
    /// The first socket or clock error it met.
    pub error: Option<io::Error>,
}

/// How the runtime ended.
#[derive(Debug)]
pub struct RuntimeExit {
    /// Each bus thread, in plan order.
    pub buses: Vec<BusEnd>,
    /// The control thread.
    pub control: ControlExit,
    /// The recording's totals.
    pub recording: telemetry::wire::End,
}

/// Why the runtime didn't end cleanly. Every thread has ended either way.
#[derive(Debug, thiserror::Error)]
pub enum EndError {
    /// A thread panicked. Release builds abort on panic, so only a test build sees this.
    #[error("a thread panicked")]
    Panicked,
    /// The recording didn't close cleanly.
    #[error("the recording didn't close: {0}")]
    Record(#[from] RecordError),
}

/// Every thread the runtime started, ended in one place.
struct Threads {
    /// The run's end, which is also every bus thread's exit flag.
    end: Arc<AtomicBool>,
    control: Option<JoinHandle<ControlExit>>,
    buses: Vec<(String, JoinHandle<BusExit>)>,
    recorder: Option<Recorder>,
}

impl Runtime {
    /// Load the skeleton, start the session, and start every bus thread and the control thread on one schedule origin.
    /// Nothing is enabled: the runtime never enables on its own.
    ///
    /// # Errors
    /// The skeleton, the timing, the session, the clock or a thread failed; any thread already started is ended first.
    pub fn start(config: &RuntimeConfig) -> Result<Self, StartError> {
        // Read once: the session's hash is of exactly the bytes parsed.
        let text = skeleton::read(&config.skeleton)?;
        let skeleton = skeleton::parse(&text)?;
        let plans = plan(&skeleton)?;
        let roster = Roster::new(&skeleton, &plans)?;
        let timing = checked_timing(config.hz)?;
        let skeleton_ref = SkeletonRef::of(&config.skeleton, text.as_bytes());
        let sockets = sockets(&plans);
        let session = start_session(config, stage(&plans)?, &skeleton_ref, &sockets)?;
        let session_dir = session.dir().to_path_buf();
        let (mut recording, recorders) = Recording::new(session, RING_BATCHES);
        let events = recording.events(roster.names(), RING_EVENTS);
        let epoch = recording.epoch();
        let health = recording.health();
        let mut threads = Threads {
            end: Arc::new(AtomicBool::new(false)),
            control: None,
            buses: Vec::new(),
            recorder: Some(Recorder::spawn(recording).map_err(StartError::Thread)?),
        };
        // Before the realtime threads, so their stacks are locked as they are made; the recorder's was made above and
        // is locked now.
        if let Err(e) = realtime::lock_memory(config.realtime) {
            return Err(threads.unwind(e.into()));
        }

        let start = mono_now() + Duration::from_nanos(ORIGIN_PERIODS * timing.period_ns);
        let buses =
            match threads.spawn_buses(&plans, recorders, timing, epoch, start, config.realtime) {
                Ok(b) => b,
                Err(e) => return Err(threads.unwind(e)),
            };
        // The origin is after the epoch (the recording was made first), so tick times on the epoch are the origin's plus
        // their offset.
        let origin_ns = epoch.ns(start);
        let schedule = match Schedule::new(start, timing.period_ns) {
            Ok(s) => s,
            Err(e) => return Err(threads.unwind(StartError::Clock(e))),
        };
        let stops = Arc::new(StopLatch::default());
        let finished = Arc::new(AtomicBool::new(false));
        let progress = Arc::new(AtomicU64::new(0));
        let (clears, clears_rx) = RingBuffer::new(REQUESTS);
        let (replies_tx, replies) = RingBuffer::new(REQUESTS);
        let (enables, enables_rx) = RingBuffer::new(REQUESTS);
        let (enable_replies_tx, enable_replies) = RingBuffer::new(REQUESTS);
        let (identity, identity_rx) = RingBuffer::new(IDENTITY);
        let (identity_replies_tx, identity_replies) = RingBuffer::new(IDENTITY);
        let (views_tx, views) = views(config.views);
        let links = ControlLinks {
            buses: buses.ends,
            orders: buses.orders,
            stops: Arc::clone(&stops),
            clears: clears_rx,
            replies: replies_tx,
            roster: roster.clone(),
            slow: buses.slow,
            enables: enables_rx,
            enable_replies: enable_replies_tx,
            identity: identity_rx,
            identity_replies: identity_replies_tx,
            health,
            events: Events::new(Some(events), &roster),
            views: views_tx,
            end: Arc::clone(&threads.end),
            finished: Arc::clone(&finished),
            progress: Arc::clone(&progress),
        };
        match spawn_control(plans.clone(), schedule, origin_ns, timing, links) {
            Ok(handle) => {
                // Kept before the refusal is acted on, so the unwind ends it.
                let raised = realtime::raise(config.realtime, &handle, CONTROL_PRIORITY);
                threads.control = Some(handle);
                if let Err(e) = raised {
                    return Err(threads.unwind(e.into()));
                }
            }
            Err(e) => return Err(threads.unwind(StartError::Thread(e))),
        }
        Ok(Self {
            clears,
            replies,
            enables,
            enable_replies,
            identity,
            identity_replies,
            views,
            stops,
            finished,
            progress,
            info: StartInfo {
                plans,
                sockets,
                receive_buffer_bytes: buses.receive_buffer_bytes,
                interfaces: buses.interfaces,
                offline: offline(&skeleton),
                roster,
                skeleton: skeleton_ref,
                session: session_dir,
                epoch,
            },
            threads,
        })
    }

    /// What the runtime started with.
    #[must_use]
    pub const fn info(&self) -> &StartInfo {
        &self.info
    }

    /// The session's directory.
    #[must_use]
    pub fn session(&self) -> &Path {
        &self.info.session
    }

    /// The joints named, for an [`Enable`].
    ///
    /// # Errors
    /// The first name the skeleton doesn't have.
    pub fn joints<'a>(
        &self,
        names: impl IntoIterator<Item = &'a str>,
    ) -> Result<JointSet, UnknownJoint> {
        self.info.roster.set(names)
    }

    /// The operator's stop of `scope`: always accepted, never waits, and taken by control ahead of any clear on its
    /// next pass (PLAN item 3a).
    pub fn stop(&self, scope: Scope) {
        self.stops.ask(scope, Cause::Operator);
    }

    /// Set once the control thread has ended: after [`Runtime::end`], or on its own when its clock failed or a bus
    /// thread ended, in which case every bus has stopped its drives and the owner should end the runtime.
    #[must_use]
    pub fn finished(&self) -> Arc<AtomicBool> {
        Arc::clone(&self.finished)
    }

    /// The count of control passes that made progress: passes in which every bus had published that tick's
    /// snapshot (the rule is `control::progressing`). It stops rising when the control thread hangs, when any bus falls
    /// behind, and once the run ends. The binary feeds systemd's watchdog only while it rises (PLAN item 3).
    #[must_use]
    pub fn progress(&self) -> Arc<AtomicU64> {
        Arc::clone(&self.progress)
    }

    /// End the run: every bus stops its limbs and ends once control has taken a snapshot showing every limb at rest (or,
    /// should control stop reading, after its exit wait's limit), then control ends and the recording closes. Clears
    /// still queued are refused `Ending`.
    ///
    /// # Errors
    /// A thread panicked, or the recording didn't close cleanly.
    pub fn end(mut self) -> Result<RuntimeExit, EndError> {
        self.threads.end()
    }
}

impl Drop for Runtime {
    /// A runtime dropped without [`Runtime::end`] still stops its drives and ends its threads.
    fn drop(&mut self) {
        if self.threads.running() {
            // A drop has nobody to hand the error to, and every thread has ended either way (EndError says so); the
            // owner who wants the outcome calls `end`.
            let _ = self.threads.end();
        }
    }
}

/// Every bus thread as started: control's ends of their rings, and what the startup log reports, in plan order.
struct Buses {
    ends: Vec<BusEnds>,
    orders: Vec<BusOrders>,
    slow: Vec<SlowEnds>,
    receive_buffer_bytes: Vec<usize>,
    interfaces: Vec<can::Interface>,
}

impl Threads {
    /// Start a bus thread per plan, each at [`BUS_PRIORITY`] under [`Realtime::Fifo`], on the schedule's origin
    /// `start`. Each thread is kept as soon as it is spawned, so on an error the unwind ends every one started.
    fn spawn_buses(
        &mut self,
        plans: &[BusPlan],
        recorders: Vec<telemetry::BusRecorder>,
        timing: Timing,
        epoch: telemetry::Epoch,
        start: std::time::Instant,
        realtime: Realtime,
    ) -> Result<Buses, StartError> {
        let mut buses = Buses {
            ends: Vec::new(),
            orders: Vec::new(),
            slow: Vec::new(),
            receive_buffer_bytes: Vec::new(),
            interfaces: Vec::new(),
        };
        for (p, recorder) in plans.iter().zip(recorders) {
            let bus = spawn_bus(p, timing, recorder, epoch, start, &self.end)?;
            let raised = realtime::raise(realtime, &bus.thread, BUS_PRIORITY);
            self.buses.push((p.name.clone(), bus.thread));
            raised?;
            buses.ends.push(bus.ends);
            buses.orders.push(bus.orders);
            buses.slow.push(bus.slow);
            buses.receive_buffer_bytes.push(bus.receive_buffer_bytes);
            buses.interfaces.push(bus.interface);
        }
        Ok(buses)
    }

    fn running(&self) -> bool {
        self.control.is_some() || !self.buses.is_empty() || self.recorder.is_some()
    }

    /// End every thread after a failed start, keeping the start's error first.
    fn unwind(mut self, error: StartError) -> StartError {
        match self.end() {
            Ok(_) => error,
            Err(unwind) => StartError::Unwound {
                error: Box::new(error),
                unwind,
            },
        }
    }

    /// Ask every thread to end and join them: control (which takes the buses' last snapshots while they stop), then
    /// the buses, then the recorder. With no control thread, nobody takes the buses' snapshots; they end on their exit
    /// wait's limit.
    fn end(&mut self) -> Result<RuntimeExit, EndError> {
        self.end.store(true, Ordering::Release);
        let mut panicked = false;
        let control = match self.control.take().map(JoinHandle::join) {
            Some(Ok(exit)) => exit,
            Some(Err(_)) => {
                panicked = true;
                ControlExit::default()
            }
            None => ControlExit::default(),
        };
        let mut buses = Vec::new();
        let mut recorders = Vec::new();
        for (name, handle) in self.buses.drain(..) {
            match handle.join() {
                Ok(exit) => {
                    recorders.push(exit.recorder);
                    buses.push(BusEnd {
                        name,
                        last: exit.last,
                        counters: exit.counters,
                        error: exit.error,
                    });
                }
                Err(_) => panicked = true,
            }
        }
        let recording = match self.recorder.take() {
            Some(r) => r.close(recorders)?,
            None => telemetry::wire::End {
                buses: Vec::new(),
                events: telemetry::wire::EventTotals::default(),
            },
        };
        if panicked {
            return Err(EndError::Panicked);
        }
        Ok(RuntimeExit {
            buses,
            control,
            recording,
        })
    }
}

/// Every bus's interface, checked before the session exists, so a refused start leaves no session behind and a run on
/// any real bus is recorded as a bench session, never as sim.
fn stage(plans: &[BusPlan]) -> Result<Stage, BusRunError> {
    let interfaces = plans
        .iter()
        .map(|p| can::check_interface(&p.name, &p.interface))
        .collect::<Result<Vec<_>, _>>()?;
    Ok(stage_of(&interfaces))
}

/// A session is sim only when every bus is: one real bus makes it a bench session.
fn stage_of(interfaces: &[can::Interface]) -> Stage {
    if interfaces
        .iter()
        .any(|i| matches!(i, can::Interface::Real(_)))
    {
        Stage::Bench
    } else {
        Stage::Vcan
    }
}

/// The session, recorded with what the runtime starts from.
fn start_session(
    config: &RuntimeConfig,
    stage: Stage,
    skeleton: &SkeletonRef,
    sockets: &[BusInfo],
) -> Result<Session, RecordError> {
    Session::start(
        &config.sessions,
        SessionInfo {
            git_revision: config.git_revision.clone(),
            operator: config.operator.clone(),
            stage,
            skeleton: skeleton.clone(),
            buses: sockets.to_vec(),
        },
        wall_ns(),
    )
}

/// The control thread, on the buses' schedule.
fn spawn_control(
    plans: Vec<BusPlan>,
    schedule: Schedule,
    origin_ns: u64,
    timing: Timing,
    links: ControlLinks,
) -> io::Result<JoinHandle<ControlExit>> {
    std::thread::Builder::new()
        .name("control".to_owned())
        .spawn(move || control::run(&plans, &schedule, origin_ns, timing, links))
}

/// Each bus's socket, as the session records it.
fn sockets(plans: &[BusPlan]) -> Vec<BusInfo> {
    plans
        .iter()
        .map(|p| can::bus_info(&p.name, p.bitrate_bps))
        .collect()
}

/// The views' ring, when anyone reads them.
fn views(on: bool) -> (Option<Producer<View>>, Option<Consumer<View>>) {
    if on {
        let (tx, rx) = RingBuffer::new(REQUESTS);
        (Some(tx), Some(rx))
    } else {
        (None, None)
    }
}

/// A bus thread as started.
struct SpawnedBus {
    thread: JoinHandle<BusExit>,
    /// Control's ends of its rings.
    ends: BusEnds,
    orders: BusOrders,
    slow: SlowEnds,
    receive_buffer_bytes: usize,
    interface: can::Interface,
}

/// One bus thread, control's ends of its rings, and its socket's receive buffer.
fn spawn_bus(
    p: &BusPlan,
    timing: Timing,
    recorder: telemetry::BusRecorder,
    epoch: telemetry::Epoch,
    start: std::time::Instant,
    exit: &Arc<AtomicBool>,
) -> Result<SpawnedBus, BusRunError> {
    let (commands, commands_rx) = RingBuffer::new(COMMANDS);
    let (snapshots_tx, snapshots) = RingBuffer::new(SNAPSHOTS);
    let (orders, orders_rx): (Producer<_>, Consumer<_>) = RingBuffer::new(ORDERS);
    let (rearmed_tx, rearmed) = RingBuffer::new(ORDERS);
    let (requests_tx, requests) = RingBuffer::new(SLOW_RING);
    let (results, results_rx) = RingBuffer::new(SLOW_RING);
    let spawned = can::spawn(
        BusConfig {
            name: p.name.clone(),
            interface: p.interface.clone(),
            drives: p.drives.clone(),
            timing,
        },
        BusLinks {
            commands: commands_rx,
            snapshots: snapshots_tx,
            recorder,
            requests,
            results,
            orders: orders_rx,
            rearmed: rearmed_tx,
            epoch,
            start,
            exit: Arc::clone(exit),
        },
    )?;
    Ok(SpawnedBus {
        thread: spawned.thread,
        ends: BusEnds {
            commands,
            snapshots,
            rearmed,
        },
        orders: BusOrders::new(orders),
        slow: SlowEnds::new(requests_tx, results_rx),
        receive_buffer_bytes: spawned.receive_buffer_bytes,
        interface: spawned.interface,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Guards: safety - a run on any real bus is recorded as a bench session, never as sim, which logging.md lets be
    /// deleted on its own.
    #[test]
    fn one_real_bus_makes_a_bench_session() {
        let real = can::Interface::Real(can::RealInterface {
            driver: "mcp251xfd".to_owned(),
            bitrate_bps: 1_000_000,
            sample_point: "0.750".to_owned(),
            state: "ERROR-ACTIVE".to_owned(),
            modes: Vec::new(),
            restart_ms: None,
            clock_hz: None,
            txqueuelen: None,
        });
        let rows = [
            (vec![can::Interface::Sim, can::Interface::Sim], Stage::Vcan),
            (vec![can::Interface::Sim, real.clone()], Stage::Bench),
            (vec![real], Stage::Bench),
        ];
        for (interfaces, stage) in rows {
            assert_eq!(stage_of(&interfaces), stage, "{interfaces:?}");
        }
    }
}

//! Local Unix-domain socket `api` server (PLAN item 3a, conventions/architecture.md section 1).
//!
//! Runs on one non-realtime thread (`api-server`) that owns the [`Runtime`] handles, drains `Runtime::views`
//! continuously, serves one request per connection with bounded timeouts, enforces `skeleton_sha256` and OS peer UID
//! motion authority (`SO_PEERCRED`), and deduplicates mutating requests by `Request::id`. On shutdown, joining the
//! server hands [`Runtime`] back so the caller can run [`Runtime::end`].

use std::collections::VecDeque;
use std::fs;
use std::io::{self, BufReader};
use std::os::unix::fs::PermissionsExt as _;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread::{self, JoinHandle};
use std::time::{Duration, Instant};

use api::{
    ApiResult, BusStatus, Command, JointStatus, LimbStatus, RefusalCode, Request, Response,
    ScanEntry, ScanEntryKind, Scope as WireScope, StatusSnapshot, read_message, write_message,
};
use can::{BusError, LimbState, Snapshot};
use nix::sys::socket::{getsockopt, sockopt::PeerCredentials};
use nix::time::{ClockId, clock_gettime};
use robstride::{DeviceId, Mode, StatusFault, Uid};
use skeleton::LimbName;

use crate::clock::mono_now;
use crate::enable::{Enable, EnableRefused};
use crate::identity::{Answer, IdentityAsk, IdentityDone, IdentityRefused, IdentityRequest};
use crate::request::{Clear, ClearRefused, Scope, route_clear};
use crate::start::Runtime;

/// Socket read/write timeout for one client connection.
const CLIENT_IO_TIMEOUT: Duration = Duration::from_secs(2);
/// Poll interval when waiting for a new connection or a control-thread reply.
const POLL_STEP: Duration = Duration::from_millis(5);
/// Maximum wait for a `clear` reply from control.
const CLEAR_TIMEOUT: Duration = Duration::from_secs(2);
/// Maximum wait for an `enable` reply from control.
const ENABLE_TIMEOUT: Duration = Duration::from_secs(5);
/// Maximum wait for a `scan` reply (127 IDs at 250 Hz, with retries).
const SCAN_TIMEOUT: Duration = Duration::from_secs(15);
/// Maximum wait for a `set_id` reply from control.
const SET_ID_TIMEOUT: Duration = Duration::from_secs(10);
/// Maximum number of completed mutating request IDs cached for idempotency on reconnect.
const MAX_CACHED_IDS: usize = 64;

/// Configuration for [`ApiServer::spawn`].
#[derive(Clone, Debug)]
pub struct ApiServerConfig {
    /// Unix-domain socket path to bind (e.g. `/run/robot/api.sock`).
    pub socket: PathBuf,
    /// When set, only this UID (and root UID 0) may run `enable` and `clear` (PLAN item 3a).
    pub operator_uid: Option<u32>,
    /// Configured bus loop frequency in Hz (reported in `StatusSnapshot`).
    pub hz: u32,
    /// Embedded git revision (reported in `StatusSnapshot`).
    pub build: String,
}

/// Failure starting the local `api` socket server.
#[derive(Debug, thiserror::Error)]
pub enum ApiServerError {
    /// Could not bind or configure the Unix-domain socket.
    #[error("can't bind api socket {}: {source}", path.display())]
    Bind {
        /// Socket path.
        path: PathBuf,
        /// Underlying OS error.
        #[source]
        source: io::Error,
    },
    /// Could not spawn the `api-server` thread.
    #[error("can't spawn api-server thread: {0}")]
    Thread(io::Error),
    /// The `api-server` thread panicked.
    #[error("api-server thread panicked")]
    Panicked,
}

/// Handle to the running `api-server` thread.
pub struct ApiServer {
    socket: PathBuf,
    stop: Arc<AtomicBool>,
    thread: JoinHandle<Runtime>,
}

impl ApiServer {
    /// Bind the Unix-domain socket and spawn the non-realtime `api-server` thread owning `runtime`.
    ///
    /// # Errors
    /// Returns [`ApiServerError`] if the socket cannot be bound/configured or the thread cannot be spawned.
    pub fn spawn(
        runtime: Runtime,
        config: ApiServerConfig,
        stop: Arc<AtomicBool>,
    ) -> Result<Self, ApiServerError> {
        let listener = bind_socket(&config.socket)?;
        let socket = config.socket.clone();
        let stop_flag = Arc::clone(&stop);
        let builder = thread::Builder::new().name("api-server".to_owned());
        let handle = match builder.spawn(move || serve(runtime, &listener, config, &stop_flag)) {
            Ok(h) => h,
            Err(e) => {
                let _ = fs::remove_file(&socket);
                return Err(ApiServerError::Thread(e));
            }
        };
        Ok(Self {
            socket,
            stop,
            thread: handle,
        })
    }

    /// Signal the `api-server` thread to exit, unlink the socket, and return ownership of [`Runtime`].
    ///
    /// # Errors
    /// Returns [`ApiServerError::Panicked`] if the `api-server` thread panicked (aborts in release builds).
    pub fn stop(self) -> Result<Runtime, ApiServerError> {
        self.stop.store(true, Ordering::Release);
        let res = self.thread.join().map_err(|_| ApiServerError::Panicked);
        let _ = fs::remove_file(&self.socket);
        res
    }
}

fn bind_socket(path: &PathBuf) -> Result<UnixListener, ApiServerError> {
    if path.exists() {
        let _ = fs::remove_file(path);
    }
    let listener = UnixListener::bind(path).map_err(|source| ApiServerError::Bind {
        path: path.clone(),
        source,
    })?;
    // Local users connect over the Unix socket; motion authority is enforced via SO_PEERCRED.
    fs::set_permissions(path, fs::Permissions::from_mode(0o666)).map_err(|source| {
        ApiServerError::Bind {
            path: path.clone(),
            source,
        }
    })?;
    listener
        .set_nonblocking(true)
        .map_err(|source| ApiServerError::Bind {
            path: path.clone(),
            source,
        })?;
    Ok(listener)
}

struct ServerState {
    runtime: Runtime,
    config: ApiServerConfig,
    latest: Vec<Option<Snapshot>>,
    next_tag: u64,
    cache: VecDeque<(String, Response)>,
}

impl ServerState {
    fn new(runtime: Runtime, config: ApiServerConfig) -> Self {
        let bus_count = runtime.info().plans.len();
        Self {
            runtime,
            config,
            latest: vec![None; bus_count],
            next_tag: 1,
            cache: VecDeque::with_capacity(MAX_CACHED_IDS),
        }
    }

    fn alloc_tag(&mut self) -> u64 {
        let t = self.next_tag;
        self.next_tag = self.next_tag.wrapping_add(1).max(1);
        t
    }

    fn drain_views(&mut self) {
        if let Some(views) = self.runtime.views.as_mut() {
            while let Ok(view) = views.pop() {
                if let Some(slot) = self.latest.get_mut(view.bus) {
                    *slot = Some(view.snapshot);
                }
            }
        }
    }

    fn cache_lookup(&self, id: &str) -> Option<&Response> {
        self.cache.iter().find(|(k, _)| k == id).map(|(_, v)| v)
    }

    fn cache_insert(&mut self, id: String, resp: Response) {
        if id.is_empty() {
            return;
        }
        if self.cache.len() >= MAX_CACHED_IDS {
            let _ = self.cache.pop_front();
        }
        self.cache.push_back((id, resp));
    }
}

#[expect(
    clippy::disallowed_methods,
    reason = "non-realtime api-server thread; never runs on the bus or control loop"
)]
fn wait_poll() {
    thread::sleep(POLL_STEP);
}

fn serve(
    runtime: Runtime,
    listener: &UnixListener,
    config: ApiServerConfig,
    stop: &AtomicBool,
) -> Runtime {
    let finished = runtime.finished();
    let mut state = ServerState::new(runtime, config);
    while !stop.load(Ordering::Acquire) && !finished.load(Ordering::Acquire) {
        state.drain_views();
        match listener.accept() {
            Ok((stream, _)) => handle_connection(&mut state, stream, stop),
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => wait_poll(),
            Err(_) => wait_poll(),
        }
    }
    state.runtime
}

fn handle_connection(state: &mut ServerState, mut stream: UnixStream, stop: &AtomicBool) {
    if stream.set_nonblocking(false).is_err()
        || stream.set_read_timeout(Some(CLIENT_IO_TIMEOUT)).is_err()
        || stream.set_write_timeout(Some(CLIENT_IO_TIMEOUT)).is_err()
    {
        return;
    }
    let peer_uid = getsockopt(&stream, PeerCredentials)
        .ok()
        .map(|creds| creds.uid());

    let Ok(read_stream) = stream.try_clone() else {
        return;
    };
    let mut reader = BufReader::new(read_stream);
    let req: Request = match read_message(&mut reader) {
        Ok(Some(r)) => r,
        Ok(None) | Err(_) => return,
    };

    let response = dispatch(state, req, peer_uid, stop);
    let _ = write_message(&mut stream, &response);
}

fn dispatch(
    state: &mut ServerState,
    req: Request,
    peer_uid: Option<u32>,
    stop: &AtomicBool,
) -> Response {
    let mutating = matches!(
        req.command,
        Command::Clear { .. }
            | Command::Enable { .. }
            | Command::Scan { .. }
            | Command::SetId { .. }
    );
    if mutating && let Some(cached) = state.cache_lookup(&req.id) {
        return cached.clone();
    }

    let id = req.id.clone();
    let result = if mutating {
        let expected = state.runtime.info().skeleton.sha256.as_str();
        if req.skeleton_sha256.as_deref() != Some(expected) {
            ApiResult::Refused {
                code: RefusalCode::SkeletonMismatch,
                rule: None,
                detail: format!("expected skeleton sha256 {expected}"),
            }
        } else if requires_operator(&req.command)
            && !is_authorized(state.config.operator_uid, peer_uid)
        {
            ApiResult::Refused {
                code: RefusalCode::Unauthorized,
                rule: None,
                detail: "caller UID is not authorized to enable or clear".to_owned(),
            }
        } else {
            run_command(state, req.command, stop)
        }
    } else {
        run_command(state, req.command, stop)
    };

    let resp = Response {
        id: id.clone(),
        result,
    };
    if mutating {
        state.cache_insert(id, resp.clone());
    }
    resp
}

const fn requires_operator(cmd: &Command) -> bool {
    matches!(cmd, Command::Enable { .. } | Command::Clear { .. })
}

const fn is_authorized(operator_uid: Option<u32>, peer_uid: Option<u32>) -> bool {
    match (operator_uid, peer_uid) {
        (None, _) => true,
        (Some(_), None) => false,
        (Some(op), Some(uid)) => uid == op || uid == 0,
    }
}

fn run_command(state: &mut ServerState, cmd: Command, stop: &AtomicBool) -> ApiResult {
    match cmd {
        Command::Status => {
            state.drain_views();
            ApiResult::Status(build_status(state))
        }
        Command::Stop { scope } => handle_stop(state, scope),
        Command::Clear { limb } => handle_clear(state, &limb, stop),
        Command::Enable { joints } => handle_enable(state, &joints, stop),
        Command::Scan { bus } => {
            handle_identity(state, &bus, IdentityAsk::Scan, SCAN_TIMEOUT, stop)
        }
        Command::SetId {
            bus,
            old_id,
            new_id,
        } => match (
            DeviceId::new(u64::from(old_id)),
            DeviceId::new(u64::from(new_id)),
        ) {
            (Ok(old), Ok(new)) => handle_identity(
                state,
                &bus,
                IdentityAsk::SetId { old, new },
                SET_ID_TIMEOUT,
                stop,
            ),
            (Err(e), _) | (_, Err(e)) => ApiResult::Refused {
                code: RefusalCode::InvalidRequest,
                rule: None,
                detail: e.to_string(),
            },
        },
    }
}

fn handle_stop(state: &ServerState, scope: WireScope) -> ApiResult {
    let internal = match &scope {
        WireScope::Robot => Scope::Robot,
        WireScope::Limb { limb } => match parse_limb(limb) {
            Some(l) => Scope::Limb(l),
            None => {
                return ApiResult::Refused {
                    code: RefusalCode::InvalidRequest,
                    rule: None,
                    detail: format!("unknown limb {limb}"),
                };
            }
        },
    };
    state.runtime.stop(internal);
    ApiResult::Stopped { scope }
}

fn handle_clear(state: &mut ServerState, limb_name: &str, stop: &AtomicBool) -> ApiResult {
    let Some(limb) = parse_limb(limb_name) else {
        return ApiResult::Refused {
            code: RefusalCode::InvalidRequest,
            rule: None,
            detail: format!("unknown limb {limb_name}"),
        };
    };
    let expected_buses: Vec<usize> = route_clear(&state.runtime.info().plans, limb)
        .map(|c| c.bus)
        .collect();
    let expected_replies = expected_buses.len().max(1);
    let tag = state.alloc_tag();

    if state.runtime.clears.push(Clear { tag, limb }).is_err() {
        return ApiResult::Refused {
            code: RefusalCode::Busy,
            rule: None,
            detail: "clear queue is full".to_owned(),
        };
    }

    let deadline: Instant = mono_now() + CLEAR_TIMEOUT;
    let mut cleared_buses = Vec::new();
    let mut first_err: Option<ClearRefused> = None;
    let mut seen = 0usize;

    while seen < expected_replies && mono_now() < deadline && !stop.load(Ordering::Acquire) {
        state.drain_views();
        while let Ok(reply) = state.runtime.replies.pop() {
            if reply.tag != tag {
                continue;
            }
            seen += 1;
            match reply.outcome {
                Ok(()) => {
                    if let Some(bus_idx) = reply.bus
                        && let Some(plan) = state.runtime.info().plans.get(bus_idx)
                    {
                        cleared_buses.push(plan.name.clone());
                    }
                }
                Err(e) => {
                    if first_err.is_none() {
                        first_err = Some(e);
                    }
                }
            }
        }
        if seen < expected_replies {
            wait_poll();
        }
    }

    if let Some(e) = first_err {
        return ApiResult::Refused {
            code: clear_refusal_code(e),
            rule: None,
            detail: e.to_string(),
        };
    }
    if seen < expected_replies {
        return ApiResult::Refused {
            code: RefusalCode::Internal,
            rule: None,
            detail: "timed out waiting for clear reply".to_owned(),
        };
    }
    ApiResult::Cleared {
        limb: limb.as_str().to_owned(),
        buses: cleared_buses,
    }
}

fn handle_enable(state: &mut ServerState, joint_names: &[String], stop: &AtomicBool) -> ApiResult {
    let joints = match state.runtime.joints(joint_names.iter().map(String::as_str)) {
        Ok(set) => set,
        Err(e) => {
            return ApiResult::Refused {
                code: RefusalCode::InvalidRequest,
                rule: None,
                detail: e.to_string(),
            };
        }
    };
    let tag = state.alloc_tag();
    if state.runtime.enables.push(Enable { tag, joints }).is_err() {
        return ApiResult::Refused {
            code: RefusalCode::Busy,
            rule: None,
            detail: "enable queue is full".to_owned(),
        };
    }

    let deadline = mono_now() + ENABLE_TIMEOUT;
    while mono_now() < deadline && !stop.load(Ordering::Acquire) {
        state.drain_views();
        while let Ok(reply) = state.runtime.enable_replies.pop() {
            if reply.tag != tag {
                continue;
            }
            return match reply.outcome {
                Ok(()) => ApiResult::Enabled {
                    joints: joint_names.to_vec(),
                },
                Err(e) => {
                    let (code, rule) = enable_refusal_info(&e);
                    ApiResult::Refused {
                        code,
                        rule,
                        detail: e.to_string(),
                    }
                }
            };
        }
        wait_poll();
    }
    ApiResult::Refused {
        code: RefusalCode::Internal,
        rule: None,
        detail: "timed out waiting for enable reply".to_owned(),
    }
}

fn handle_identity(
    state: &mut ServerState,
    bus_name: &str,
    ask: IdentityAsk,
    timeout: Duration,
    stop: &AtomicBool,
) -> ApiResult {
    let Some(bus) = state
        .runtime
        .info()
        .plans
        .iter()
        .position(|p| p.name == bus_name)
    else {
        return ApiResult::Refused {
            code: RefusalCode::InvalidRequest,
            rule: None,
            detail: format!("unknown bus {bus_name}"),
        };
    };

    let tag = state.alloc_tag();
    if state
        .runtime
        .identity
        .push(IdentityRequest { tag, bus, ask })
        .is_err()
    {
        return ApiResult::Refused {
            code: RefusalCode::Busy,
            rule: None,
            detail: "identity queue is full".to_owned(),
        };
    }

    let deadline = mono_now() + timeout;
    while mono_now() < deadline && !stop.load(Ordering::Acquire) {
        state.drain_views();
        while let Ok(reply) = state.runtime.identity_replies.pop() {
            if reply.tag != tag {
                continue;
            }
            return match reply.outcome {
                Ok(IdentityDone::Scanned(table)) => {
                    let entries = table
                        .heard()
                        .map(|(id, ans)| ScanEntry {
                            id: id.get(),
                            kind: match ans {
                                Answer::One(uid) => ScanEntryKind::Single {
                                    uid: format_uid(uid),
                                },
                                Answer::Several { .. } => ScanEntryKind::Duplicate,
                                Answer::Unsure | Answer::Silent => ScanEntryKind::Unsure,
                            },
                        })
                        .collect();
                    ApiResult::Scanned {
                        bus: bus_name.to_owned(),
                        entries,
                    }
                }
                Ok(IdentityDone::Moved { uid }) => match ask {
                    IdentityAsk::SetId { old, new } => ApiResult::Moved {
                        bus: bus_name.to_owned(),
                        old_id: old.get(),
                        new_id: new.get(),
                        uid: format_uid(uid),
                    },
                    IdentityAsk::Scan => ApiResult::Refused {
                        code: RefusalCode::Internal,
                        rule: None,
                        detail: "unexpected Moved reply for scan".to_owned(),
                    },
                },
                Err(e) => ApiResult::Refused {
                    code: identity_refusal_code(e),
                    rule: None,
                    detail: e.to_string(),
                },
            };
        }
        wait_poll();
    }

    ApiResult::Refused {
        code: RefusalCode::Internal,
        rule: None,
        detail: "timed out waiting for identity reply".to_owned(),
    }
}

fn build_status(state: &ServerState) -> StatusSnapshot {
    let info = state.runtime.info();
    let now_ns = clock_gettime(ClockId::CLOCK_MONOTONIC).ok().and_then(|ts| {
        let secs = u64::try_from(ts.tv_sec()).ok()?;
        let nanos = u64::try_from(ts.tv_nsec()).ok()?;
        secs.checked_mul(1_000_000_000)?.checked_add(nanos)
    });

    let mut buses = Vec::with_capacity(info.plans.len());
    let mut limbs = Vec::new();
    for (bus_idx, plan) in info.plans.iter().enumerate() {
        let snap = state.latest.get(bus_idx).copied().flatten();
        let bus_off = snap.is_some_and(|s| matches!(s.bus_error, Some(BusError::BusOff)));
        buses.push(BusStatus {
            bus: plan.name.clone(),
            tick: snap.map(|s| s.tick),
            bus_off,
            ended: false,
            error_frames: snap.map_or(0, |s| s.counters.error_frames),
        });
        for (limb_idx, limb_name) in plan.limbs.iter().enumerate() {
            let limb_state = snap
                .as_ref()
                .and_then(|s| s.limb(limb_idx))
                .map_or("unknown", |v| limb_state_str(v.state));
            limbs.push(LimbStatus {
                limb: limb_name.as_str().to_owned(),
                bus: plan.name.clone(),
                state: limb_state.to_owned(),
            });
        }
    }

    let mut joints = Vec::new();
    for idx in 0..info.roster.len() {
        let Some(rj) = info.roster.joint(idx) else {
            continue;
        };
        let Some(wire) = &rj.at else {
            continue;
        };
        let Some(plan) = info.plans.get(wire.bus) else {
            continue;
        };
        let Some(bus_drive) = plan.drives.get(wire.slot) else {
            continue;
        };
        let snap = state.latest.get(wire.bus).copied().flatten();
        let dview = snap.as_ref().and_then(|s| s.drive(wire.slot));
        let mode = dview
            .and_then(|d| d.mode)
            .map(|m| mode_str(m.mode).to_owned());
        let enabled = dview
            .and_then(|d| d.mode)
            .is_some_and(|m| m.mode == Mode::Run);
        let observed = dview.and_then(|d| d.observed);
        let fault_bits = observed.map(|o| fault_mask(o.status.header.faults));
        let feedback = observed.and_then(|o| {
            rj.target
                .as_ref()
                .ok()
                .and_then(|t| o.status.feedback(t.drive().model()).ok())
        });
        let reply_age_ms = match (now_ns, observed) {
            (Some(now), Some(obs)) => Some(ns_to_ms(now.saturating_sub(obs.read_ns))),
            _ => None,
        };
        joints.push(JointStatus {
            joint: rj.name.as_str().to_owned(),
            limb: rj.limb.as_str().to_owned(),
            bus: wire.name.as_str().to_owned(),
            id: bus_drive.device.get(),
            enabled,
            mode,
            fault_bits,
            position_rad: feedback.map(|f| f.position.get()),
            velocity_rad_s: feedback.map(|f| f.velocity.get()),
            torque_nm: feedback.map(|f| f.torque.get()),
            temperature_c: observed.map(|o| o.status.temperature.get()),
            reply_age_ms,
        });
    }

    StatusSnapshot {
        build: state.config.build.clone(),
        skeleton_path: info.skeleton.path.clone(),
        skeleton_sha256: info.skeleton.sha256.clone(),
        hz: state.config.hz,
        session_dir: info.session.display().to_string(),
        buses,
        limbs,
        joints,
        offline_joints: info.offline.iter().map(|j| j.as_str().to_owned()).collect(),
    }
}

fn parse_limb(name: &str) -> Option<LimbName> {
    LimbName::ALL.into_iter().find(|l| l.as_str() == name)
}

const fn limb_state_str(state: LimbState) -> &'static str {
    match state {
        LimbState::Idle => "idle",
        LimbState::Active => "active",
        LimbState::Stopping { .. } => "stopping",
        LimbState::Stopped => "stopped",
    }
}

const fn mode_str(mode: Mode) -> &'static str {
    match mode {
        Mode::Reset => "reset",
        Mode::Calibration => "calibration",
        Mode::Run => "run",
    }
}

fn fault_mask(faults: robstride::StatusFaults) -> u8 {
    let mut bits = 0u8;
    for (idx, fault) in StatusFault::ALL.into_iter().enumerate() {
        if faults.contains(fault)
            && let Ok(shift) = u32::try_from(idx)
        {
            bits |= 1u8.wrapping_shl(shift);
        }
    }
    bits
}

fn ns_to_ms(ns: u64) -> f64 {
    let clamped = u32::try_from(ns / 1_000).unwrap_or(u32::MAX);
    f64::from(clamped) / 1_000.0
}

fn format_uid(uid: Uid) -> String {
    let mut out = String::with_capacity(16);
    for b in uid.0 {
        use std::fmt::Write as _;
        let _ = write!(out, "{b:02x}");
    }
    out
}

const fn clear_refusal_code(e: ClearRefused) -> RefusalCode {
    match e {
        ClearRefused::Bus(_) | ClearRefused::BusEnded => RefusalCode::Bus,
        ClearRefused::Offline => RefusalCode::InvalidRequest,
        ClearRefused::Busy => RefusalCode::Busy,
        ClearRefused::Ending => RefusalCode::Internal,
    }
}

fn enable_refusal_info(e: &EnableRefused) -> (RefusalCode, Option<String>) {
    let named = e.named();
    let rule = named.rule.map(|r| r.as_str().to_owned());
    let code = match e {
        EnableRefused::Empty | EnableRefused::UnknownJoint { .. } => RefusalCode::InvalidRequest,
        EnableRefused::Busy | EnableRefused::AlreadyEnabled { .. } => RefusalCode::Busy,
        EnableRefused::BusEnded { .. } => RefusalCode::Bus,
        EnableRefused::Ending => RefusalCode::Internal,
        EnableRefused::Logging
        | EnableRefused::Preflight { .. }
        | EnableRefused::Sequence { .. }
        | EnableRefused::Unseen { .. }
        | EnableRefused::ForeignHost { .. }
        | EnableRefused::LimbMate { .. } => RefusalCode::Safety,
    };
    (code, rule)
}

const fn identity_refusal_code(e: IdentityRefused) -> RefusalCode {
    match e {
        IdentityRefused::NoBus | IdentityRefused::SameId => RefusalCode::InvalidRequest,
        IdentityRefused::Busy => RefusalCode::Busy,
        IdentityRefused::Bus(_)
        | IdentityRefused::NotSent(_)
        | IdentityRefused::NotOne(_)
        | IdentityRefused::Taken(_)
        | IdentityRefused::BusEnded => RefusalCode::Bus,
        IdentityRefused::Unconfirmed { .. } => RefusalCode::Unconfirmed,
        IdentityRefused::Ending => RefusalCode::Internal,
    }
}

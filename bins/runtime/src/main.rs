//! The `runtime` binary: `runtime [--skeleton <file>] [--sessions <dir>] [--hz <n>] [--lock <file>] [--no-realtime]`.
//! Takes its lock first and refuses to start if it is held. It runs realtime (memory locked, the bus and control
//! threads at `SCHED_FIFO`) or not at all; `--no-realtime` is for the sim suite and runs by hand off the robot. It runs
//! until SIGINT or SIGTERM, or until the run ends on its own (a clock error or a bus thread that ended), then stops
//! every limb, waits for the buses to confirm, and closes the session. Under systemd (`Type=notify`) it says when it is
//! ready and when it stops, and feeds the watchdog only while the run makes progress (`Runtime::progress`).

#[cfg(target_os = "linux")]
mod notify;

#[cfg(target_os = "linux")]
fn main() -> std::process::ExitCode {
    linux::main()
}

#[cfg(not(target_os = "linux"))]
fn main() -> std::process::ExitCode {
    // SocketCAN is Linux only (CLAUDE.md: Linux work goes to the dev box).
    std::process::ExitCode::FAILURE
}

#[cfg(target_os = "linux")]
mod linux {
    use std::fs::{File, OpenOptions};
    use std::io::Write as _;
    use std::path::{Path, PathBuf};
    use std::process::ExitCode;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
    use std::time::Duration;

    use can::LimbState;
    use nix::errno::Errno;
    use nix::fcntl::{Flock, FlockArg};
    use nix::sys::signal::{SigSet, Signal, kill};
    use nix::unistd::getpid;
    use runtime::{
        ApiServer, ApiServerConfig, BUS_PRIORITY, CONTROL_PRIORITY, Realtime, Runtime,
        RuntimeConfig, RuntimeExit,
    };

    use crate::notify::{Notify, watchdog};

    /// Write one line to stderr, which journald keeps; the logger thread comes with `api` (logging.md).
    fn say(line: &str) {
        let _ = writeln!(std::io::stderr(), "runtime: {line}");
    }

    /// The lock this process holds for as long as it runs, in the `RuntimeDirectory` systemd makes
    /// (conventions/deploy.md section 2). `robot-cli disable` takes the same lock (its `LOCK_PATH`) and refuses while it
    /// is held, so the independent stop never sends while a runtime is alive; a second runtime is refused the same way,
    /// so two never write to one bus. The kernel drops the lock when this process dies, by `kill -9` too.
    const LOCK_PATH: &str = "/run/robot/runtime.lock";

    const USAGE: &str = "usage: runtime [--skeleton <file>] [--sessions <dir>] [--hz <n>] [--lock <file>] \
                         [--socket <path>] [--operator-uid <uid>] [--no-realtime]";

    /// Take the lock at `path` without waiting. It is never released before the process ends: leaked, so no drop can
    /// let it go early.
    fn lock(path: &Path) -> Result<(), String> {
        let file: File = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .open(path)
            .map_err(|e| format!("can't open the lock {}: {e}", path.display()))?;
        match Flock::lock(file, FlockArg::LockExclusiveNonblock) {
            Ok(lock) => {
                Box::leak(Box::new(lock));
                Ok(())
            }
            Err((_, Errno::EWOULDBLOCK)) => Err(format!(
                "{} is held: another runtime, or robot-cli disable, is running",
                path.display()
            )),
            Err((_, e)) => Err(format!("can't take the lock {}: {e}", path.display())),
        }
    }

    struct ParsedArgs {
        config: RuntimeConfig,
        lock: PathBuf,
        socket: PathBuf,
        operator_uid: Option<u32>,
    }

    fn args() -> Result<ParsedArgs, String> {
        let mut config = RuntimeConfig {
            skeleton: PathBuf::from("config/skeleton.yaml"),
            sessions: PathBuf::from("/var/lib/robot/sessions"),
            hz: 250,
            operator: std::env::var("USER").unwrap_or_else(|_| "unknown".to_owned()),
            git_revision: env!("ROARK_GIT_REVISION").to_owned(),
            views: true,
            // The robot's; a start that can't have it is refused.
            realtime: Realtime::Fifo,
        };
        let mut lock = PathBuf::from(LOCK_PATH);
        let mut socket = PathBuf::from(api::DEFAULT_SOCKET_PATH);
        let mut operator_uid = None;
        let mut it = std::env::args().skip(1);
        while let Some(flag) = it.next() {
            let mut value = || it.next().ok_or(format!("{flag} needs a value"));
            match flag.as_str() {
                "--lock" => lock = PathBuf::from(value()?),
                "--socket" => socket = PathBuf::from(value()?),
                "--operator-uid" => {
                    operator_uid = Some(
                        value()?
                            .parse()
                            .map_err(|e| format!("--operator-uid: {e}"))?,
                    );
                }
                "--skeleton" => config.skeleton = PathBuf::from(value()?),
                "--sessions" => config.sessions = PathBuf::from(value()?),
                "--hz" => config.hz = value()?.parse().map_err(|e| format!("--hz: {e}"))?,
                "--no-realtime" => config.realtime = Realtime::Off,
                other => return Err(format!("unknown argument {other}; {USAGE}")),
            }
        }
        Ok(ParsedArgs {
            config,
            lock,
            socket,
            operator_uid,
        })
    }

    /// What was checked at startup (logging.md section 4).
    fn startup(runtime: &Runtime, config: &RuntimeConfig) {
        let info = runtime.info();
        say(&format!(
            "build {}; skeleton {} sha256 {}; {} Hz; session {}",
            config.git_revision,
            info.skeleton.path,
            info.skeleton.sha256,
            config.hz,
            info.session.display()
        ));
        say(&match config.realtime {
            Realtime::Fifo => format!(
                "realtime: memory locked; bus threads SCHED_FIFO {BUS_PRIORITY}, control {CONTROL_PRIORITY}"
            ),
            Realtime::Off => "realtime off (--no-realtime): not for the robot".to_owned(),
        });
        for (((p, socket), rcvbuf), interface) in info
            .plans
            .iter()
            .zip(&info.sockets)
            .zip(&info.receive_buffer_bytes)
            .zip(&info.interfaces)
        {
            let joints: Vec<&str> = p.joints.iter().map(skeleton::JointName::as_str).collect();
            say(&format!(
                "{}: {interface}; {:?} timestamps, receive filters {}, error filter {:#010x}, receive buffer {rcvbuf} \
                 bytes, joints {}",
                p.name,
                socket.timestamps,
                if socket.receive_filters.is_empty() {
                    "none (every ID)".to_owned()
                } else {
                    format!("{:?}", socket.receive_filters)
                },
                socket.error_filter,
                joints.join(" ")
            ));
        }
        let offline: Vec<&str> = info
            .offline
            .iter()
            .map(skeleton::JointName::as_str)
            .collect();
        say(&format!(
            "offline: {}; nothing enabled",
            if offline.is_empty() {
                "none".to_owned()
            } else {
                offline.join(" ")
            }
        ));
    }

    /// Tell systemd `state`, if it asked to be told; true when it went or nobody asked. A failure is logged; the
    /// watcher retries a lost `READY=1` (`watch`), and a lost `STOPPING=1` needs no word.
    fn tell(notify: Option<&Notify>, state: &str) -> bool {
        match notify.map(|n| n.send(state)) {
            None | Some(Ok(())) => true,
            Some(Err(e)) => {
                say(&format!("can't tell systemd {state}: {e}"));
                false
            }
        }
    }

    /// How often the watcher looks: well under half of the unit's `WatchdogSec`, as `sd_watchdog_enabled(3)` asks.
    const WATCH: Duration = Duration::from_millis(50);

    /// The watcher: feed systemd's watchdog each time it looks and the run has made progress since the last look
    /// (`Runtime::progress`), so a hung control thread, or any bus that falls behind (the rule is
    /// `control::progressing`), starves it and systemd kills the process, after which `ExecStopPost` runs the
    /// independent disable. Until `ready` (main's `READY=1` went), it retries `READY=1` each look instead, and stops
    /// starting new tries once `ending` is set. A try already past that check can still land just after `STOPPING=1`:
    /// only when main's own `READY=1` failed and an end came in that moment. Once the run has ended on its own, stop
    /// feeding it and raise SIGUSR1, so the signal wait wakes for that too.
    fn watch(
        finished: Arc<AtomicBool>,
        ending: Arc<AtomicBool>,
        progress: Arc<AtomicU64>,
        notify: Option<Arc<Notify>>,
        mut ready: bool,
    ) -> std::io::Result<()> {
        std::thread::Builder::new()
            .name("watch".to_owned())
            .spawn(move || {
                let mut seen = progress.load(Ordering::Acquire);
                // Whether a failed WATCHDOG=1 has been logged.
                let mut failed = false;
                while !finished.load(Ordering::Acquire) {
                    // The socket never waits, so a full one drops READY=1, and a lost one would leave systemd to kill
                    // a healthy start.
                    if !ready
                        && !ending.load(Ordering::Acquire)
                        && let Some(notify) = &notify
                    {
                        // Main logged the first failure; the retries stay quiet until one goes.
                        if notify.send("READY=1").is_ok() {
                            ready = true;
                            say("told systemd READY=1 on a retry");
                        }
                    }
                    pause();
                    let now = progress.load(Ordering::Acquire);
                    if !ready || now == seen {
                        continue;
                    }
                    seen = now;
                    if let Some(notify) = &notify
                        && let Err(e) = notify.send("WATCHDOG=1")
                        && !failed
                    {
                        // Once: systemd ends the process if it keeps failing, and the journal needs only the cause.
                        failed = true;
                        say(&format!("can't feed the watchdog: {e}"));
                    }
                }
                if let Err(e) = kill(getpid(), Signal::SIGUSR1) {
                    say(&format!(
                        "can't wake the main thread ({e}); stop it with SIGTERM"
                    ));
                }
            })
            .map(drop)
    }

    #[expect(
        clippy::disallowed_methods,
        reason = "the watcher is off the realtime path; a run that ends on its own is noticed within WATCH"
    )]
    fn pause() {
        std::thread::sleep(WATCH);
    }

    /// Log how the run ended; true when it ended cleanly, every bus at rest.
    fn report(exit: &RuntimeExit) -> bool {
        let c = &exit.control;
        let mut clean = c.error.is_none() && c.bus_ended.is_none();
        if let Some(e) = &c.error {
            say(&format!("control lost its clock: {e}"));
        }
        if let Some(bus) = c.bus_ended.and_then(|b| exit.buses.get(b)) {
            say(&format!("{} ended before the run did", bus.name));
        }
        say(&format!(
            "control: {} stale, {} skipped ticks, {} late batches; dropped {} batches, {} replies, {} views; {} stops \
             deferred; {} clears and {} enables refused while ending; {} stray slow results; {} limbs stopped for \
             host.mode; {} holds ended by a stop",
            c.stale_ticks,
            c.skipped_ticks,
            c.late_batches,
            c.batches_dropped,
            c.replies_dropped,
            c.views_dropped,
            c.stops_deferred,
            c.clears_ending,
            c.enables_ending,
            c.stray_results,
            c.mode_stops,
            c.holds_ended
        ));
        for bus in &exit.buses {
            if let Some(e) = &bus.error {
                say(&format!("{}: {e}", bus.name));
                clean = false;
            }
            match bus.last {
                // Ended before its first tick (a stop asked during the start): nothing ran.
                None => say(&format!("{}: ended before its first tick", bus.name)),
                // A limb never enabled is idle at the end; every other is stopped.
                Some(s)
                    if s.limbs()
                        .all(|(_, l)| matches!(l.state, LimbState::Idle | LimbState::Stopped)) => {}
                Some(_) => {
                    say(&format!("{}: ended with a limb not stopped", bus.name));
                    clean = false;
                }
            }
        }
        clean
    }

    /// The panic hook: the message (which may span lines) to fd 2, formatted on the stack and written with one `write`, so it takes no lock (a
    /// thread that panicked holding stderr's lock can't hang it) and allocates nothing (rust.md section 4). A message
    /// longer than the buffer is cut.
    fn panic_line(info: &std::panic::PanicHookInfo<'_>) {
        let mut buf = [0u8; 1024];
        let mut cursor = std::io::Cursor::new(&mut buf[..]);
        let thread = std::thread::current();
        // Full is fine: the line is cut, and the write below takes what fitted.
        let _ = writeln!(
            cursor,
            "runtime: panic in thread {}: {info}",
            thread.name().unwrap_or("unnamed")
        );
        let end = usize::try_from(cursor.position()).unwrap_or(0);
        if let Some(line) = buf.get(..end) {
            // Nothing to do if stderr is gone: the abort follows either way.
            let _ = nix::unistd::write(std::io::stderr(), line);
        }
    }

    pub(super) fn main() -> ExitCode {
        // Panics abort the process (Cargo.toml, rust.md section 4); the hook makes sure the reason reaches the journal
        // first, once, naming the thread. The drives go limp 50 ms after the last command (`drive.can_timeout`).
        std::panic::set_hook(Box::new(panic_line));
        let ParsedArgs {
            config,
            lock: lock_path,
            socket: socket_path,
            operator_uid,
        } = match args() {
            Ok(c) => c,
            Err(e) => {
                say(&e);
                return ExitCode::FAILURE;
            }
        };
        // Before any socket opens: a runtime that can't hold the lock never sends.
        if let Err(e) = lock(&lock_path) {
            say(&e);
            return ExitCode::FAILURE;
        }
        let notify = match Notify::from_env() {
            Ok(n) => n,
            Err(e) => {
                say(&e);
                return ExitCode::FAILURE;
            }
        };
        // Blocked before any thread starts, so every thread inherits the mask and only the wait below takes them.
        // SIGUSR1 is the watcher's (the run ended on its own); one from elsewhere is a request to end like the others.
        let mut signals = SigSet::empty();
        signals.add(Signal::SIGINT);
        signals.add(Signal::SIGTERM);
        signals.add(Signal::SIGUSR1);
        if let Err(e) = signals.thread_block() {
            say(&format!("can't block signals: {e}"));
            return ExitCode::FAILURE;
        }
        let runtime = match Runtime::start(&config) {
            Ok(r) => r,
            Err(e) => {
                say(&e.to_string());
                return ExitCode::FAILURE;
            }
        };
        startup(&runtime, &config);
        match watchdog() {
            Ok(Some(interval)) if interval < WATCH * 4 => say(&format!(
                "watchdog {interval:?} is under four of the watcher's {WATCH:?} looks: a slow look may trip it"
            )),
            Ok(Some(interval)) => say(&format!("watchdog {interval:?}")),
            Ok(None) => say("no watchdog"),
            // Fed all the same: systemd knows its own interval.
            Err(e) => say(&format!(
                "watchdog interval unreadable ({e}); feeding it anyway"
            )),
        }
        // Without the watcher a run that ends on its own goes unnoticed until a signal, and the watchdog is never fed:
        // end now rather than run blind.
        let finished = runtime.finished();
        let progress = runtime.progress();
        let notify = notify.map(Arc::new);
        let ending = Arc::new(AtomicBool::new(false));
        let api_server = match spawn_api(
            runtime,
            &socket_path,
            operator_uid,
            &config,
            Arc::clone(&ending),
        ) {
            Ok(s) => s,
            Err(e) => {
                say(&format!("{e}: ending"));
                return ExitCode::FAILURE;
            }
        };
        // Every thread runs: systemd may now count the service started, and its watchdog starts. Here, before the
        // signal wait, so this send comes before STOPPING=1. If it fails, the watcher retries it, and a retry can
        // rarely land after STOPPING=1 (see `watch`).
        let ready = tell(notify.as_deref(), "READY=1");
        let clean = if let Err(e) = watch(
            Arc::clone(&finished),
            Arc::clone(&ending),
            progress,
            notify.clone(),
            ready,
        ) {
            say(&format!("can't start the watcher ({e}): ending"));
            false
        } else {
            wait_for_signal(&signals, &finished)
        };
        ending.store(true, Ordering::Release);
        tell(notify.as_deref(), "STOPPING=1");
        let Ok(runtime) = api_server.stop() else {
            say("api-server thread panicked");
            return ExitCode::FAILURE;
        };
        match runtime.end() {
            Ok(exit) => {
                if report(&exit) && clean {
                    ExitCode::SUCCESS
                } else {
                    ExitCode::FAILURE
                }
            }
            Err(e) => {
                say(&e.to_string());
                ExitCode::FAILURE
            }
        }
    }

    fn spawn_api(
        runtime: Runtime,
        socket_path: &Path,
        operator_uid: Option<u32>,
        config: &RuntimeConfig,
        ending: Arc<AtomicBool>,
    ) -> Result<ApiServer, runtime::ApiServerError> {
        let api_config = ApiServerConfig {
            socket: socket_path.to_path_buf(),
            operator_uid,
            hz: u32::try_from(config.hz).unwrap_or(u32::MAX),
            build: config.git_revision.clone(),
        };
        let server = ApiServer::spawn(runtime, api_config, ending)?;
        say(&format!("api listening on {}", socket_path.display()));
        Ok(server)
    }

    fn wait_for_signal(signals: &SigSet, finished: &AtomicBool) -> bool {
        match signals.wait() {
            // The watcher's, unless someone else sent it: then it is a request to end like the others.
            Ok(Signal::SIGUSR1) if finished.load(Ordering::Acquire) => {
                say("the run ended on its own: ending");
                false
            }
            Ok(signal) => {
                say(&format!("{signal}: ending"));
                true
            }
            Err(e) => {
                say(&format!("signal wait failed ({e}): ending"));
                false
            }
        }
    }
}

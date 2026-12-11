//! Client subcommands that talk to `runtime` over its local Unix-domain `api` socket (PLAN item 3a).

use std::io::Write as _;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use api::{
    ApiResult, Command, DEFAULT_SOCKET_PATH, Request, Response, ScanEntryKind, Scope,
    StatusSnapshot, send_request,
};

const REFUSED_EXIT: u8 = 2;
const STATUS_TIMEOUT: Duration = Duration::from_secs(3);
const COMMAND_TIMEOUT: Duration = Duration::from_secs(20);

const USAGE: &str = "usage: robot-cli <command> [args] [--socket <path>] [--json]\n\
commands:\n  \
  status\n  \
  stop [--limb <name>]\n  \
  clear <limb> [--skeleton-sha256 <hex>]\n  \
  enable <joint>... [--skeleton-sha256 <hex>]\n  \
  scan <bus> [--skeleton-sha256 <hex>]\n  \
  set-id <bus> <old-id> <new-id> [--skeleton-sha256 <hex>]\n  \
  disable [--skeleton <file>] [--lock <file>] [--json]";

fn say(line: &str) {
    let _ = writeln!(std::io::stderr(), "robot-cli: {line}");
}

fn out(line: &str) {
    let _ = writeln!(std::io::stdout(), "{line}");
}

struct CliRequest {
    socket: PathBuf,
    json: bool,
    skeleton_sha256: Option<String>,
    command: Command,
}

/// Dispatch an `api` subcommand (`status`, `stop`, `clear`, `enable`, `scan`, `set-id`).
pub(crate) fn run(subcmd: &str, args: Vec<String>) -> ExitCode {
    let parsed = match parse(subcmd, args) {
        Ok(p) => p,
        Err(e) => {
            say(&e);
            return ExitCode::from(REFUSED_EXIT);
        }
    };

    let needs_hash = matches!(
        parsed.command,
        Command::Clear { .. }
            | Command::Enable { .. }
            | Command::Scan { .. }
            | Command::SetId { .. }
    );
    let sha = if needs_hash {
        match parsed.skeleton_sha256 {
            Some(h) => Some(h),
            None => match fetch_skeleton_sha256(&parsed.socket) {
                Ok(h) => Some(h),
                Err(e) => {
                    say(&e);
                    return ExitCode::from(REFUSED_EXIT);
                }
            },
        }
    } else {
        parsed.skeleton_sha256
    };

    let req = Request {
        id: next_id(),
        client: client_name(),
        skeleton_sha256: sha,
        command: parsed.command,
    };
    let timeout = if matches!(req.command, Command::Status) {
        STATUS_TIMEOUT
    } else {
        COMMAND_TIMEOUT
    };

    let resp = match send_request(&parsed.socket, &req, timeout) {
        Ok(r) => r,
        Err(e) => {
            say(&e.to_string());
            return ExitCode::from(REFUSED_EXIT);
        }
    };

    render(&resp, parsed.json)
}

fn fetch_skeleton_sha256(socket: &Path) -> Result<String, String> {
    let req = Request {
        id: format!("{}-status", next_id()),
        client: client_name(),
        skeleton_sha256: None,
        command: Command::Status,
    };
    let resp = send_request(socket, &req, STATUS_TIMEOUT)
        .map_err(|e| format!("failed to query skeleton hash via status: {e}"))?;
    match resp.result {
        ApiResult::Status(s) => Ok(s.skeleton_sha256),
        ApiResult::Refused { detail, .. } => Err(format!("status refused: {detail}")),
        other => Err(format!("unexpected status reply: {other:?}")),
    }
}

fn parse(subcmd: &str, args: Vec<String>) -> Result<CliRequest, String> {
    let mut socket = PathBuf::from(DEFAULT_SOCKET_PATH);
    let mut json = false;
    let mut skeleton_sha256 = None;
    let mut limb_opt: Option<String> = None;
    let mut positional: Vec<String> = Vec::new();

    let mut it = args.into_iter();
    while let Some(arg) = it.next() {
        match arg.as_str() {
            "--socket" => {
                let v = it.next().ok_or("--socket needs a value")?;
                socket = PathBuf::from(v);
            }
            "--json" => json = true,
            "--skeleton-sha256" => {
                skeleton_sha256 = Some(it.next().ok_or("--skeleton-sha256 needs a value")?);
            }
            "--limb" => {
                limb_opt = Some(it.next().ok_or("--limb needs a value")?);
            }
            "-h" | "--help" => return Err(USAGE.to_owned()),
            other if other.starts_with('-') => {
                return Err(format!("unknown flag {other}\n{USAGE}"));
            }
            pos => positional.push(pos.to_owned()),
        }
    }

    let command = match subcmd {
        "status" => {
            if !positional.is_empty() {
                return Err(format!("status takes no positional arguments\n{USAGE}"));
            }
            Command::Status
        }
        "stop" => {
            let scope = match (limb_opt, positional.as_slice()) {
                (Some(limb), []) => Scope::Limb { limb },
                (None, []) => Scope::Robot,
                (None, [limb]) => Scope::Limb { limb: limb.clone() },
                _ => return Err(format!("stop takes at most one limb\n{USAGE}")),
            };
            Command::Stop { scope }
        }
        "clear" => match positional.as_slice() {
            [limb] => Command::Clear { limb: limb.clone() },
            _ => return Err(format!("clear requires <limb>\n{USAGE}")),
        },
        "enable" => {
            if positional.is_empty() {
                return Err(format!("enable requires at least one <joint>\n{USAGE}"));
            }
            Command::Enable { joints: positional }
        }
        "scan" => match positional.as_slice() {
            [bus] => Command::Scan { bus: bus.clone() },
            _ => return Err(format!("scan requires <bus>\n{USAGE}")),
        },
        "set-id" => match positional.as_slice() {
            [bus, old_s, new_s] => {
                let old_id = old_s
                    .parse::<u8>()
                    .map_err(|e| format!("invalid old-id {old_s}: {e}"))?;
                let new_id = new_s
                    .parse::<u8>()
                    .map_err(|e| format!("invalid new-id {new_s}: {e}"))?;
                Command::SetId {
                    bus: bus.clone(),
                    old_id,
                    new_id,
                }
            }
            _ => return Err(format!("set-id requires <bus> <old-id> <new-id>\n{USAGE}")),
        },
        other => return Err(format!("unknown command {other}\n{USAGE}")),
    };

    Ok(CliRequest {
        socket,
        json,
        skeleton_sha256,
        command,
    })
}

fn render(resp: &Response, json: bool) -> ExitCode {
    if json {
        match serde_json::to_string(resp) {
            Ok(line) => out(&line),
            Err(e) => {
                say(&format!("failed to format JSON: {e}"));
                return ExitCode::from(REFUSED_EXIT);
            }
        }
        return if matches!(resp.result, ApiResult::Refused { .. }) {
            ExitCode::FAILURE
        } else {
            ExitCode::SUCCESS
        };
    }

    match &resp.result {
        ApiResult::Status(s) => {
            print_status(s);
            ExitCode::SUCCESS
        }
        ApiResult::Stopped { scope } => {
            match scope {
                Scope::Robot => out("stopped: robot"),
                Scope::Limb { limb } => out(&format!("stopped: {limb}")),
            }
            ExitCode::SUCCESS
        }
        ApiResult::Cleared { limb, buses } => {
            out(&format!("cleared: {limb} ({})", buses.join(", ")));
            ExitCode::SUCCESS
        }
        ApiResult::Enabled { joints } => {
            out(&format!("enabled: {}", joints.join(", ")));
            ExitCode::SUCCESS
        }
        ApiResult::Scanned { bus, entries } => {
            if entries.is_empty() {
                out(&format!("scan {bus}: no drives answered"));
            } else {
                for entry in entries {
                    match &entry.kind {
                        ScanEntryKind::Single { uid } => {
                            out(&format!("{bus} id {:3}: uid {uid}", entry.id));
                        }
                        ScanEntryKind::Duplicate => {
                            out(&format!("{bus} id {:3}: DUPLICATE", entry.id));
                        }
                        ScanEntryKind::Unsure => {
                            out(&format!("{bus} id {:3}: UNSURE", entry.id));
                        }
                    }
                }
            }
            ExitCode::SUCCESS
        }
        ApiResult::Moved {
            bus,
            old_id,
            new_id,
            uid,
        } => {
            out(&format!("moved {bus}: {old_id} -> {new_id} (uid {uid})"));
            ExitCode::SUCCESS
        }
        ApiResult::Refused { code, rule, detail } => {
            if let Some(r) = rule {
                say(&format!("refused ({code:?}, {r}): {detail}"));
            } else {
                say(&format!("refused ({code:?}): {detail}"));
            }
            ExitCode::FAILURE
        }
    }
}

fn print_status(s: &StatusSnapshot) {
    out(&format!(
        "build {} | {} Hz | skeleton {} ({})",
        s.build, s.hz, s.skeleton_path, s.skeleton_sha256
    ));
    out(&format!("session {}", s.session_dir));
    for b in &s.buses {
        let tick = b.tick.map_or_else(|| "-".to_owned(), |t| t.to_string());
        out(&format!(
            "bus {}: tick={tick} bus_off={} errors={}",
            b.bus, b.bus_off, b.error_frames
        ));
    }
    for l in &s.limbs {
        out(&format!("limb {} ({}): {}", l.limb, l.bus, l.state));
    }
    for j in &s.joints {
        let mode = j.mode.as_deref().unwrap_or("-");
        let pos = j
            .position_rad
            .map_or_else(|| "-".to_owned(), |v| format!("{v:+.3} rad"));
        let temp = j
            .temperature_c
            .map_or_else(|| "-".to_owned(), |v| format!("{v:.1} C"));
        let age = j
            .reply_age_ms
            .map_or_else(|| "-".to_owned(), |v| format!("{v:.1} ms"));
        out(&format!(
            "joint {:24} ({} id {:2}): mode={mode:11} pos={pos:11} temp={temp:7} age={age}",
            j.joint, j.bus, j.id
        ));
    }
    if !s.offline_joints.is_empty() {
        out(&format!("offline: {}", s.offline_joints.join(", ")));
    }
}

fn client_name() -> String {
    let user = std::env::var("USER").unwrap_or_else(|_| "unknown".to_owned());
    format!("robot-cli:{user}")
}

fn next_id() -> String {
    let ms = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or(0, |d| d.as_millis());
    format!("cli-{}-{ms}", std::process::id())
}

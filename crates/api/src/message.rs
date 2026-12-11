//! Wire message types for the local runtime `api` (PLAN item 3a).

use schemars::{JsonSchema, Schema, schema_for};
use serde::{Deserialize, Serialize};

/// One client request sent to `runtime` over the local Unix-domain socket.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct Request {
    /// Caller-chosen identifier, echoed in the matching `Response` and used for deduplication.
    pub id: String,
    /// Human or tool identifier recorded in the session audit log alongside the OS peer UID.
    pub client: String,
    /// Expected skeleton SHA-256 hex digest. Required on mutating commands; omitted or ignored on
    /// `status` and `stop` so a stop is never refused for a stale hash.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub skeleton_sha256: Option<String>,
    /// The requested operation.
    pub command: Command,
}

/// Operations accepted by `runtime`.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Command {
    /// Read runtime metadata, bus states, limb states, and the latest joint snapshots.
    Status,
    /// Stop all limbs or one limb immediately. Always accepted from any client.
    Stop {
        /// What to stop.
        scope: Scope,
    },
    /// Re-arm one stopped limb on every bus it spans. Enables nothing.
    Clear {
        /// Skeleton limb name (e.g. `left_arm`).
        limb: String,
    },
    /// Run preflight and enable the named joints together.
    Enable {
        /// Skeleton joint names to enable.
        joints: Vec<String>,
    },
    /// Probe device IDs 1..=127 on one bus while every limb on it is idle.
    Scan {
        /// Skeleton bus name (e.g. `can1`).
        bus: String,
    },
    /// Change one drive's ID on one bus while every limb on it is idle.
    SetId {
        /// Skeleton bus name (e.g. `can1`).
        bus: String,
        /// Current drive ID (1..=127).
        old_id: u8,
        /// Target drive ID (1..=127).
        new_id: u8,
    },
}

/// Scope of a stop command.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Scope {
    /// Every limb on every bus.
    Robot,
    /// One limb on every bus it spans.
    Limb {
        /// Skeleton limb name.
        limb: String,
    },
}

/// One reply returned by `runtime` for a `Request`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, JsonSchema)]
pub struct Response {
    /// Echoed request `id`.
    pub id: String,
    /// Outcome of the request.
    pub result: ApiResult,
}

/// Outcome payload of a `Response`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, JsonSchema)]
#[serde(tag = "status", rename_all = "snake_case")]
pub enum ApiResult {
    /// Current runtime status and latest bus/joint snapshot.
    Status(StatusSnapshot),
    /// A stop request was latched on the control thread.
    Stopped {
        /// Scope that was stopped.
        scope: Scope,
    },
    /// A stopped limb was re-armed on every bus it spans.
    Cleared {
        /// Skeleton limb name.
        limb: String,
        /// Buses on which the limb was re-armed.
        buses: Vec<String>,
    },
    /// Every named joint passed preflight, reached Run + MIT mode, and read back `canTimeout`.
    Enabled {
        /// Skeleton joint names that were enabled.
        joints: Vec<String>,
    },
    /// Bus scan completed.
    Scanned {
        /// Skeleton bus name.
        bus: String,
        /// IDs that answered or had ambiguous replies.
        entries: Vec<ScanEntry>,
    },
    /// Drive ID change confirmed at the new ID alone.
    Moved {
        /// Skeleton bus name.
        bus: String,
        /// Previous drive ID.
        old_id: u8,
        /// New drive ID.
        new_id: u8,
        /// Drive MCU UID as lowercase hex.
        uid: String,
    },
    /// Request was refused or failed.
    Refused {
        /// Machine-readable refusal category.
        code: RefusalCode,
        /// Safety rule ID when a safety rule refused the request (e.g. `drive.can_timeout`).
        #[serde(default, skip_serializing_if = "Option::is_none")]
        rule: Option<String>,
        /// Human-readable explanation.
        detail: String,
    },
}

/// Machine-readable refusal categories.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
#[serde(rename_all = "snake_case")]
pub enum RefusalCode {
    /// Caller lacks motion authority for this command (PLAN item 3a).
    Unauthorized,
    /// Request `skeleton_sha256` is missing or does not match the loaded skeleton.
    SkeletonMismatch,
    /// Unknown joint, limb, bus, or invalid parameter in the request.
    InvalidRequest,
    /// Another exclusive operation (enable, scan, or set-ID) is already running or a ring is full.
    Busy,
    /// A safety rule or preflight check refused the request.
    Safety,
    /// A bus thread ended or refused the operation.
    Bus,
    /// A set-ID frame may have been sent but the new ID was not confirmed alone.
    Unconfirmed,
    /// Runtime is shutting down or encountered an internal error.
    Internal,
}

/// Snapshot returned by `Command::Status`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, JsonSchema)]
pub struct StatusSnapshot {
    /// Embedded git revision of the running `runtime` binary.
    pub build: String,
    /// Skeleton file path loaded at startup.
    pub skeleton_path: String,
    /// SHA-256 hex digest of the loaded skeleton file.
    pub skeleton_sha256: String,
    /// Configured bus loop frequency in Hz.
    pub hz: u32,
    /// Current session directory path on disk.
    pub session_dir: String,
    /// Wired buses and their latest state.
    pub buses: Vec<BusStatus>,
    /// Limbs and their latest state per bus.
    pub limbs: Vec<LimbStatus>,
    /// Wired joints and their latest feedback.
    pub joints: Vec<JointStatus>,
    /// Skeleton joints with no wired bus (offline by configuration).
    pub offline_joints: Vec<String>,
}

/// Per-bus summary in `StatusSnapshot`.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct BusStatus {
    /// Skeleton bus name.
    pub bus: String,
    /// Last published tick number, or `None` before the first snapshot.
    pub tick: Option<u64>,
    /// True if the bus latched bus-off.
    pub bus_off: bool,
    /// True if the bus thread has exited.
    pub ended: bool,
    /// Cumulative CAN error frames seen on this bus.
    pub error_frames: u64,
}

/// Per-limb state summary in `StatusSnapshot`.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct LimbStatus {
    /// Skeleton limb name.
    pub limb: String,
    /// Bus name for this limb slice.
    pub bus: String,
    /// Limb state name (`idle`, `stopping`, `stopped`, `unknown`).
    pub state: String,
}

/// Per-joint feedback summary in `StatusSnapshot`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize, JsonSchema)]
pub struct JointStatus {
    /// Skeleton joint name.
    pub joint: String,
    /// Skeleton limb name.
    pub limb: String,
    /// Wired bus name.
    pub bus: String,
    /// Drive CAN device ID.
    pub id: u8,
    /// Whether `runtime` is currently holding this joint enabled.
    pub enabled: bool,
    /// Drive-reported mode name (`reset`, `calibration`, `run`, `unknown`), if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub mode: Option<String>,
    /// Raw drive fault bits, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub fault_bits: Option<u8>,
    /// Latest motor-side position in radians, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub position_rad: Option<f64>,
    /// Latest motor-side velocity in rad/s, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub velocity_rad_s: Option<f64>,
    /// Latest motor-side torque in N·m, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub torque_nm: Option<f64>,
    /// Latest drive temperature in °C, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub temperature_c: Option<f64>,
    /// Age of the latest reply in milliseconds at the snapshot tick, if seen.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub reply_age_ms: Option<f64>,
}

/// One non-empty entry in a `Scan` result.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct ScanEntry {
    /// Probed CAN device ID (1..=127).
    pub id: u8,
    /// What answered at `id`.
    pub kind: ScanEntryKind,
}

/// Classification of one probed ID in a bus scan.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum ScanEntryKind {
    /// Exactly one drive answered with this MCU UID (lowercase hex).
    Single {
        /// Drive MCU UID as lowercase hex.
        uid: String,
    },
    /// Two or more drives answered at the same ID.
    Duplicate,
    /// The probe window could not be trusted after retries.
    Unsure,
}

/// JSON Schema for `Request` (conventions/architecture.md section 10).
#[must_use]
pub fn request_schema() -> Schema {
    schema_for!(Request)
}

/// JSON Schema for `Response` (conventions/architecture.md section 10).
#[must_use]
pub fn response_schema() -> Schema {
    schema_for!(Response)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_requests() -> Vec<Request> {
        vec![
            Request {
                id: "1".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: None,
                command: Command::Status,
            },
            Request {
                id: "2".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: None,
                command: Command::Stop {
                    scope: Scope::Robot,
                },
            },
            Request {
                id: "3".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: None,
                command: Command::Stop {
                    scope: Scope::Limb {
                        limb: "left_arm".to_owned(),
                    },
                },
            },
            Request {
                id: "4".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: Some("abc123".to_owned()),
                command: Command::Clear {
                    limb: "left_arm".to_owned(),
                },
            },
            Request {
                id: "5".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: Some("abc123".to_owned()),
                command: Command::Enable {
                    joints: vec!["j0".to_owned(), "j1".to_owned()],
                },
            },
            Request {
                id: "6".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: Some("abc123".to_owned()),
                command: Command::Scan {
                    bus: "can1".to_owned(),
                },
            },
            Request {
                id: "7".to_owned(),
                client: "robot-cli".to_owned(),
                skeleton_sha256: Some("abc123".to_owned()),
                command: Command::SetId {
                    bus: "can1".to_owned(),
                    old_id: 127,
                    new_id: 11,
                },
            },
        ]
    }

    fn sample_responses() -> Vec<Response> {
        vec![
            Response {
                id: "1".to_owned(),
                result: ApiResult::Status(StatusSnapshot {
                    build: "deadbeef".to_owned(),
                    skeleton_path: "/etc/robot/skeleton.yaml".to_owned(),
                    skeleton_sha256: "abc123".to_owned(),
                    hz: 250,
                    session_dir: "/var/lib/robot/sessions/2026-12-11T00:00:00Z".to_owned(),
                    buses: vec![BusStatus {
                        bus: "can1".to_owned(),
                        tick: Some(42),
                        bus_off: false,
                        ended: false,
                        error_frames: 0,
                    }],
                    limbs: vec![LimbStatus {
                        limb: "left_arm".to_owned(),
                        bus: "can1".to_owned(),
                        state: "idle".to_owned(),
                    }],
                    joints: vec![JointStatus {
                        joint: "j0".to_owned(),
                        limb: "left_arm".to_owned(),
                        bus: "can1".to_owned(),
                        id: 11,
                        enabled: false,
                        mode: Some("reset".to_owned()),
                        fault_bits: Some(0),
                        position_rad: Some(0.125),
                        velocity_rad_s: Some(0.0),
                        torque_nm: Some(0.0),
                        temperature_c: Some(28.5),
                        reply_age_ms: Some(1.5),
                    }],
                    offline_joints: vec!["j_off".to_owned()],
                }),
            },
            Response {
                id: "2".to_owned(),
                result: ApiResult::Stopped {
                    scope: Scope::Robot,
                },
            },
            Response {
                id: "4".to_owned(),
                result: ApiResult::Cleared {
                    limb: "left_arm".to_owned(),
                    buses: vec!["can1".to_owned()],
                },
            },
            Response {
                id: "5".to_owned(),
                result: ApiResult::Enabled {
                    joints: vec!["j0".to_owned()],
                },
            },
            Response {
                id: "6".to_owned(),
                result: ApiResult::Scanned {
                    bus: "can1".to_owned(),
                    entries: vec![
                        ScanEntry {
                            id: 11,
                            kind: ScanEntryKind::Single {
                                uid: "0102030405060708".to_owned(),
                            },
                        },
                        ScanEntry {
                            id: 12,
                            kind: ScanEntryKind::Duplicate,
                        },
                        ScanEntry {
                            id: 13,
                            kind: ScanEntryKind::Unsure,
                        },
                    ],
                },
            },
            Response {
                id: "7".to_owned(),
                result: ApiResult::Moved {
                    bus: "can1".to_owned(),
                    old_id: 127,
                    new_id: 11,
                    uid: "0102030405060708".to_owned(),
                },
            },
            Response {
                id: "8".to_owned(),
                result: ApiResult::Refused {
                    code: RefusalCode::Safety,
                    rule: Some("drive.can_timeout".to_owned()),
                    detail: "canTimeout read back 0".to_owned(),
                },
            },
        ]
    }

    /// Guards: protocol - every Request/Command and Response/ApiResult variant round-trips losslessly over JSON (PLAN item 3a).
    #[test]
    fn wire_messages_round_trip() {
        for req in sample_requests() {
            let json = serde_json::to_string(&req).unwrap();
            let decoded: Request = serde_json::from_str(&json).unwrap();
            assert_eq!(decoded, req);
        }
        for resp in sample_responses() {
            let json = serde_json::to_string(&resp).unwrap();
            let decoded: Response = serde_json::from_str(&json).unwrap();
            assert_eq!(decoded, resp);
        }
    }

    /// Guards: protocol - JSON Schema generation for Request and Response succeeds for downstream codegen (architecture.md section 10).
    #[test]
    fn json_schemas_generate() {
        let req = serde_json::to_value(request_schema()).unwrap();
        let resp = serde_json::to_value(response_schema()).unwrap();
        assert_eq!(req["title"], "Request");
        assert_eq!(resp["title"], "Response");
    }
}

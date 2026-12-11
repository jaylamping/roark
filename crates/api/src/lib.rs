#![doc = include_str!("../README.md")]

#[cfg(unix)]
mod client;
mod frame;
mod message;

#[cfg(unix)]
pub use client::{ClientError, send_request};
pub use frame::{MAX_LINE_BYTES, WireError, read_message, write_message};
pub use message::{
    ApiResult, BusStatus, Command, JointStatus, LimbStatus, RefusalCode, Request, Response,
    ScanEntry, ScanEntryKind, Scope, StatusSnapshot, request_schema, response_schema,
};

/// Default local Unix-domain socket path hosted by `runtime` (conventions/deploy.md section 2).
pub const DEFAULT_SOCKET_PATH: &str = "/run/robot/api.sock";

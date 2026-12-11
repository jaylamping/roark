//! Bounded newline-delimited JSON framing for the local `api` socket.

use std::io::{self, BufRead, Read, Write};

use serde::Serialize;
use serde::de::DeserializeOwned;

/// Maximum serialized length of one JSON line (bytes, excluding the trailing newline).
pub const MAX_LINE_BYTES: usize = 64 * 1024;

/// Failure reading or writing one framed JSON message.
#[derive(Debug, thiserror::Error)]
pub enum WireError {
    /// Underlying stream I/O failed.
    #[error("wire I/O error: {0}")]
    Io(#[from] io::Error),
    /// Message JSON could not be serialized or parsed.
    #[error("wire JSON error: {0}")]
    Json(#[from] serde_json::Error),
    /// Serialized message or incoming line exceeded `MAX_LINE_BYTES`.
    #[error("wire line exceeded {MAX_LINE_BYTES} bytes")]
    LineTooLong,
}

/// Serialize `msg` as one newline-terminated JSON line and flush `writer`.
///
/// # Errors
///
/// Returns `WireError::LineTooLong` if the serialized JSON exceeds `MAX_LINE_BYTES`, or
/// `WireError::Json` / `WireError::Io` on serialization or write failure.
pub fn write_message<W: Write, T: Serialize>(writer: &mut W, msg: &T) -> Result<(), WireError> {
    let mut line = serde_json::to_vec(msg)?;
    if line.len() > MAX_LINE_BYTES {
        return Err(WireError::LineTooLong);
    }
    line.push(b'\n');
    writer.write_all(&line)?;
    writer.flush()?;
    Ok(())
}

/// Read one newline-terminated JSON line from `reader`, returning `Ok(None)` on clean EOF.
///
/// # Errors
///
/// Returns `WireError::LineTooLong` if more than `MAX_LINE_BYTES` arrive without a newline,
/// `WireError::Json` if the line is not valid JSON for `T`, or `WireError::Io` on read failure.
pub fn read_message<R: BufRead, T: DeserializeOwned>(
    reader: &mut R,
) -> Result<Option<T>, WireError> {
    let limit = u64::try_from(MAX_LINE_BYTES)
        .unwrap_or(u64::MAX)
        .saturating_add(1);
    let mut buf = Vec::new();
    let n = reader.take(limit).read_until(b'\n', &mut buf)?;
    if n == 0 {
        return Ok(None);
    }
    if buf.last() == Some(&b'\n') {
        buf.pop();
        if buf.last() == Some(&b'\r') {
            buf.pop();
        }
    } else if buf.len() > MAX_LINE_BYTES {
        return Err(WireError::LineTooLong);
    }
    if buf.len() > MAX_LINE_BYTES {
        return Err(WireError::LineTooLong);
    }
    let msg = serde_json::from_slice(&buf)?;
    Ok(Some(msg))
}

#[cfg(test)]
mod tests {
    use std::io::Cursor;

    use crate::{Command, Request, Scope};

    use super::*;

    /// Guards: protocol - framing refuses oversized lines instead of allocating without bound (rust.md section 4).
    #[test]
    fn oversized_line_is_refused() {
        let mut oversized = vec![b'x'; MAX_LINE_BYTES + 8];
        oversized.push(b'\n');
        let mut reader = Cursor::new(oversized);
        let err = read_message::<_, Request>(&mut reader).unwrap_err();
        assert!(matches!(err, WireError::LineTooLong));

        let big_req = Request {
            id: "1".to_owned(),
            client: "x".repeat(MAX_LINE_BYTES + 1),
            skeleton_sha256: None,
            command: Command::Status,
        };
        let mut out = Vec::new();
        let err = write_message(&mut out, &big_req).unwrap_err();
        assert!(matches!(err, WireError::LineTooLong));
    }

    /// Guards: protocol - clean EOF returns None and a sequence of framed messages decodes in order.
    #[test]
    fn framing_handles_sequence_and_eof() {
        let a = Request {
            id: "a".to_owned(),
            client: "cli".to_owned(),
            skeleton_sha256: None,
            command: Command::Status,
        };
        let b = Request {
            id: "b".to_owned(),
            client: "cli".to_owned(),
            skeleton_sha256: None,
            command: Command::Stop {
                scope: Scope::Robot,
            },
        };
        let mut wire = Vec::new();
        write_message(&mut wire, &a).unwrap();
        write_message(&mut wire, &b).unwrap();

        let mut reader = Cursor::new(wire);
        assert_eq!(read_message::<_, Request>(&mut reader).unwrap(), Some(a));
        assert_eq!(read_message::<_, Request>(&mut reader).unwrap(), Some(b));
        assert_eq!(read_message::<_, Request>(&mut reader).unwrap(), None);
    }
}

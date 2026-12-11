//! Local Unix-domain socket client helper with explicit deadlines.

use std::io::{self, BufReader};
use std::os::unix::net::UnixStream;
use std::path::Path;
use std::time::Duration;

use crate::{Request, Response, WireError, read_message, write_message};

/// Failure sending a request to `runtime` over its Unix-domain socket.
#[derive(Debug, thiserror::Error)]
pub enum ClientError {
    /// Connecting to or configuring timeouts on the Unix socket failed.
    #[error("socket error on {path}: {source}")]
    Socket {
        /// Path that failed.
        path: String,
        /// Underlying OS error.
        #[source]
        source: io::Error,
    },
    /// Framing or JSON error on the wire.
    #[error(transparent)]
    Wire(#[from] WireError),
    /// The server closed the connection without sending a reply.
    #[error("runtime closed the connection without replying")]
    Closed,
    /// The reply's `id` did not match the request's `id`.
    #[error("response id {got:?} did not match request id {expected:?}")]
    IdMismatch {
        /// Request `id`.
        expected: String,
        /// Received response `id`.
        got: String,
    },
}

/// Send one `Request` to the Unix socket at `socket_path` and wait up to `timeout` for its `Response`.
///
/// # Errors
///
/// Returns `ClientError` if the socket cannot be opened, I/O times out or fails, the peer closes
/// early, or the response `id` does not match `request.id`.
pub fn send_request(
    socket_path: &Path,
    request: &Request,
    timeout: Duration,
) -> Result<Response, ClientError> {
    let mut stream = UnixStream::connect(socket_path).map_err(|source| ClientError::Socket {
        path: socket_path.display().to_string(),
        source,
    })?;
    stream
        .set_write_timeout(Some(timeout))
        .map_err(|source| ClientError::Socket {
            path: socket_path.display().to_string(),
            source,
        })?;
    stream
        .set_read_timeout(Some(timeout))
        .map_err(|source| ClientError::Socket {
            path: socket_path.display().to_string(),
            source,
        })?;

    write_message(&mut stream, request)?;
    let mut reader = BufReader::new(stream);
    let resp: Response = read_message(&mut reader)?.ok_or(ClientError::Closed)?;
    if resp.id != request.id {
        return Err(ClientError::IdMismatch {
            expected: request.id.clone(),
            got: resp.id,
        });
    }
    Ok(resp)
}

#[cfg(test)]
mod tests {
    use std::os::unix::net::UnixListener;
    use std::thread;

    use crate::{ApiResult, Command, Scope};

    use super::*;

    /// Guards: protocol - Unix-domain client sends a request, checks response id, and returns the decoded reply.
    #[test]
    fn unix_client_round_trip_and_id_check() {
        let dir = std::env::temp_dir().join(format!("roark-api-test-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let sock = dir.join("api.sock");
        let listener = UnixListener::bind(&sock).unwrap();

        let server = thread::spawn(move || {
            for reply_id in [None, Some("wrong-id".to_owned())] {
                let (mut conn, _) = listener.accept().unwrap();
                let mut reader = BufReader::new(conn.try_clone().unwrap());
                let req: Request = read_message(&mut reader).unwrap().unwrap();
                let resp = Response {
                    id: reply_id.unwrap_or(req.id),
                    result: ApiResult::Stopped {
                        scope: Scope::Robot,
                    },
                };
                write_message(&mut conn, &resp).unwrap();
            }
        });

        let req = Request {
            id: "req-42".to_owned(),
            client: "test".to_owned(),
            skeleton_sha256: None,
            command: Command::Stop {
                scope: Scope::Robot,
            },
        };
        let resp = send_request(&sock, &req, Duration::from_secs(2)).unwrap();
        assert_eq!(
            resp,
            Response {
                id: "req-42".to_owned(),
                result: ApiResult::Stopped {
                    scope: Scope::Robot,
                },
            }
        );

        let err = send_request(&sock, &req, Duration::from_secs(2)).unwrap_err();
        assert!(matches!(err, ClientError::IdMismatch { .. }));

        server.join().unwrap();
        let _ = std::fs::remove_dir_all(&dir);
    }
}

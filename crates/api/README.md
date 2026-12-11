# api

The wire contract between `runtime` and every client (`robot-cli`, `mcp/`, `ui/` bridge): typed request and response
messages, newline-delimited JSON framing with a bounded line length, JSON Schema export, and the local Unix-domain
socket client helper (PLAN item 3a).

## What it does

- **One schema for every client**: `Request`, `Command`, `Response`, `ApiResult`, and `StatusSnapshot` derive `serde`
  and `schemars::JsonSchema`, so `robot-cli`, `mcp/`, and TypeScript codegen share one definition
  ([architecture.md](https://github.com/jaylamping/roark/blob/main/conventions/architecture.md) section 10).
- **Mutating requests name the caller and expected skeleton**: `Request` carries an `id` (for idempotency on
  reconnect), `client` (for the audit log), and `skeleton_sha256` (checked by `runtime` on every mutating command;
  `status` and `stop` never require it).
- **Bounded framing**: `write_message` and `read_message` speak newline-delimited JSON capped at `MAX_LINE_BYTES`
  (64 KiB), returning `WireError::LineTooLong` rather than allocating without bound.
- **Local client with deadlines**: `send_request` connects to `DEFAULT_SOCKET_PATH` (`/run/robot/api.sock`) or a given
  path with an explicit read/write timeout and verifies the reply's `id` matches the request.

## Must never

- Open a CAN socket or depend on any realtime crate (`robstride`, `can`, `safety`, `runtime`).
- Hold safety logic, joint limits, or hardware facts of its own.
- Wait on a socket without a deadline or accept an unbounded line from a peer.

## Talks to

Nothing in the workspace: `api` is a leaf for message types and framing, used by `runtime`, `robot-cli`, `mcp/`, and
the `ui/` bridge on the [map](https://github.com/jaylamping/roark/blob/main/conventions/architecture.md).

## Using it

```rust
use std::io::Cursor;

use api::{Command, Request, Scope, read_message, write_message};

let req = Request {
    id: "req-1".to_owned(),
    client: "robot-cli".to_owned(),
    skeleton_sha256: None,
    command: Command::Stop {
        scope: Scope::Robot,
    },
};

let mut wire = Vec::new();
write_message(&mut wire, &req).expect("serialize request");

let mut reader = Cursor::new(wire);
let decoded: Request = read_message(&mut reader)
    .expect("read frame")
    .expect("frame present");
assert_eq!(decoded, req);
```

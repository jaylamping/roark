"""Unix-domain socket client for the Pi `runtime` `api` (crates/api).

Speaks the exact newline-delimited JSON protocol defined in `crates/api/src/frame.rs`
and `crates/api/src/message.rs`. Works directly against `/run/robot/api.sock` on the Pi,
a `vcan` dev runtime, or an SSH-forwarded local socket on the Jetson over the direct
Pi-to-Jetson Ethernet link.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterator

DEFAULT_SOCKET_PATH = "/run/robot/api.sock"
# Must match crates/api/src/frame.rs MAX_LINE_BYTES (64 * 1024).
MAX_LINE_BYTES = 64 * 1024


class ApiError(Exception):
    """Base error for Jetson runtime API calls."""


class WireError(ApiError):
    """Framing or JSON error on the wire (matches crates/api::WireError)."""


class ClientError(ApiError):
    """Transport, timeout, or peer-close failure (matches crates/api::ClientError)."""


class IdMismatchError(ClientError):
    """Response `id` did not match the sent Request `id`."""


class ApiRefusalError(ApiError):
    """Runtime explicitly refused a request (`status == "refused"`)."""

    def __init__(self, refusal: Refusal) -> None:
        self.refusal = refusal
        rule_part = f" [{refusal.rule}]" if refusal.rule else ""
        super().__init__(f"{refusal.code}{rule_part}: {refusal.detail}")


@dataclass(frozen=True)
class BusStatus:
    bus: str
    tick: int | None
    bus_off: bool
    ended: bool
    error_frames: int

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> BusStatus:
        return cls(
            bus=str(d["bus"]),
            tick=None if d.get("tick") is None else int(d["tick"]),
            bus_off=bool(d["bus_off"]),
            ended=bool(d["ended"]),
            error_frames=int(d["error_frames"]),
        )


@dataclass(frozen=True)
class LimbStatus:
    limb: str
    bus: str
    state: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> LimbStatus:
        return cls(bus=str(d["bus"]), limb=str(d["limb"]), state=str(d["state"]))


@dataclass(frozen=True)
class JointStatus:
    joint: str
    limb: str
    bus: str
    id: int
    enabled: bool
    mode: str | None = None
    fault_bits: int | None = None
    position_rad: float | None = None
    velocity_rad_s: float | None = None
    torque_nm: float | None = None
    temperature_c: float | None = None
    reply_age_ms: float | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> JointStatus:
        return cls(
            joint=str(d["joint"]),
            limb=str(d["limb"]),
            bus=str(d["bus"]),
            id=int(d["id"]),
            enabled=bool(d["enabled"]),
            mode=d.get("mode"),
            fault_bits=None if d.get("fault_bits") is None else int(d["fault_bits"]),
            position_rad=None if d.get("position_rad") is None else float(d["position_rad"]),
            velocity_rad_s=None if d.get("velocity_rad_s") is None else float(d["velocity_rad_s"]),
            torque_nm=None if d.get("torque_nm") is None else float(d["torque_nm"]),
            temperature_c=None if d.get("temperature_c") is None else float(d["temperature_c"]),
            reply_age_ms=None if d.get("reply_age_ms") is None else float(d["reply_age_ms"]),
        )


@dataclass(frozen=True)
class StatusSnapshot:
    build: str
    skeleton_path: str
    skeleton_sha256: str
    hz: int
    session_dir: str
    buses: tuple[BusStatus, ...]
    limbs: tuple[LimbStatus, ...]
    joints: tuple[JointStatus, ...]
    offline_joints: tuple[str, ...]

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> StatusSnapshot:
        return cls(
            build=str(d["build"]),
            skeleton_path=str(d["skeleton_path"]),
            skeleton_sha256=str(d["skeleton_sha256"]),
            hz=int(d["hz"]),
            session_dir=str(d["session_dir"]),
            buses=tuple(BusStatus.from_dict(b) for b in d["buses"]),
            limbs=tuple(LimbStatus.from_dict(l) for l in d["limbs"]),
            joints=tuple(JointStatus.from_dict(j) for j in d["joints"]),
            offline_joints=tuple(str(x) for x in d["offline_joints"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ScanEntry:
    id: int
    kind: str
    uid: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ScanEntry:
        kind_obj = d["kind"]
        return cls(
            id=int(d["id"]),
            kind=str(kind_obj["kind"]),
            uid=kind_obj.get("uid"),
        )


@dataclass(frozen=True)
class Refusal:
    code: str
    detail: str
    rule: str | None = None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Refusal:
        return cls(
            code=str(d["code"]),
            detail=str(d["detail"]),
            rule=d.get("rule"),
        )


def encode_frame(payload: dict[str, Any]) -> bytes:
    """Serialize one JSON message as a bounded newline-terminated frame."""
    try:
        raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise WireError(f"wire JSON encode error: {exc}") from exc
    if len(raw) > MAX_LINE_BYTES:
        raise WireError(f"wire line exceeded {MAX_LINE_BYTES} bytes")
    return raw + b"\n"


def read_frame(sock: socket.socket) -> dict[str, Any] | None:
    """Read one bounded newline-terminated JSON message, returning None on clean EOF."""
    buf = bytearray()
    limit = MAX_LINE_BYTES + 1
    while True:
        remaining = limit - len(buf)
        if remaining <= 0:
            raise WireError(f"wire line exceeded {MAX_LINE_BYTES} bytes")
        chunk = sock.recv(min(4096, remaining))
        if not chunk:
            if not buf:
                return None
            break
        nl = chunk.find(b"\n")
        if nl != -1:
            buf.extend(chunk[:nl])
            break
        buf.extend(chunk)
    if buf.endswith(b"\r"):
        del buf[-1]
    if len(buf) > MAX_LINE_BYTES:
        raise WireError(f"wire line exceeded {MAX_LINE_BYTES} bytes")
    try:
        obj = json.loads(buf.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise WireError(f"wire JSON decode error: {exc}") from exc
    if not isinstance(obj, dict):
        raise WireError("wire JSON root must be an object")
    return obj


class ApiClient:
    """Stateless per-request Unix-domain socket client for `runtime`."""

    def __init__(
        self,
        socket_path: str | Path | None = None,
        client_id: str = "jetson",
        timeout_s: float = 2.0,
    ) -> None:
        resolved = socket_path or os.environ.get("ROARK_API_SOCK") or DEFAULT_SOCKET_PATH
        self.socket_path = str(resolved)
        self.client_id = client_id
        self.timeout_s = float(timeout_s)

    def send(
        self,
        command: dict[str, Any],
        *,
        skeleton_sha256: str | None = None,
        request_id: str | None = None,
        timeout_s: float | None = None,
    ) -> dict[str, Any]:
        """Send one framed Request and return the decoded `result` payload."""
        req_id = request_id or f"{self.client_id}-{uuid.uuid4().hex[:12]}"
        req: dict[str, Any] = {
            "id": req_id,
            "client": self.client_id,
            "command": command,
        }
        if skeleton_sha256 is not None:
            req["skeleton_sha256"] = skeleton_sha256

        wire = encode_frame(req)
        deadline = self.timeout_s if timeout_s is None else float(timeout_s)

        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            sock.settimeout(deadline)
            sock.connect(self.socket_path)
            sock.sendall(wire)
            resp = read_frame(sock)
        except OSError as exc:
            raise ClientError(f"socket error on {self.socket_path}: {exc}") from exc
        finally:
            sock.close()

        if resp is None:
            raise ClientError("runtime closed the connection without replying")
        got_id = resp.get("id")
        if got_id != req_id:
            raise IdMismatchError(f"response id {got_id!r} did not match request id {req_id!r}")
        result = resp.get("result")
        if not isinstance(result, dict) or "status" not in result:
            raise WireError("response missing 'result.status'")
        if result["status"] == "refused":
            raise ApiRefusalError(Refusal.from_dict(result))
        return result

    def status(self, *, timeout_s: float | None = None) -> StatusSnapshot:
        """Fetch the latest runtime StatusSnapshot (read-only)."""
        res = self.send({"kind": "status"}, timeout_s=timeout_s)
        if res["status"] != "status":
            raise WireError(f"unexpected status reply: {res['status']!r}")
        return StatusSnapshot.from_dict(res)

    def stop(self, *, limb: str | None = None, timeout_s: float | None = None) -> dict[str, Any]:
        """Stop the whole robot or one limb immediately. Never requires skeleton_sha256."""
        scope: dict[str, Any] = {"kind": "robot"} if limb is None else {"kind": "limb", "limb": limb}
        res = self.send({"kind": "stop", "scope": scope}, timeout_s=timeout_s)
        if res["status"] != "stopped":
            raise WireError(f"unexpected stop reply: {res['status']!r}")
        return res

    def clear(self, limb: str, *, skeleton_sha256: str, timeout_s: float | None = None) -> list[str]:
        """Re-arm one stopped limb across its buses. Enables nothing."""
        res = self.send(
            {"kind": "clear", "limb": limb},
            skeleton_sha256=skeleton_sha256,
            timeout_s=timeout_s,
        )
        if res["status"] != "cleared":
            raise WireError(f"unexpected clear reply: {res['status']!r}")
        return [str(b) for b in res["buses"]]

    def enable(
        self, joints: list[str], *, skeleton_sha256: str, timeout_s: float | None = None
    ) -> list[str]:
        """Run preflight and enable the named joints together."""
        res = self.send(
            {"kind": "enable", "joints": list(joints)},
            skeleton_sha256=skeleton_sha256,
            timeout_s=timeout_s,
        )
        if res["status"] != "enabled":
            raise WireError(f"unexpected enable reply: {res['status']!r}")
        return [str(j) for j in res["joints"]]

    def scan(self, bus: str, *, skeleton_sha256: str, timeout_s: float = 10.0) -> list[ScanEntry]:
        """Probe IDs 1..=127 on one bus while every limb on it is idle."""
        res = self.send(
            {"kind": "scan", "bus": bus},
            skeleton_sha256=skeleton_sha256,
            timeout_s=timeout_s,
        )
        if res["status"] != "scanned":
            raise WireError(f"unexpected scan reply: {res['status']!r}")
        return [ScanEntry.from_dict(e) for e in res["entries"]]

    def set_id(
        self,
        bus: str,
        old_id: int,
        new_id: int,
        *,
        skeleton_sha256: str,
        timeout_s: float = 10.0,
    ) -> str:
        """Change one drive's ID on one bus and return its confirmed MCU UID."""
        res = self.send(
            {"kind": "set_id", "bus": bus, "old_id": int(old_id), "new_id": int(new_id)},
            skeleton_sha256=skeleton_sha256,
            timeout_s=timeout_s,
        )
        if res["status"] != "moved":
            raise WireError(f"unexpected set_id reply: {res['status']!r}")
        return str(res["uid"])

    def poll_status(
        self,
        *,
        hz: float = 10.0,
        count: int | None = None,
    ) -> Iterator[tuple[StatusSnapshot, float]]:
        """Yield `(StatusSnapshot, rtt_ms)` at up to `hz` using absolute monotonic deadlines."""
        period_s = 1.0 / hz if hz > 0 else 0.0
        next_t = time.monotonic()
        i = 0
        while count is None or i < count:
            t0 = time.perf_counter()
            snap = self.status()
            rtt_ms = (time.perf_counter() - t0) * 1000.0
            yield snap, rtt_ms
            i += 1
            if count is not None and i >= count:
                break
            if period_s > 0:
                next_t += period_s
                now = time.monotonic()
                if next_t > now:
                    time.sleep(next_t - now)
                else:
                    next_t = now


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Jetson client for the Pi runtime api socket.")
    parser.add_argument("--socket", default=None, help="Unix socket path (or ROARK_API_SOCK).")
    parser.add_argument("--client", default="jetson-cli", help="Client identifier for audit logs.")
    parser.add_argument("--timeout", type=float, default=2.0, help="Per-request timeout seconds.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("status", help="Read one or more read-only status snapshots.")
    p_st.add_argument("--json", action="store_true", help="Print JSON output.")
    p_st.add_argument("--poll-hz", type=float, default=0.0, help="Poll rate in Hz (0 = once).")
    p_st.add_argument("--count", type=int, default=1, help="Number of samples when polling.")
    p_st.add_argument("--record-dir", type=Path, default=None, help="Write Jetson MCAP session here.")

    p_stop = sub.add_parser("stop", help="Stop the whole robot or one limb immediately.")
    p_stop.add_argument("--limb", default=None, help="Limb name (omit for whole robot).")

    args = parser.parse_args(argv)
    client = ApiClient(socket_path=args.socket, client_id=args.client, timeout_s=args.timeout)

    if args.cmd == "stop":
        res = client.stop(limb=args.limb)
        print(json.dumps(res))
        return 0

    recorder = None
    if args.record_dir is not None:
        from .telemetry import JetsonSessionRecorder

        first = client.status()
        recorder = JetsonSessionRecorder(
            args.record_dir,
            pi_session_dir=first.session_dir,
            skeleton_sha256=first.skeleton_sha256,
        )

    try:
        rtts: list[float] = []
        last_snap: StatusSnapshot | None = None
        for snap, rtt_ms in client.poll_status(hz=args.poll_hz, count=args.count):
            last_snap = snap
            rtts.append(rtt_ms)
            if recorder is not None:
                recorder.record_status(snap, rtt_ms=rtt_ms)
            if args.json:
                print(json.dumps({"rtt_ms": round(rtt_ms, 3), "status": snap.to_dict()}))
        if not args.json and last_snap is not None:
            rtts_sorted = sorted(rtts)
            med = rtts_sorted[len(rtts_sorted) // 2]
            p95 = rtts_sorted[min(len(rtts_sorted) - 1, int(0.95 * len(rtts_sorted)))]
            enabled = sum(1 for j in last_snap.joints if j.enabled)
            print(
                f"build={last_snap.build} hz={last_snap.hz} buses={len(last_snap.buses)} "
                f"joints={len(last_snap.joints)} enabled={enabled} "
                f"samples={len(rtts)} med={med:.2f}ms p95={p95:.2f}ms max={rtts_sorted[-1]:.2f}ms"
            )
            if recorder is not None:
                print(f"recorded session: {recorder.session_dir}")
    finally:
        if recorder is not None:
            recorder.close()
    return 0


if __name__ == "__main__":
    sys.exit(_main())

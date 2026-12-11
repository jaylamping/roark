"""Protocol contract tests for tools/jetson (conventions/testing.md)."""

from __future__ import annotations

import socket
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.jetson.api_client import (
    MAX_LINE_BYTES,
    ApiClient,
    ApiRefusalError,
    IdMismatchError,
    WireError,
    encode_frame,
    read_frame,
)


def _sample_status_result() -> dict:
    return {
        "status": "status",
        "build": "deadbeef",
        "skeleton_path": "/etc/robot/skeleton.yaml",
        "skeleton_sha256": "abc123",
        "hz": 250,
        "session_dir": "/var/lib/robot/sessions/2026-12-11T00:00:00Z",
        "buses": [
            {
                "bus": "can1",
                "tick": 42,
                "bus_off": False,
                "ended": False,
                "error_frames": 0,
            }
        ],
        "limbs": [{"limb": "left_arm", "bus": "can1", "state": "idle"}],
        "joints": [
            {
                "joint": "j0",
                "limb": "left_arm",
                "bus": "can1",
                "id": 11,
                "enabled": False,
                "mode": "reset",
                "fault_bits": 0,
                "position_rad": 0.125,
                "velocity_rad_s": 0.0,
                "torque_nm": 0.0,
                "temperature_c": 28.5,
                "reply_age_ms": 1.5,
            }
        ],
        "offline_joints": ["j_off"],
    }


def _run_unix_server(sock_path: Path, handler) -> threading.Thread:
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(str(sock_path))
    srv.listen(4)

    def _serve() -> None:
        try:
            handler(srv)
        finally:
            srv.close()

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    return t


def test_framing_refuses_oversized_lines() -> None:
    """Guards: protocol - framing refuses oversized lines on both encode and decode (crates/api/src/frame.rs)."""
    oversized = {"id": "1", "client": "x" * (MAX_LINE_BYTES + 1), "command": {"kind": "status"}}
    try:
        encode_frame(oversized)
        raise AssertionError("expected WireError for oversized encode")
    except WireError:
        pass

    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        payload = (b"x" * (MAX_LINE_BYTES + 8)) + b"\n"
        t = threading.Thread(target=lambda: (a.sendall(payload), a.close()), daemon=True)
        t.start()
        try:
            read_frame(b)
            raise AssertionError("expected WireError for oversized decode")
        except WireError:
            pass
        t.join(timeout=2.0)
    finally:
        a.close()
        b.close()


def test_unix_round_trip_status_id_mismatch_and_refusal() -> None:
    """Guards: protocol - Unix client decodes StatusSnapshot, enforces response id matching, and raises on refusal (PLAN item 3a)."""
    with tempfile.TemporaryDirectory(prefix="roark-jetson-test-") as td:
        sock_path = Path(td) / "api.sock"
        received: list[dict] = []

        def handle(srv: socket.socket) -> None:
            replies = [
                lambda req: {"id": req["id"], "result": _sample_status_result()},
                lambda req: {"id": "wrong-id", "result": {"status": "stopped", "scope": {"kind": "robot"}}},
                lambda req: {
                    "id": req["id"],
                    "result": {
                        "status": "refused",
                        "code": "safety",
                        "rule": "drive.can_timeout",
                        "detail": "canTimeout read back 0",
                    },
                },
            ]
            for make_reply in replies:
                conn, _ = srv.accept()
                try:
                    req = read_frame(conn)
                    assert req is not None
                    received.append(req)
                    conn.sendall(encode_frame(make_reply(req)))
                finally:
                    conn.close()

        t = _run_unix_server(sock_path, handle)
        client = ApiClient(socket_path=sock_path, client_id="jetson-test", timeout_s=2.0)

        snap = client.status()
        assert snap.build == "deadbeef"
        assert snap.hz == 250
        assert snap.skeleton_sha256 == "abc123"
        assert len(snap.joints) == 1
        assert snap.joints[0].position_rad == 0.125
        assert "skeleton_sha256" not in received[0]

        try:
            client.stop()
            raise AssertionError("expected IdMismatchError")
        except IdMismatchError:
            pass
        assert "skeleton_sha256" not in received[1]

        try:
            client.enable(["j0"], skeleton_sha256="abc123")
            raise AssertionError("expected ApiRefusalError")
        except ApiRefusalError as exc:
            assert exc.refusal.code == "safety"
            assert exc.refusal.rule == "drive.can_timeout"
        assert received[2]["skeleton_sha256"] == "abc123"
        assert received[2]["command"] == {"kind": "enable", "joints": ["j0"]}

        t.join(timeout=2.0)

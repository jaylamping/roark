"""Jetson-side MCAP telemetry writer aligned to Pi sessions via chrony timestamps.

Writes one session directory `<base_dir>/<UTC-start>/` containing:
- `session.json`: Jetson host metadata, `pi_session_dir`, `skeleton_sha256`, and
  a `chronyc tracking` snapshot so Foxglove / offline analysis can correlate
  Jetson inference logs with the Pi's CAN/runtime MCAP recording.
- `jetson.mcap`: Standard MCAP file (JSON message encoding) with `log_time` and
  `publish_time` stamped from `CLOCK_REALTIME` (disciplined by `chrony`) plus
  `mono_ns` (`CLOCK_MONOTONIC_NS`) inside each payload.
"""

from __future__ import annotations

import json
import socket
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .api_client import StatusSnapshot


def chrony_tracking_snapshot() -> dict[str, str] | None:
    """Return parsed `chronyc tracking` key-value pairs, or None if unavailable."""
    try:
        out = subprocess.check_output(
            ["chronyc", "tracking"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2.0,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    parsed: dict[str, str] = {}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            parsed[k.strip()] = v.strip()
    return parsed or None


def _git_rev() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2.0,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


class JetsonSessionRecorder:
    """Records Jetson perception, VLA, VLM, voice, and Pi-status samples to MCAP."""

    def __init__(
        self,
        base_dir: str | Path,
        *,
        pi_session_dir: str | None = None,
        skeleton_sha256: str | None = None,
        session_name: str | None = None,
    ) -> None:
        try:
            from mcap.writer import Writer as McapWriter
        except ImportError as exc:
            raise ImportError(
                "JetsonSessionRecorder requires the 'mcap' package (`pip install mcap`)."
            ) from exc

        now_utc = datetime.now(timezone.utc)
        stamp = session_name or now_utc.strftime("%Y-%m-%dT%H-%M-%SZ")
        self.session_dir = Path(base_dir) / stamp
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.mcap_path = self.session_dir / "jetson.mcap"
        self.metadata_path = self.session_dir / "session.json"

        meta = {
            "started_utc": now_utc.isoformat(),
            "host": socket.gethostname(),
            "git_rev": _git_rev(),
            "pi_session_dir": pi_session_dir,
            "skeleton_sha256": skeleton_sha256,
            "chrony": chrony_tracking_snapshot(),
        }
        self.metadata_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

        self._file = self.mcap_path.open("wb")
        self._writer = McapWriter(self._file)
        self._writer.start(profile="roark-jetson", library="roark-tools-jetson")
        self._schema_id = self._writer.register_schema(
            name="roark.jetson.json",
            encoding="jsonschema",
            data=b'{"type":"object"}',
        )
        self._channels: dict[str, int] = {}
        self._seq: dict[str, int] = {}
        self._closed = False

    def _channel_id(self, topic: str) -> int:
        cid = self._channels.get(topic)
        if cid is None:
            cid = self._writer.register_channel(
                schema_id=self._schema_id,
                topic=topic,
                message_encoding="json",
            )
            self._channels[topic] = cid
            self._seq[topic] = 0
        return cid

    def record(self, topic: str, payload: dict[str, Any], *, publish_ns: int | None = None) -> None:
        """Write one JSON message to `topic` stamped on `CLOCK_REALTIME` + `CLOCK_MONOTONIC`."""
        if self._closed:
            raise RuntimeError("JetsonSessionRecorder is already closed")
        log_ns = time.time_ns()
        pub_ns = log_ns if publish_ns is None else int(publish_ns)
        cid = self._channel_id(topic)
        seq = self._seq[topic]
        self._seq[topic] = seq + 1
        envelope = {
            "mono_ns": time.monotonic_ns(),
            "realtime_ns": log_ns,
            **payload,
        }
        data = json.dumps(envelope, separators=(",", ":"), allow_nan=False).encode("utf-8")
        self._writer.add_message(
            channel_id=cid,
            log_time=log_ns,
            data=data,
            publish_time=pub_ns,
            sequence=seq,
        )

    def record_status(self, snapshot: StatusSnapshot, *, rtt_ms: float) -> None:
        self.record("jetson/status", {"rtt_ms": rtt_ms, "status": snapshot.to_dict()})

    def record_vla(
        self,
        *,
        model: str,
        latency_ms: float,
        chunk_steps: int,
        denoise_steps: int,
        prompt: str | None = None,
    ) -> None:
        self.record(
            "jetson/vla",
            {
                "model": model,
                "latency_ms": latency_ms,
                "chunk_steps": chunk_steps,
                "denoise_steps": denoise_steps,
                "prompt": prompt,
            },
        )

    def record_vlm(
        self,
        *,
        model: str,
        latency_ms: float,
        prompt: str,
        response: str,
        parsed: dict[str, Any] | None = None,
    ) -> None:
        self.record(
            "jetson/vlm",
            {
                "model": model,
                "latency_ms": latency_ms,
                "prompt": prompt,
                "response": response,
                "parsed": parsed,
            },
        )

    def record_voice(self, *, model: str, latency_ms: float, transcript: str) -> None:
        self.record(
            "jetson/voice",
            {"model": model, "latency_ms": latency_ms, "transcript": transcript},
        )

    def record_depth(
        self, *, model: str, latency_ms: float, height: int, width: int
    ) -> None:
        self.record(
            "jetson/depth",
            {"model": model, "latency_ms": latency_ms, "height": height, "width": width},
        )

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                self._writer.finish()
            finally:
                self._file.close()

    def __enter__(self) -> JetsonSessionRecorder:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

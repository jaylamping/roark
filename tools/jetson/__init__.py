"""Jetson-side client for the Pi runtime `api` socket and time-synced MCAP telemetry."""

from .api_client import (
    DEFAULT_SOCKET_PATH,
    MAX_LINE_BYTES,
    ApiClient,
    ApiError,
    ApiRefusalError,
    BusStatus,
    ClientError,
    IdMismatchError,
    JointStatus,
    LimbStatus,
    Refusal,
    ScanEntry,
    StatusSnapshot,
    WireError,
)
from .telemetry import JetsonSessionRecorder, chrony_tracking_snapshot

__all__ = [
    "DEFAULT_SOCKET_PATH",
    "MAX_LINE_BYTES",
    "ApiClient",
    "ApiError",
    "ApiRefusalError",
    "BusStatus",
    "ClientError",
    "IdMismatchError",
    "JetsonSessionRecorder",
    "JointStatus",
    "LimbStatus",
    "Refusal",
    "ScanEntry",
    "StatusSnapshot",
    "WireError",
    "chrony_tracking_snapshot",
]

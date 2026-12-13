"""Causal, provenance-aware synchronized snapshots across QMSI channels.

A row is one decision instant. Channel lookbacks may differ, but each is
recorded explicitly; unavailable channels remain missing, never zero-filled.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from math import isfinite
from typing import Mapping

import pandas as pd


CHANNELS = frozenset({"P", "F", "V", "L", "R"})


def _utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


class WindowKind(StrEnum):
    TRADE_COUNT = "TRADE_COUNT"
    CLOCK_TIME = "CLOCK_TIME"
    SESSION_TO_DATE = "SESSION_TO_DATE"


class SnapshotStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True, slots=True)
class ChannelSnapshot:
    """One channel's output and exact information boundary at a decision time."""

    channel: str
    decision_timestamp: datetime
    last_event_timestamp: datetime | None
    last_receive_timestamp: datetime | None
    source_id: str
    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    window_kind: WindowKind
    window_start: datetime
    window_end: datetime
    event_count: int
    parameters_hash: str
    features: Mapping[str, float | None]
    status: SnapshotStatus = SnapshotStatus.AVAILABLE

    def __post_init__(self) -> None:
        if self.channel not in CHANNELS:
            raise ValueError("channel must be one of P, F, V, L, R")
        for field in ("decision_timestamp", "window_start", "window_end"):
            object.__setattr__(self, field, _utc(getattr(self, field), field))
        for field in ("last_event_timestamp", "last_receive_timestamp"):
            value = getattr(self, field)
            if value is not None:
                object.__setattr__(self, field, _utc(value, field))
        for field in ("source_id", "symbol", "contract", "session_id",
                      "calendar_version", "parameters_hash"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if not isinstance(self.window_kind, WindowKind):
            raise TypeError("window_kind must be a WindowKind")
        if not isinstance(self.status, SnapshotStatus):
            raise TypeError("status must be a SnapshotStatus")
        if isinstance(self.event_count, bool) or not isinstance(self.event_count, int):
            raise TypeError("event_count must be an integer")
        if self.event_count < 0:
            raise ValueError("event_count must be non-negative")
        if self.window_start > self.window_end:
            raise ValueError("window_start must not exceed window_end")
        if self.window_end > self.decision_timestamp:
            raise ValueError("window_end cannot be after decision_timestamp")
        if self.last_event_timestamp is not None:
            if self.last_event_timestamp > self.decision_timestamp:
                raise ValueError("last_event_timestamp exceeds decision time")
            if self.last_event_timestamp < self.window_start:
                raise ValueError("last_event_timestamp precedes window_start")
        if self.last_receive_timestamp is not None:
            if self.last_receive_timestamp > self.decision_timestamp:
                raise ValueError("last_receive_timestamp exceeds decision time")
        if self.status is SnapshotStatus.AVAILABLE:
            if self.event_count == 0 or self.last_event_timestamp is None:
                raise ValueError("available snapshot requires events and last_event_timestamp")
            if not self.features:
                raise ValueError("available snapshot requires at least one feature")
        else:
            if self.event_count != 0 or self.last_event_timestamp is not None or self.features:
                raise ValueError("unavailable snapshot must not carry observations/features")
        for name, value in self.features.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("feature names must be non-empty strings")
            if value is not None and (isinstance(value, bool) or not isfinite(float(value))):
                raise ValueError(f"feature {name!r} must be finite or None")


@dataclass(frozen=True, slots=True)
class SynchronizedSnapshot:
    """Cross-channel snapshot for one decision instant and one data scope."""

    decision_timestamp: datetime
    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    channels: tuple[ChannelSnapshot, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "decision_timestamp",
                           _utc(self.decision_timestamp, "decision_timestamp"))
        for field in ("symbol", "contract", "source_id", "session_id", "calendar_version"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if not self.channels:
            raise ValueError("at least one channel snapshot is required")
        seen: set[str] = set()
        for item in self.channels:
            if not isinstance(item, ChannelSnapshot):
                raise TypeError("channels must contain ChannelSnapshot values")
            if item.channel in seen:
                raise ValueError(f"duplicate channel snapshot: {item.channel}")
            seen.add(item.channel)
            if item.decision_timestamp != self.decision_timestamp:
                raise ValueError("all channels must share the decision timestamp")
            for field in ("symbol", "contract", "source_id", "session_id", "calendar_version"):
                if getattr(item, field) != getattr(self, field):
                    raise ValueError(f"channel scope mismatch: {field}")

    def to_feature_row(self) -> dict[str, float]:
        """Flatten features; unavailable/undefined values become NaN, never zero."""
        row: dict[str, float] = {}
        for item in self.channels:
            if item.status is SnapshotStatus.UNAVAILABLE:
                continue
            for name, value in item.features.items():
                key = f"{item.channel}.{name}"
                if key in row:
                    raise ValueError(f"duplicate flattened feature: {key}")
                row[key] = float("nan") if value is None else float(value)
        return row

    @property
    def availability_verified(self) -> bool:
        """True only when every available channel has a receive timestamp."""
        return all(
            item.status is SnapshotStatus.UNAVAILABLE or item.last_receive_timestamp is not None
            for item in self.channels
        )


def snapshots_to_frame(
    snapshots: list[SynchronizedSnapshot] | tuple[SynchronizedSnapshot, ...],
    *,
    require_receive_time: bool = False,
) -> pd.DataFrame:
    """Create a UTC-indexed feature matrix without imputing unavailable data.

    Each snapshot must have a unique, strictly increasing decision timestamp
    and the same instrument/source/session/calendar scope. Strict replay mode
    rejects available channels without receive timestamps.
    """
    if not snapshots:
        raise ValueError("snapshots cannot be empty")
    ordered = list(snapshots)
    timestamps = [item.decision_timestamp for item in ordered]
    if timestamps != sorted(timestamps) or len(set(timestamps)) != len(timestamps):
        raise ValueError("decision timestamps must be unique and increasing")
    first = ordered[0]
    scope = (first.symbol, first.contract, first.source_id,
             first.session_id, first.calendar_version)
    rows = []
    for item in ordered:
        if (item.symbol, item.contract, item.source_id,
                item.session_id, item.calendar_version) != scope:
            raise ValueError("snapshot stream mixes instrument/source/session/calendar")
        if require_receive_time and not item.availability_verified:
            raise ValueError("strict replay requires receive_timestamp for every available channel")
        rows.append(item.to_feature_row())
    frame = pd.DataFrame(rows, index=pd.DatetimeIndex(timestamps).tz_convert("UTC"))
    return frame.sort_index(axis=1)

"""Synchronized, causal channel snapshots for QMSI.

This module validates metadata around already-computed channel features. It
does not calculate channel features, prove feed completeness, or forecast.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from enum import StrEnum
import math
from typing import Mapping


class ChannelId(StrEnum):
    P = "P"
    F = "F"
    V = "V"
    L = "L"
    R = "R"


class ObservationStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


class AvailabilityBasis(StrEnum):
    RECEIVE_TIME_VERIFIED = "RECEIVE_TIME_VERIFIED"
    EVENT_TIME_ONLY = "EVENT_TIME_ONLY"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True, slots=True)
class SegmentReference:
    """Calendar segment identity and classification attached to an observation."""

    segment_id: str
    status: str

    def __post_init__(self) -> None:
        _nonempty(self.segment_id, "segment_id")
        if self.status not in {"CONTINUOUS", "AUCTION", "BREAK", "OTHER"}:
            raise ValueError("unsupported segment status")


@dataclass(frozen=True, slots=True)
class ChannelObservation:
    """One channel's features and exact temporal/data provenance."""

    channel_id: ChannelId
    status: ObservationStatus
    source_id: str
    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    window_type: str
    event_count: int
    window_start_timestamp: datetime | None
    window_end_timestamp: datetime | None
    last_event_timestamp: datetime | None
    latest_receive_timestamp: datetime | None
    receive_timestamp_count: int
    segments: tuple[SegmentReference, ...]
    features: Mapping[str, object]
    parameters: Mapping[str, object]
    feature_version: str
    unavailable_reason: str | None = None
    aggressor_methods: tuple[str, ...] = ()
    completeness_evidence_ref: str | None = None
    event_membership_sha256: str | None = None
    event_identity_basis: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.channel_id, ChannelId):
            raise TypeError("channel_id must be ChannelId")
        if not isinstance(self.status, ObservationStatus):
            raise TypeError("status must be ObservationStatus")
        for field in ("source_id", "symbol", "contract", "session_id",
                      "calendar_version", "window_type", "feature_version"):
            _nonempty(getattr(self, field), field)
        if isinstance(self.event_count, bool) or not isinstance(self.event_count, int):
            raise TypeError("event_count must be an integer")
        if isinstance(self.receive_timestamp_count, bool) or not isinstance(
            self.receive_timestamp_count, int
        ):
            raise TypeError("receive_timestamp_count must be an integer")
        if self.event_count < 0:
            raise ValueError("event_count cannot be negative")
        if not 0 <= self.receive_timestamp_count <= self.event_count:
            raise ValueError("receive_timestamp_count must be in [0, event_count]")
        if not isinstance(self.segments, tuple) or any(
            not isinstance(item, SegmentReference) for item in self.segments
        ):
            raise TypeError("segments must be a tuple of SegmentReference")
        if len({item.segment_id for item in self.segments}) != len(self.segments):
            raise ValueError("segment IDs must be unique within an observation")
        _validate_mapping(self.features, "features")
        _validate_mapping(self.parameters, "parameters")
        for method in self.aggressor_methods:
            _nonempty(method, "aggressor_method")
        if (self.event_membership_sha256 is None) != (self.event_identity_basis is None):
            raise ValueError("event membership hash and identity basis must be supplied together")
        if self.event_membership_sha256 is not None:
            if len(self.event_membership_sha256) != 64 or any(
                char not in "0123456789abcdef" for char in self.event_membership_sha256
            ):
                raise ValueError("event_membership_sha256 must be a lowercase SHA-256 hex digest")
            if self.event_identity_basis not in {"TRADE_ID", "SEQUENCE_NUMBER_UNVERIFIED_SCOPE", "RAW_PAYLOAD_REFERENCE"}:
                raise ValueError("unsupported event_identity_basis")

        if self.status is ObservationStatus.UNAVAILABLE:
            _nonempty(self.unavailable_reason, "unavailable_reason")
            if self.features:
                raise ValueError("UNAVAILABLE observations cannot expose feature values")
            if self.event_count != 0:
                raise ValueError("UNAVAILABLE observations must use event_count=0")
            if any(value is not None for value in (
                self.window_start_timestamp, self.window_end_timestamp,
                self.last_event_timestamp, self.latest_receive_timestamp
            )):
                raise ValueError("UNAVAILABLE observations cannot expose event timestamps")
            if self.receive_timestamp_count != 0 or self.segments:
                raise ValueError("UNAVAILABLE observations cannot expose receive counts or segments")
            if self.aggressor_methods:
                raise ValueError("UNAVAILABLE observations cannot expose aggressor methods")
            if self.event_membership_sha256 is not None:
                raise ValueError("UNAVAILABLE observations cannot expose event membership fingerprint")
            return

        if self.unavailable_reason is not None:
            raise ValueError("AVAILABLE observations cannot have unavailable_reason")
        if self.event_count < 1:
            raise ValueError("AVAILABLE observations require event_count >= 1")
        for field in ("window_start_timestamp", "window_end_timestamp", "last_event_timestamp"):
            _require_utc(getattr(self, field), field)
        if self.window_start_timestamp > self.window_end_timestamp:
            raise ValueError("window start must not exceed window end")
        if self.last_event_timestamp > self.window_end_timestamp:
            raise ValueError("last event cannot exceed window end")
        if self.latest_receive_timestamp is not None:
            _require_utc(self.latest_receive_timestamp, "latest_receive_timestamp")
            if self.receive_timestamp_count == 0:
                raise ValueError("latest_receive_timestamp requires a positive receive count")
        elif self.receive_timestamp_count:
            raise ValueError("receive timestamps counted but latest timestamp is missing")

        expected_window = {
            ChannelId.P: "TRADE_COUNT",
            ChannelId.F: "TRADE_COUNT",
            ChannelId.V: "TRADE_COUNT",
            ChannelId.R: "CLOCK_TIME",
            ChannelId.L: "SESSION_CUMULATIVE",
        }[self.channel_id]
        if self.window_type != expected_window:
            raise ValueError(f"{self.channel_id.value} requires {expected_window} window")

        if self.channel_id is ChannelId.L:
            if not self.segments or any(s.status != "CONTINUOUS" for s in self.segments):
                raise ValueError("L requires one or more CONTINUOUS segment references")
            _nonempty(self.completeness_evidence_ref, "completeness_evidence_ref")
        else:
            if len(self.segments) != 1 or self.segments[0].status != "CONTINUOUS":
                raise ValueError(f"{self.channel_id.value} requires exactly one CONTINUOUS segment")
            if self.completeness_evidence_ref is not None:
                raise ValueError("completeness evidence reference is reserved for L")
        if self.channel_id is ChannelId.F and len(self.aggressor_methods) > 1:
            raise ValueError("F cannot combine multiple aggressor classification methods")


@dataclass(frozen=True, slots=True)
class ChannelSnapshot:
    """Five-channel snapshot at one UTC decision timestamp."""

    decision_timestamp: datetime
    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    observations: Mapping[ChannelId, ChannelObservation]
    availability_basis: AvailabilityBasis
    calendar_provenance: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        _require_utc(self.decision_timestamp, "decision_timestamp")
        for field in ("symbol", "contract", "session_id", "calendar_version"):
            _nonempty(getattr(self, field), field)
        if not isinstance(self.availability_basis, AvailabilityBasis):
            raise TypeError("availability_basis must be AvailabilityBasis")
        if self.calendar_provenance is not None:
            _validate_mapping(self.calendar_provenance, "calendar_provenance")
            required_provenance = {
                "instrument", "exchange", "schedule_id", "schedule_source_reference",
                "schedule_published_on", "schedule_recorded_from", "schedule_effective_from",
                "calendar_version", "calendar_source", "calendar_source_reference",
                "timezone_name", "trading_date", "knowledge_cutoff", "decision_timestamp",
            }
            missing = required_provenance.difference(self.calendar_provenance)
            if missing:
                raise ValueError(
                    f"calendar_provenance missing required fields: {sorted(missing)}"
                )
            if self.calendar_provenance["calendar_version"] != self.calendar_version:
                raise ValueError("calendar provenance version does not match snapshot")
            if self.calendar_provenance["decision_timestamp"] != self.decision_timestamp.isoformat():
                raise ValueError("calendar provenance decision timestamp does not match snapshot")
            for field in (
                "instrument", "exchange", "schedule_id", "schedule_source_reference",
                "schedule_published_on", "schedule_recorded_from", "schedule_effective_from",
                "calendar_source", "calendar_source_reference", "timezone_name",
                "trading_date", "knowledge_cutoff",
            ):
                _nonempty(self.calendar_provenance[field], f"calendar_provenance.{field}")
            try:
                trading_date = date.fromisoformat(self.calendar_provenance["trading_date"])
                knowledge_cutoff = date.fromisoformat(
                    self.calendar_provenance["knowledge_cutoff"]
                )
                published_on = date.fromisoformat(
                    self.calendar_provenance["schedule_published_on"]
                )
                recorded_from = date.fromisoformat(
                    self.calendar_provenance["schedule_recorded_from"]
                )
                effective_from = date.fromisoformat(
                    self.calendar_provenance["schedule_effective_from"]
                )
                effective_until_value = self.calendar_provenance.get(
                    "schedule_effective_until"
                )
                effective_until = (
                    date.fromisoformat(effective_until_value)
                    if effective_until_value is not None else None
                )
                recorded_until_value = self.calendar_provenance.get(
                    "schedule_recorded_until"
                )
                recorded_until = (
                    date.fromisoformat(recorded_until_value)
                    if recorded_until_value is not None else None
                )
            except (TypeError, ValueError) as exc:
                raise ValueError("calendar provenance contains an invalid ISO date") from exc
            if knowledge_cutoff != trading_date - timedelta(days=1):
                raise ValueError("calendar provenance knowledge cutoff is not conservative")
            if published_on > knowledge_cutoff or recorded_from > knowledge_cutoff:
                raise ValueError("calendar provenance schedule was not known by cutoff")
            if recorded_until is not None and knowledge_cutoff >= recorded_until:
                raise ValueError("calendar provenance schedule was no longer known at cutoff")
            if trading_date < effective_from or (
                effective_until is not None and trading_date > effective_until
            ):
                raise ValueError("calendar provenance schedule is not valid for trading date")
        if not isinstance(self.observations, Mapping) or set(self.observations) != set(ChannelId):
            raise ValueError("snapshot must contain exactly P, F, V, L and R")
        values = tuple(self.observations.values())
        if any(not isinstance(item, ChannelObservation) for item in values):
            raise TypeError("snapshot observations must be ChannelObservation instances")
        for channel, item in self.observations.items():
            if not isinstance(channel, ChannelId) or item.channel_id is not channel:
                raise ValueError("snapshot observation keys must match channel_id")
            if (
                item.symbol != self.symbol
                or item.contract != self.contract
                or item.session_id != self.session_id
                or item.calendar_version != self.calendar_version
            ):
                raise ValueError("snapshot identity must match every channel observation")
            if item.status is ObservationStatus.AVAILABLE:
                if item.last_event_timestamp > self.decision_timestamp:
                    raise ValueError("event timestamp exceeds decision_timestamp")
                if item.latest_receive_timestamp is not None and (
                    item.latest_receive_timestamp > self.decision_timestamp
                ):
                    raise ValueError("receive timestamp exceeds decision_timestamp")
        available = [item for item in values if item.status is ObservationStatus.AVAILABLE]
        if not available:
            raise ValueError("at least one channel observation must be AVAILABLE")
        if any(item.status is ObservationStatus.UNAVAILABLE for item in values):
            expected_basis = AvailabilityBasis.UNAVAILABLE
        elif all(item.receive_timestamp_count == item.event_count for item in available):
            expected_basis = AvailabilityBasis.RECEIVE_TIME_VERIFIED
        else:
            expected_basis = AvailabilityBasis.EVENT_TIME_ONLY
        if self.availability_basis is not expected_basis:
            raise ValueError("availability_basis does not match channel evidence")


def _nonempty(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _require_utc(value: datetime | None, field: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    if value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{field} must be normalized to UTC")


def _validate_scalar(value: object, path: str) -> None:
    if value is None or isinstance(value, (str, bool, int, Decimal)):
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError(f"{path} contains a non-finite Decimal")
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{path} contains a non-finite float")
        return
    if isinstance(value, Mapping):
        _validate_mapping(value, path)
        return
    if isinstance(value, (tuple, list)):
        for index, item in enumerate(value):
            _validate_scalar(item, f"{path}[{index}]")
        return
    raise TypeError(f"{path} contains unsupported value type {type(value).__name__}")


def _validate_mapping(value: Mapping[str, object], field: str) -> None:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field} must be a mapping")
    for key, item in value.items():
        _nonempty(key, f"{field} key")
        _validate_scalar(item, f"{field}.{key}")


def build_channel_snapshot(
    decision_timestamp: datetime,
    observations: Mapping[ChannelId, ChannelObservation],
    *,
    calendar_provenance: Mapping[str, object] | None = None,
) -> ChannelSnapshot:
    """Validate and assemble exactly one observation for each P/F/V/L/R channel.

    RECEIVE_TIME_VERIFIED means every event represented by each AVAILABLE
    observation has a receive timestamp no later than the decision. It does
    not establish that the source feed itself was complete.
    """
    _require_utc(decision_timestamp, "decision_timestamp")
    if not isinstance(observations, Mapping):
        raise TypeError("observations must be a mapping")
    expected = set(ChannelId)
    if set(observations) != expected:
        raise ValueError("observations must contain exactly P, F, V, L and R")
    for channel, observation in observations.items():
        if not isinstance(channel, ChannelId) or not isinstance(observation, ChannelObservation):
            raise TypeError("observations must map ChannelId to ChannelObservation")
        if observation.channel_id is not channel:
            raise ValueError("observation key and channel_id do not match")

    available = [item for item in observations.values()
                 if item.status is ObservationStatus.AVAILABLE]
    if not available:
        raise ValueError("at least one channel observation must be AVAILABLE")
    first = available[0]
    identity = (first.source_id, first.symbol, first.contract,
                first.session_id, first.calendar_version)
    for item in observations.values():
        if (item.source_id, item.symbol, item.contract, item.session_id,
            item.calendar_version) != identity:
            raise ValueError("channels cannot mix source, symbol, contract, session or calendar")
    for item in available:
        if item.last_event_timestamp > decision_timestamp:
            raise ValueError("event timestamp exceeds decision_timestamp")
        if item.latest_receive_timestamp is not None and (
            item.latest_receive_timestamp > decision_timestamp
        ):
            raise ValueError("receive timestamp exceeds decision_timestamp")

    if any(item.status is ObservationStatus.UNAVAILABLE for item in observations.values()):
        basis = AvailabilityBasis.UNAVAILABLE
    elif all(item.receive_timestamp_count == item.event_count for item in available):
        basis = AvailabilityBasis.RECEIVE_TIME_VERIFIED
    else:
        basis = AvailabilityBasis.EVENT_TIME_ONLY

    return ChannelSnapshot(
        decision_timestamp=decision_timestamp,
        symbol=first.symbol,
        contract=first.contract,
        session_id=first.session_id,
        calendar_version=first.calendar_version,
        observations=dict(observations),
        availability_basis=basis,
        calendar_provenance=(
            dict(calendar_provenance) if calendar_provenance is not None else None
        ),
    )

"""Adapters from calculated channel dataclasses to validated observations.

The caller must pass the exact scoped events consumed by each calculation.
This adapter cross-checks their identity and temporal boundaries; it cannot
reconstruct a calculation's input window from feature values alone.
"""
from __future__ import annotations

from dataclasses import fields, is_dataclass
import hashlib
import json
from datetime import datetime
from typing import Mapping, Sequence

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.validation.snapshot import (
    ChannelId,
    ChannelObservation,
    ObservationStatus,
    SegmentReference,
)
from qmsi.validation.event_integrity import validate_scoped_tick_stream


_METADATA_FIELDS = {
    "symbol", "contract", "source_id", "session_id", "calendar_version",
    "start_timestamp", "end_timestamp", "first_observed_timestamp",
    "session_open_timestamp", "event_count", "trade_count",
    "continuous_trade_count", "excluded_auction_event_count",
    "requested_duration_seconds", "log_return_count",
    "timestamp_ties_without_sequence",
}


def adapt_channel_observation(
    channel_id: ChannelId,
    features: object,
    scoped_events: Sequence[SessionScopedTickEvent],
    *,
    parameters: Mapping[str, object],
    feature_version: str,
    completeness_evidence_ref: str | None = None,
) -> ChannelObservation:
    """Adapt one feature result plus its exact input events into an observation.

    For P/F/V/R, scoped_events must be the exact continuous window consumed by
    the calculator. For L, it must be the complete-from-open session stream
    passed to the L calculator, including any explicitly classified auctions.
    """
    if not isinstance(channel_id, ChannelId):
        raise TypeError("channel_id must be ChannelId")
    if not is_dataclass(features) or isinstance(features, type):
        raise TypeError("features must be a dataclass instance")
    events = tuple(scoped_events)
    if not events:
        raise ValueError("scoped_events cannot be empty")
    if any(not isinstance(item, SessionScopedTickEvent) for item in events):
        raise TypeError("scoped_events must contain SessionScopedTickEvent instances")
    if not isinstance(parameters, Mapping):
        raise TypeError("parameters must be a mapping")
    if not isinstance(feature_version, str) or not feature_version.strip():
        raise ValueError("feature_version must be non-empty")

    integrity = validate_scoped_tick_stream(
        events,
        allow_auctions=channel_id is ChannelId.L,
        require_single_continuous_segment=channel_id is not ChannelId.L,
    )
    if not integrity.accepted:
        codes = sorted({issue.code for issue in integrity.issues})
        raise ValueError(f"event integrity gate rejected {channel_id.value}: {codes}")

    first = events[0]
    latest = events[-1]
    if any(
        item.session_id is None or item.calendar_version is None
        for item in events
    ):
        raise ValueError("all scoped events must have session and calendar attribution")

    identity = (
        first.event.source_id, first.event.symbol, first.event.contract,
        first.session_id, first.calendar_version,
    )
    for attribute, expected in zip(
        ("source_id", "symbol", "contract", "session_id"),
        identity[:4],
    ):
        reported = getattr(features, attribute, expected)
        if reported != expected:
            raise ValueError(f"feature result {attribute} does not match scoped_events")
    reported_calendar = getattr(features, "calendar_version", identity[4])
    if reported_calendar != identity[4]:
        raise ValueError("feature result calendar_version does not match scoped_events")
    for previous, current in zip(events, events[1:]):
        current_identity = (
            current.event.source_id, current.event.symbol, current.event.contract,
            current.session_id, current.calendar_version,
        )
        if current_identity != identity:
            raise ValueError("scoped_events cannot mix source, symbol, contract, session or calendar")
        if current.event.event_timestamp < previous.event.event_timestamp:
            raise ValueError("scoped_events must be chronological")
        if current.event.event_timestamp == previous.event.event_timestamp:
            prior_seq = previous.event.sequence_number
            current_seq = current.event.sequence_number
            if prior_seq is None or current_seq is None or current_seq <= prior_seq:
                raise ValueError("equal timestamps require increasing sequence numbers")

    continuous = [
        item for item in events
        if item.segment_status is CalendarStatus.CONTINUOUS and item.segment_id
    ]
    if channel_id is ChannelId.L:
        if len(continuous) + sum(
            item.segment_status is CalendarStatus.AUCTION for item in events
        ) != len(events):
            raise ValueError("L input may contain only CONTINUOUS or AUCTION events")
        if latest not in continuous:
            raise ValueError("L latest event must be CONTINUOUS")
        expected_count = getattr(features, "continuous_trade_count", None)
        auction_count = getattr(features, "excluded_auction_event_count", None)
        if expected_count != len(continuous) or auction_count != len(events) - len(continuous):
            raise ValueError("L feature counts do not match the supplied session stream")
        window_type = "SESSION_CUMULATIVE"
        start_timestamp = getattr(features, "first_observed_timestamp", None)
    else:
        if len(continuous) != len(events):
            raise ValueError(f"{channel_id.value} input must contain CONTINUOUS events only")
        if len({item.segment_id for item in continuous}) != 1:
            raise ValueError(f"{channel_id.value} input must belong to one continuous segment")
        expected_count = (
            getattr(features, "trade_count", None)
            if channel_id is ChannelId.V else getattr(features, "event_count", None)
        )
        if expected_count != len(events):
            raise ValueError(f"{channel_id.value} feature event count does not match scoped_events")
        window_type = "CLOCK_TIME" if channel_id is ChannelId.R else "TRADE_COUNT"
        start_timestamp = getattr(features, "start_timestamp", None)

    end_timestamp = getattr(features, "end_timestamp", None)
    if not isinstance(start_timestamp, datetime) or not isinstance(end_timestamp, datetime):
        raise TypeError("feature result must expose valid start/end timestamps")
    expected_start = (
        continuous[0].event.event_timestamp
        if channel_id is ChannelId.L
        else events[0].event.event_timestamp
    )
    if start_timestamp != expected_start:
        raise ValueError("feature start_timestamp does not match supplied event window")
    if end_timestamp != latest.event.event_timestamp:
        raise ValueError("feature end_timestamp does not match latest supplied event")

    receive_timestamps = [
        item.event.receive_timestamp for item in events
        if item.event.receive_timestamp is not None
    ]
    segment_ids = tuple(sorted({item.segment_id for item in continuous}))
    segment_refs = tuple(
        SegmentReference(segment_id, "CONTINUOUS") for segment_id in segment_ids
    )

    feature_values = {
        field.name: getattr(features, field.name)
        for field in fields(features)
        if field.name not in _METADATA_FIELDS
    }
    aggressor_methods = tuple(getattr(features, "aggressor_methods", ()))
    if channel_id is not ChannelId.F:
        aggressor_methods = ()

    calendar_version = getattr(features, "calendar_version", first.calendar_version)

    # Use one homogeneous, source-stable identity basis. Never synthesize IDs
    # from price/time/quantity when the source provides no event identifier.
    if all(item.event.trade_id is not None for item in events):
        identity_basis = "TRADE_ID"
        identifiers = [item.event.trade_id for item in events]
    elif all(item.event.sequence_number is not None for item in events):
        identity_basis = "SEQUENCE_NUMBER_UNVERIFIED_SCOPE"
        identifiers = [item.event.sequence_number for item in events]
    elif all(item.event.raw_payload_reference is not None for item in events):
        identity_basis = "RAW_PAYLOAD_REFERENCE"
        identifiers = [item.event.raw_payload_reference for item in events]
    else:
        identity_basis = None
        identifiers = None

    membership_sha256 = None
    if identifiers is not None and len(set(identifiers)) == len(identifiers):
        canonical_membership = {
            "source_id": identity[0],
            "symbol": identity[1],
            "contract": identity[2],
            "session_id": identity[3],
            "calendar_version": identity[4],
            "identity_basis": identity_basis,
            "ordered_identifiers": identifiers,
        }
        encoded = json.dumps(
            canonical_membership, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        membership_sha256 = hashlib.sha256(encoded).hexdigest()
    else:
        identity_basis = None

    return ChannelObservation(
        channel_id=channel_id,
        status=ObservationStatus.AVAILABLE,
        source_id=identity[0],
        symbol=identity[1],
        contract=identity[2],
        session_id=identity[3],
        calendar_version=calendar_version,
        window_type=window_type,
        event_count=len(events),
        window_start_timestamp=start_timestamp,
        window_end_timestamp=end_timestamp,
        last_event_timestamp=latest.event.event_timestamp,
        latest_receive_timestamp=max(receive_timestamps) if receive_timestamps else None,
        receive_timestamp_count=len(receive_timestamps),
        segments=segment_refs,
        features=feature_values,
        parameters=dict(parameters),
        feature_version=feature_version,
        aggressor_methods=aggressor_methods,
        completeness_evidence_ref=completeness_evidence_ref,
        event_membership_sha256=membership_sha256,
        event_identity_basis=identity_basis,
    )

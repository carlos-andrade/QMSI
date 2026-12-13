"""Temporal comparability audit for channel observations in one snapshot.

Timestamp-span overlap is descriptive only: it does not prove that two
channels consumed the same event identifiers or sequence range.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from qmsi.validation.snapshot import (
    ChannelId,
    ChannelSnapshot,
    ObservationStatus,
)


@dataclass(frozen=True, slots=True)
class ChannelWindowComparison:
    channel_a: str
    channel_b: str
    window_type_a: str
    window_type_b: str
    event_count_a: int
    event_count_b: int
    start_a: object
    end_a: object
    start_b: object
    end_b: object
    same_window_type: bool
    same_event_count: bool
    same_start: bool
    same_end: bool
    same_parameters: bool
    event_time_span_relation: str
    event_set_equivalence: str
    event_identity_basis: str | None


def compare_snapshot_windows(
    snapshot: ChannelSnapshot,
) -> tuple[ChannelWindowComparison, ...]:
    """Compare available channel windows without claiming event-set identity.

    The span relation compares inclusive event-time boundary intervals:
    IDENTICAL_BOUNDARIES, OVERLAPPING_SPANS, DISJOINT_SPANS.
    Event-set equivalence is always NOT_PROVABLE because ChannelObservation
    does not carry the complete event-ID/sequence membership of each window.
    """
    if not isinstance(snapshot, ChannelSnapshot):
        raise TypeError("snapshot must be a ChannelSnapshot")

    available = [
        snapshot.observations[channel]
        for channel in ChannelId
        if snapshot.observations[channel].status is ObservationStatus.AVAILABLE
    ]
    reports: list[ChannelWindowComparison] = []
    for left, right in combinations(available, 2):
        same_start = left.window_start_timestamp == right.window_start_timestamp
        same_end = left.window_end_timestamp == right.window_end_timestamp
        same_parameters = dict(left.parameters) == dict(right.parameters)

        if same_start and same_end:
            relation = "IDENTICAL_BOUNDARIES"
        elif (
            left.window_start_timestamp <= right.window_end_timestamp
            and right.window_start_timestamp <= left.window_end_timestamp
        ):
            relation = "OVERLAPPING_SPANS"
        else:
            relation = "DISJOINT_SPANS"

        if (
            left.event_membership_sha256 is not None
            and right.event_membership_sha256 is not None
            and left.event_identity_basis == right.event_identity_basis
            and left.event_identity_basis in {"TRADE_ID", "RAW_PAYLOAD_REFERENCE"}
        ):
            membership_relation = (
                "MATCH" if left.event_membership_sha256 == right.event_membership_sha256
                else "MISMATCH"
            )
            identity_basis = left.event_identity_basis
        else:
            membership_relation = "NOT_PROVABLE"
            identity_basis = None

        reports.append(ChannelWindowComparison(
            channel_a=left.channel_id.value,
            channel_b=right.channel_id.value,
            window_type_a=left.window_type,
            window_type_b=right.window_type,
            event_count_a=left.event_count,
            event_count_b=right.event_count,
            start_a=left.window_start_timestamp,
            end_a=left.window_end_timestamp,
            start_b=right.window_start_timestamp,
            end_b=right.window_end_timestamp,
            same_window_type=left.window_type == right.window_type,
            same_event_count=left.event_count == right.event_count,
            same_start=same_start,
            same_end=same_end,
            same_parameters=same_parameters,
            event_time_span_relation=relation,
            event_set_equivalence=membership_relation,
            event_identity_basis=identity_basis,
        ))
    return tuple(reports)

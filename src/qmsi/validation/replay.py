"""Deterministic point-in-time replay for canonical QMSI trade events.

The replay clock is explicit: EVENT_TIME models exchange-time availability;
RECEIVE_TIME models when the capture process observed an event. This module
does not reconcile corrections/cancellations or assign market sessions.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Sequence

from qmsi.tick_contract import EventAction, TickEvent


class ReplayClock(StrEnum):
    """Clock that determines when an event becomes visible to a decision."""

    EVENT_TIME = "EVENT_TIME"
    RECEIVE_TIME = "RECEIVE_TIME"


@dataclass(frozen=True, slots=True)
class ReplayFrame:
    """Immutable market view available at one decision timestamp."""

    decision_timestamp: datetime
    clock: ReplayClock
    newly_available_events: tuple[TickEvent, ...]
    available_event_count: int
    late_arrival_count: int
    max_event_timestamp_seen: datetime | None
    max_receive_timestamp_seen: datetime | None

    @property
    def available_count(self) -> int:
        """Number of events visible at this decision."""
        return self.available_event_count

    @property
    def represents_operational_availability(self) -> bool:
        """Whether visibility is based on observed receive-time timestamps."""
        return self.clock is ReplayClock.RECEIVE_TIME


def _require_utc(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    if value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{field_name} must be normalized to UTC")


def _availability_timestamp(event: TickEvent, clock: ReplayClock) -> datetime:
    if clock is ReplayClock.EVENT_TIME:
        return event.event_timestamp
    if event.receive_timestamp is None:
        raise ValueError(
            "RECEIVE_TIME replay requires receive_timestamp on every event"
        )
    return event.receive_timestamp


def replay_at_decisions(
    events: Sequence[TickEvent],
    decision_timestamps: Sequence[datetime],
    *,
    clock: ReplayClock,
) -> tuple[ReplayFrame, ...]:
    """Reconstruct point-in-time event visibility for ordered decisions.

    Input events must already be ordered by the selected availability clock.
    No sorting is performed: sorting receive-time data by event-time would
    erase real late arrivals, while silently sorting malformed input could
    hide an acquisition defect.

    For EVENT_TIME, equal event timestamps require strictly increasing
    sequence_number values. For RECEIVE_TIME, equal receive timestamps retain
    input/capture order. All events must be TRADE until source-specific
    correction/cancellation reconciliation exists.

    Events with availability time <= decision_timestamp are visible.
    Decision timestamps must be nondecreasing UTC instants. The returned
    Frames carry only newly_available_events plus a cumulative count. This
    avoids copying the full historical prefix at every decision; consumers
    maintain their own state by appending each frame's incremental events.
    """
    if not isinstance(clock, ReplayClock):
        raise TypeError("clock must be a ReplayClock value")

    stream = tuple(events)
    decisions = tuple(decision_timestamps)
    if any(not isinstance(event, TickEvent) for event in stream):
        raise TypeError("events must contain TickEvent instances")
    if not stream:
        if not decisions:
            return ()
        for decision in decisions:
            _require_utc(decision, "decision_timestamp")
        if any(b < a for a, b in zip(decisions, decisions[1:])):
            raise ValueError("decision_timestamps must be nondecreasing")
        return tuple(
            ReplayFrame(
                decision_timestamp=decision,
                clock=clock,
                newly_available_events=(),
                available_event_count=0,
                late_arrival_count=0,
                max_event_timestamp_seen=None,
                max_receive_timestamp_seen=None,
            )
            for decision in decisions
        )

    identity = (stream[0].source_id, stream[0].symbol, stream[0].contract)
    previous_availability: datetime | None = None
    previous_sequence: int | None = None

    for index, event in enumerate(stream):
        if (event.source_id, event.symbol, event.contract) != identity:
            raise ValueError(
                "replay stream cannot mix source_id, symbol or contract"
            )
        if event.event_action is not EventAction.TRADE:
            raise ValueError(
                "CORRECTION/CANCEL events require source-specific reconciliation "
                "before replay"
            )

        available_at = _availability_timestamp(event, clock)
        if previous_availability is not None and available_at < previous_availability:
            raise ValueError(
                f"events must be ordered by {clock.value} (index {index})"
            )

        if clock is ReplayClock.EVENT_TIME and previous_availability == available_at:
            if (
                previous_sequence is None
                or event.sequence_number is None
                or event.sequence_number <= previous_sequence
            ):
                raise ValueError(
                    "equal EVENT_TIME timestamps require strictly increasing "
                    "sequence_number values"
                )

        previous_availability = available_at
        previous_sequence = event.sequence_number

    for decision in decisions:
        _require_utc(decision, "decision_timestamp")
    if any(b < a for a, b in zip(decisions, decisions[1:])):
        raise ValueError("decision_timestamps must be nondecreasing")

    frames: list[ReplayFrame] = []
    cursor = 0
    visible_count = 0
    late_arrival_count = 0
    max_event_timestamp: datetime | None = None
    max_receive_timestamp: datetime | None = None

    for decision in decisions:
        newly_visible: list[TickEvent] = []
        while cursor < len(stream):
            event = stream[cursor]
            available_at = _availability_timestamp(event, clock)
            if available_at > decision:
                break
            newly_visible.append(event)
            visible_count += 1
            if (
                max_event_timestamp is not None
                and event.event_timestamp < max_event_timestamp
            ):
                late_arrival_count += 1
            if max_event_timestamp is None or event.event_timestamp > max_event_timestamp:
                max_event_timestamp = event.event_timestamp
            if (
                event.receive_timestamp is not None
                and event.receive_timestamp <= decision
                and (
                    max_receive_timestamp is None
                    or event.receive_timestamp > max_receive_timestamp
                )
            ):
                max_receive_timestamp = event.receive_timestamp
            cursor += 1

        frames.append(
            ReplayFrame(
                decision_timestamp=decision,
                clock=clock,
                newly_available_events=tuple(newly_visible),
                available_event_count=visible_count,
                late_arrival_count=late_arrival_count,
                max_event_timestamp_seen=max_event_timestamp,
                max_receive_timestamp_seen=max_receive_timestamp,
            )
        )

    return tuple(frames)

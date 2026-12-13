"""Operational replay-to-calendar adapter.

This layer preserves receive-time arrival order while deriving session and
segment metadata from each event's exchange timestamp. It intentionally does
not aggregate channels or mutate source events.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from qmsi.market_calendar import TradingCalendar
from qmsi.session import SessionScopedTickEvent, scope_tick_events_with_calendar
from qmsi.validation.replay import ReplayClock, ReplayFrame


@dataclass(frozen=True, slots=True)
class ReplayCalendarFrame:
    """Calendar-attributed incremental events visible at one decision time."""

    decision_timestamp: datetime
    replay_frame: ReplayFrame
    newly_scoped_events: tuple[SessionScopedTickEvent, ...]

    def __post_init__(self) -> None:
        if self.decision_timestamp != self.replay_frame.decision_timestamp:
            raise ValueError("decision timestamp must match the replay frame")
        if len(self.newly_scoped_events) != len(
            self.replay_frame.newly_available_events
        ):
            raise ValueError("calendar adapter must preserve every replay event")
        if tuple(item.event for item in self.newly_scoped_events) != (
            self.replay_frame.newly_available_events
        ):
            raise ValueError("calendar adapter must preserve replay event order")


def scope_operational_replay(
    frames: Sequence[ReplayFrame],
    calendar: TradingCalendar,
) -> tuple[ReplayCalendarFrame, ...]:
    """Attach calendar scope to receive-time replay frames without reordering.

    Only RECEIVE_TIME replay is accepted. For every event visible at a
    decision, both receive_timestamp and event_timestamp must be no later
    than that decision. The latter rejects future-dated exchange timestamps
    caused by clock skew or malformed source data.

    Events outside the supplied calendar are retained with null session scope
    and an OUTSIDE_SESSION status; callers must quarantine them before channel
    calculation. Late arrivals remain in receive order and are classified by
    their original event_timestamp. No historical decision is rewritten.
    """
    if not isinstance(calendar, TradingCalendar):
        raise TypeError("calendar must be a TradingCalendar")

    result: list[ReplayCalendarFrame] = []
    previous_decision: datetime | None = None

    for frame in frames:
        if not isinstance(frame, ReplayFrame):
            raise TypeError("frames must contain ReplayFrame instances")
        if frame.clock is not ReplayClock.RECEIVE_TIME:
            raise ValueError(
                "operational calendar scoping requires RECEIVE_TIME replay"
            )
        decision = frame.decision_timestamp
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("replay frame decisions must be nondecreasing")
        previous_decision = decision

        events = frame.newly_available_events
        for event in events:
            if event.receive_timestamp is None:
                raise ValueError("operational replay event lacks receive_timestamp")
            if event.receive_timestamp > decision:
                raise ValueError("event was received after the decision timestamp")
            if event.event_timestamp > decision:
                raise ValueError(
                    "event_timestamp is after decision_timestamp; "
                    "future-dated event rejected"
                )

        scoped = scope_tick_events_with_calendar(events, calendar)
        result.append(
            ReplayCalendarFrame(
                decision_timestamp=decision,
                replay_frame=frame,
                newly_scoped_events=scoped,
            )
        )

    return tuple(result)

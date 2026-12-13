"""Calendar attribution for point-in-time reconciled trade views.

This bridge deliberately returns complete effective views, not incremental
arrival frames. It does not construct snapshots or infer source revision
semantics; those responsibilities remain in the revision ledger and source
adapter respectively.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from qmsi.market_calendar import CalendarStatus, TradingCalendar
from qmsi.session import SessionScopedTickEvent, scope_tick_events_with_calendar
from qmsi.tick_contract import EventAction, TickEvent
from qmsi.validation.revision_replay import ReconciledReplayFrame


@dataclass(frozen=True, slots=True)
class ReconciledSessionFrame:
    """Full active trade view attributed to one calendar version at a decision."""

    decision_timestamp: datetime
    active_scoped_events: tuple[SessionScopedTickEvent, ...]
    inactive_trade_ids: tuple[str, ...]
    applied_revision_ids: tuple[str, ...]
    quarantined_event_count: int

    def __post_init__(self) -> None:
        if not isinstance(self.decision_timestamp, datetime):
            raise TypeError("decision_timestamp must be datetime")
        if self.decision_timestamp.tzinfo is None or self.decision_timestamp.utcoffset() is None:
            raise ValueError("decision_timestamp must be timezone-aware")
        if self.decision_timestamp.utcoffset().total_seconds() != 0:
            raise ValueError("decision_timestamp must be normalized to UTC")
        if self.quarantined_event_count != sum(
            item.session_id is None
            or item.segment_status not in {
                CalendarStatus.CONTINUOUS,
                CalendarStatus.AUCTION,
            }
            for item in self.active_scoped_events
        ):
            raise ValueError("quarantined_event_count does not match scoped events")
        if tuple(item.event for item in self.active_scoped_events) != tuple(
            sorted(
                (item.event for item in self.active_scoped_events),
                key=lambda event: (
                    event.event_timestamp,
                    event.sequence_number if event.sequence_number is not None else -1,
                ),
            )
        ):
            raise ValueError("active scoped events must remain in event-time order")


def scope_reconciled_trade_views(
    frames: Sequence[ReconciledReplayFrame],
    calendar: TradingCalendar,
) -> tuple[ReconciledSessionFrame, ...]:
    """Attach session/segment metadata to each full point-in-time effective view.

    Only events already known at the decision are accepted. Events outside a
    session or inside non-trading segments are preserved and counted as
    quarantined; they are never silently dropped. The supplied calendar is
    applied consistently to every decision in this call.
    """
    if not isinstance(calendar, TradingCalendar):
        raise TypeError("calendar must be a TradingCalendar")

    output: list[ReconciledSessionFrame] = []
    previous_decision: datetime | None = None
    stream_identity: tuple[str, str, str] | None = None

    for frame in frames:
        if not isinstance(frame, ReconciledReplayFrame):
            raise TypeError("frames must contain ReconciledReplayFrame instances")
        decision = frame.decision_timestamp
        if not isinstance(decision, datetime) or decision.tzinfo is None or decision.utcoffset() is None:
            raise ValueError("decision_timestamp must be timezone-aware")
        if decision.utcoffset().total_seconds() != 0:
            raise ValueError("decision_timestamp must be normalized to UTC")
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("decision timestamps must be nondecreasing")
        previous_decision = decision

        events = frame.active_events
        for event in events:
            if not isinstance(event, TickEvent):
                raise TypeError("active_events must contain TickEvent instances")
            identity = (event.source_id, event.symbol, event.contract)
            if stream_identity is None:
                stream_identity = identity
            elif identity != stream_identity:
                raise ValueError("reconciled views cannot mix source, symbol or contract")
            if event.event_action is not EventAction.TRADE:
                raise ValueError("effective view must contain TRADE events only")
            if event.receive_timestamp is None:
                raise ValueError("effective event lacks receive_timestamp")
            if event.receive_timestamp > decision:
                raise ValueError("effective event was received after decision_timestamp")
            if event.event_timestamp > decision:
                raise ValueError("effective event_timestamp is after decision_timestamp")

        scoped = scope_tick_events_with_calendar(events, calendar)
        quarantined = sum(
            item.session_id is None
            or item.segment_status not in {
                CalendarStatus.CONTINUOUS,
                CalendarStatus.AUCTION,
            }
            for item in scoped
        )
        output.append(ReconciledSessionFrame(
            decision_timestamp=decision,
            active_scoped_events=scoped,
            inactive_trade_ids=frame.inactive_trade_ids,
            applied_revision_ids=frame.applied_revision_ids,
            quarantined_event_count=quarantined,
        ))

    return tuple(output)

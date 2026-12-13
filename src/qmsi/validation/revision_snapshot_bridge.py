"""Snapshot construction from complete, reconciled point-in-time session views.

This bridge adapts each full effective view independently. It does not interpret
that view as incremental arrivals and never carries events from one decision
into another. The underlying channel calculators remain the single source of
feature semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Mapping, Sequence

from qmsi.market_calendar import TradingCalendar
from qmsi.validation.revision_session_bridge import ReconciledSessionFrame
from qmsi.validation.snapshot import ChannelSnapshot
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotParameters,
    build_snapshots_from_replay,
)
from qmsi.validation.replay import ReplayClock, ReplayFrame
from qmsi.validation.replay_calendar import ReplayCalendarFrame


@dataclass(frozen=True, slots=True)
class ReconciledSnapshotBuildResult:
    """Snapshot output plus revision provenance for one independent decision."""

    decision_timestamp: datetime
    snapshot: ChannelSnapshot | None
    unavailable_reason: str | None
    quarantined_event_count: int
    inactive_trade_ids: tuple[str, ...]
    applied_revision_ids: tuple[str, ...]
    late_arrival_count: int | None = None


def build_snapshots_from_reconciled_session_views(
    frames: Sequence[ReconciledSessionFrame],
    calendar: TradingCalendar,
    parameters: SnapshotParameters,
    *,
    completeness_attestations: Mapping[str, SessionCompletenessAttestation] | None = None,
) -> tuple[ReconciledSnapshotBuildResult, ...]:
    """Build snapshots independently from full effective views at each decision.

    Each frame is passed to the existing snapshot orchestrator as a one-frame
    isolated view. Its events are *not* treated as new arrivals in a shared
    receive-time ledger. This reuse keeps P/F/V/L/R feature calculations and
    their validation rules centralized.

    Late-arrival count is unknown here: the reconciled full view is event-time
    ordered and is not the original receive-order arrival stream. Therefore
    this result reports None rather than fabricating a zero.
    """
    if not isinstance(calendar, TradingCalendar):
        raise TypeError("calendar must be a TradingCalendar")
    if not isinstance(parameters, SnapshotParameters):
        raise TypeError("parameters must be SnapshotParameters")

    output: list[ReconciledSnapshotBuildResult] = []
    previous_decision: datetime | None = None

    for frame in frames:
        if not isinstance(frame, ReconciledSessionFrame):
            raise TypeError("frames must contain ReconciledSessionFrame instances")
        decision = frame.decision_timestamp
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("decision timestamps must be nondecreasing")
        previous_decision = decision

        events = tuple(item.event for item in frame.active_scoped_events)
        for scoped in frame.active_scoped_events:
            if scoped.event.receive_timestamp is None:
                raise ValueError("effective event lacks receive_timestamp")
            if scoped.event.receive_timestamp > decision:
                raise ValueError("effective event was received after decision_timestamp")
            if scoped.event.event_timestamp > decision:
                raise ValueError("effective event_timestamp is after decision_timestamp")
        expected_scopes = tuple(
            __import__("qmsi.session", fromlist=["scope_tick_events_with_calendar"])
            .scope_tick_events_with_calendar(events, calendar)
        )
        if expected_scopes != frame.active_scoped_events:
            raise ValueError("session frame attribution does not match supplied calendar")

        max_event = max((item.event_timestamp for item in events), default=None)
        max_receive = max(
            (item.receive_timestamp for item in events if item.receive_timestamp is not None),
            default=None,
        )
        replay_frame = ReplayFrame(
            decision_timestamp=decision,
            clock=ReplayClock.RECEIVE_TIME,
            newly_available_events=events,
            available_event_count=len(events),
            late_arrival_count=0,
            max_event_timestamp_seen=max_event,
            max_receive_timestamp_seen=max_receive,
        )
        calendar_frame = ReplayCalendarFrame(
            decision_timestamp=decision,
            replay_frame=replay_frame,
            newly_scoped_events=frame.active_scoped_events,
        )
        built = build_snapshots_from_replay(
            (calendar_frame,),
            calendar,
            parameters,
            completeness_attestations=completeness_attestations,
        )[0]
        output.append(ReconciledSnapshotBuildResult(
            decision_timestamp=decision,
            snapshot=built.snapshot,
            unavailable_reason=built.unavailable_reason,
            quarantined_event_count=frame.quarantined_event_count,
            inactive_trade_ids=frame.inactive_trade_ids,
            applied_revision_ids=frame.applied_revision_ids,
            late_arrival_count=None,
        ))

    return tuple(output)

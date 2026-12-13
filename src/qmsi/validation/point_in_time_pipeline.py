"""Bitemporal replay-to-snapshot pipeline.

Each decision resolves the calendar valid for its exchange-local date using
only schedule knowledge conservatively available before that date. The visible
receive-time prefix is re-scoped under that decision's calendar version, so a
later retroactive correction cannot mutate earlier frames or mix calendar
versions inside one snapshot.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Mapping, Sequence

from qmsi.market_calendar import TradingCalendar
from qmsi.schedule_registry import ScheduleRegistry
from qmsi.session import SessionScopedTickEvent, scope_tick_events_with_calendar
from qmsi.validation.calendar_resolution import (
    ResolvedTradingCalendar,
    resolve_calendar_for_decision,
)
from qmsi.validation.replay import ReplayClock, ReplayFrame
from qmsi.validation.replay_calendar import ReplayCalendarFrame
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotBuildResult,
    SnapshotParameters,
    build_snapshots_from_replay,
)


@dataclass(frozen=True, slots=True)
class PointInTimeReplayCalendarFrame:
    """One decision with incremental arrivals and its fully visible re-scoped prefix."""

    decision_timestamp: datetime
    replay_frame: ReplayFrame
    resolved_calendar: ResolvedTradingCalendar
    newly_scoped_events: tuple[SessionScopedTickEvent, ...]
    visible_scoped_events: tuple[SessionScopedTickEvent, ...]

    def __post_init__(self) -> None:
        if self.replay_frame.clock is not ReplayClock.RECEIVE_TIME:
            raise ValueError("point-in-time calendar frames require RECEIVE_TIME replay")
        if self.decision_timestamp != self.replay_frame.decision_timestamp:
            raise ValueError("decision timestamp must match replay frame")
        if self.resolved_calendar.decision_timestamp != self.decision_timestamp:
            raise ValueError("resolved calendar must be resolved at this decision")
        if len(self.newly_scoped_events) != len(self.replay_frame.newly_available_events):
            raise ValueError("newly scoped events must preserve every incremental arrival")
        if tuple(item.event for item in self.newly_scoped_events) != (
            self.replay_frame.newly_available_events
        ):
            raise ValueError("newly scoped events must preserve receive order")
        if len(self.visible_scoped_events) != self.replay_frame.available_event_count:
            raise ValueError("visible scoped prefix must match cumulative replay count")
        if self.newly_scoped_events:
            suffix = self.visible_scoped_events[-len(self.newly_scoped_events):]
            if tuple(item.event for item in suffix) != (
                self.replay_frame.newly_available_events
            ):
                raise ValueError("visible prefix must end with this frame's new arrivals")
            if suffix != self.newly_scoped_events:
                raise ValueError("incremental scopes must match the visible prefix scopes")
        previous_receive: datetime | None = None
        for item in self.visible_scoped_events:
            if item.event.receive_timestamp is None:
                raise ValueError("visible event lacks receive_timestamp")
            if item.event.receive_timestamp > self.decision_timestamp:
                raise ValueError("visible event was received after decision")
            if item.event.event_timestamp > self.decision_timestamp:
                raise ValueError("visible event timestamp is after decision")
            if previous_receive is not None and item.event.receive_timestamp < previous_receive:
                raise ValueError("visible prefix must preserve receive-time order")
            previous_receive = item.event.receive_timestamp
        expected_visible = scope_tick_events_with_calendar(
            tuple(item.event for item in self.visible_scoped_events),
            self.resolved_calendar.calendar,
        )
        if expected_visible != self.visible_scoped_events:
            raise ValueError("visible event scopes do not match resolved calendar")
        expected_new = scope_tick_events_with_calendar(
            self.replay_frame.newly_available_events,
            self.resolved_calendar.calendar,
        )
        if expected_new != self.newly_scoped_events:
            raise ValueError("incremental event scopes do not match resolved calendar")


def scope_point_in_time_replay(
    frames: Sequence[ReplayFrame],
    registry: ScheduleRegistry,
    calendars_by_schedule_id: Mapping[str, TradingCalendar],
    *,
    instrument: str,
) -> tuple[PointInTimeReplayCalendarFrame, ...]:
    """Resolve and apply the correct bitemporal calendar independently per decision.

    The raw arrival ledger is retained in receive order. At each decision the
    full visible prefix is reclassified against the calendar selected for that
    decision. This deliberately does not reuse prior frame classifications:
    a retroactive schedule correction may affect a later decision, but never
    changes a frame already emitted for an earlier decision.
    """
    if not isinstance(registry, ScheduleRegistry):
        raise TypeError("registry must be a ScheduleRegistry")
    if not isinstance(calendars_by_schedule_id, Mapping):
        raise TypeError("calendars_by_schedule_id must be a mapping")

    raw_arrival_ledger = []
    output: list[PointInTimeReplayCalendarFrame] = []
    previous_decision: datetime | None = None
    previous_count = 0

    for frame in frames:
        if not isinstance(frame, ReplayFrame):
            raise TypeError("frames must contain ReplayFrame instances")
        if frame.clock is not ReplayClock.RECEIVE_TIME:
            raise ValueError("point-in-time calendar resolution requires RECEIVE_TIME")
        decision = frame.decision_timestamp
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("decision timestamps must be nondecreasing")
        expected_count = previous_count + len(frame.newly_available_events)
        if frame.available_event_count != expected_count:
            raise ValueError("cumulative replay count does not match incremental arrivals")
        previous_decision = decision
        previous_count = frame.available_event_count

        for event in frame.newly_available_events:
            if event.receive_timestamp is None:
                raise ValueError("operational replay event lacks receive_timestamp")
            if event.receive_timestamp > decision:
                raise ValueError("event was received after decision timestamp")
            if event.event_timestamp > decision:
                raise ValueError("event_timestamp is after decision_timestamp")
        raw_arrival_ledger.extend(frame.newly_available_events)
        if len(raw_arrival_ledger) != frame.available_event_count:
            raise ValueError("raw arrival ledger does not reconcile to replay count")

        resolved = resolve_calendar_for_decision(
            registry,
            dict(calendars_by_schedule_id),
            instrument=instrument,
            decision_timestamp=decision,
        )
        calendar = resolved.calendar
        newly_scoped = scope_tick_events_with_calendar(
            frame.newly_available_events, calendar
        )
        visible_scoped = scope_tick_events_with_calendar(
            tuple(raw_arrival_ledger), calendar
        )
        output.append(PointInTimeReplayCalendarFrame(
            decision_timestamp=decision,
            replay_frame=frame,
            resolved_calendar=resolved,
            newly_scoped_events=newly_scoped,
            visible_scoped_events=visible_scoped,
        ))

    return tuple(output)


def _calendar_provenance(
    resolved: ResolvedTradingCalendar,
) -> dict[str, object]:
    """Create a stable scalar provenance record suitable for snapshot storage."""
    schedule = resolved.schedule
    calendar = resolved.calendar
    return {
        "instrument": schedule.instrument,
        "exchange": schedule.exchange,
        "schedule_id": schedule.schedule_id,
        "schedule_source_title": schedule.source_title,
        "schedule_source_reference": schedule.source_reference,
        "schedule_published_on": schedule.published_on.isoformat(),
        "schedule_recorded_from": schedule.recorded_from.isoformat(),
        "schedule_recorded_until": (
            schedule.recorded_until.isoformat()
            if schedule.recorded_until is not None else None
        ),
        "schedule_effective_from": schedule.effective_from.isoformat(),
        "schedule_effective_until": (
            schedule.effective_until.isoformat()
            if schedule.effective_until is not None else None
        ),
        "calendar_version": calendar.calendar_version,
        "calendar_source": calendar.source,
        "calendar_source_reference": calendar.source_reference,
        "timezone_name": schedule.timezone_name,
        "trading_date": resolved.trading_date.isoformat(),
        "knowledge_cutoff": resolved.knowledge_cutoff.isoformat(),
        "decision_timestamp": resolved.decision_timestamp.isoformat(),
    }


def build_snapshots_from_point_in_time_replay(
    frames: Sequence[PointInTimeReplayCalendarFrame],
    parameters: SnapshotParameters,
    *,
    completeness_attestations: Mapping[str, SessionCompletenessAttestation] | None = None,
) -> tuple[SnapshotBuildResult, ...]:
    """Build snapshots using each frame's resolved calendar and visible prefix.

    Each decision is passed to the existing channel orchestrator as an
    independent one-decision replay prefix. The prefix contains exactly the
    events visible at that decision, in original receive order. This preserves
    the existing orchestrator's validation and channel calculations without
    misrepresenting incremental arrivals across separate decisions.
    """
    results: list[SnapshotBuildResult] = []
    for frame in frames:
        if not isinstance(frame, PointInTimeReplayCalendarFrame):
            raise TypeError("frames must contain PointInTimeReplayCalendarFrame instances")
        visible_events = tuple(item.event for item in frame.visible_scoped_events)
        prefix = ReplayFrame(
            decision_timestamp=frame.decision_timestamp,
            clock=ReplayClock.RECEIVE_TIME,
            newly_available_events=visible_events,
            available_event_count=len(visible_events),
            late_arrival_count=frame.replay_frame.late_arrival_count,
            max_event_timestamp_seen=frame.replay_frame.max_event_timestamp_seen,
            max_receive_timestamp_seen=frame.replay_frame.max_receive_timestamp_seen,
        )
        calendar_frame = ReplayCalendarFrame(
            decision_timestamp=frame.decision_timestamp,
            replay_frame=prefix,
            newly_scoped_events=frame.visible_scoped_events,
        )
        result = build_snapshots_from_replay(
            (calendar_frame,),
            frame.resolved_calendar.calendar,
            parameters,
            completeness_attestations=completeness_attestations,
        )[0]
        if result.snapshot is not None:
            snapshot = replace(
                result.snapshot,
                calendar_provenance=_calendar_provenance(frame.resolved_calendar),
            )
            result = replace(result, snapshot=snapshot)
        results.append(result)
    return tuple(results)

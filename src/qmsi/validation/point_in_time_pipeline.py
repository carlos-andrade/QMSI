"""Bitemporal replay-to-snapshot pipeline with incremental event ledgers.

Each decision resolves its session calendar. Each visible event is resolved on
its own valid-time date using the knowledge cutoff of that decision. Existing
events are reclassified only when the date-only knowledge cutoff advances,
rather than copying the full event prefix at every decision.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Mapping, Sequence

from qmsi.market_calendar import CalendarStatus, TradingCalendar
from qmsi.calendar_artifact_registry import CalendarArtifactRegistry
from qmsi.schedule_registry import ScheduleRegistry
from qmsi.session import SessionScopedTickEvent, scope_tick_events_with_calendar
from qmsi.validation.calendar_resolution import (
    ResolvedTradingCalendar,
    resolve_calendar_for_decision,
    resolve_calendar_for_timestamp,
)
from qmsi.validation.replay import ReplayClock, ReplayFrame
from qmsi.validation.replay_calendar import ReplayCalendarFrame
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotBuildResult,
    SnapshotParameters,
    build_snapshots_from_replay,
)


def _validate_event_scope(
    event,
    scoped: SessionScopedTickEvent,
    resolution: ResolvedTradingCalendar,
    decision: datetime,
) -> None:
    if not isinstance(resolution, ResolvedTradingCalendar):
        raise TypeError("event resolution must be ResolvedTradingCalendar")
    if event.receive_timestamp is None or event.receive_timestamp > decision:
        raise ValueError("event was not received by the decision")
    if event.event_timestamp > decision:
        raise ValueError("event timestamp is after the decision")
    if resolution.decision_timestamp != decision:
        raise ValueError("event calendar must use this frame's knowledge time")
    if resolution.valid_timestamp != event.event_timestamp:
        raise ValueError("event calendar valid time must equal event_timestamp")
    if resolution.knowledge_cutoff != (
        resolution.decision_timestamp.astimezone(
            ZoneInfo(resolution.schedule.timezone_name)
        ).date() - timedelta(days=1)
    ):
        raise ValueError("event calendar knowledge cutoff is inconsistent with decision")
    if scoped.event != event:
        raise ValueError("scoped event payload differs from raw event")
    expected = scope_tick_events_with_calendar((event,), resolution.calendar)[0]
    if expected != scoped:
        raise ValueError("event scope does not match its bitemporal calendar")


@dataclass(frozen=True, slots=True)
class PointInTimeReplayCalendarFrame:
    """Incremental arrivals plus optional full reclassification at a knowledge-time change."""

    decision_timestamp: datetime
    replay_frame: ReplayFrame
    resolved_calendar: ResolvedTradingCalendar
    newly_scoped_events: tuple[SessionScopedTickEvent, ...]
    newly_event_resolutions: tuple[ResolvedTradingCalendar, ...]
    reclassified_visible_scoped_events: tuple[SessionScopedTickEvent, ...] | None = None
    reclassified_visible_resolutions: tuple[ResolvedTradingCalendar, ...] | None = None

    def __post_init__(self) -> None:
        if self.replay_frame.clock is not ReplayClock.RECEIVE_TIME:
            raise ValueError("point-in-time calendar frames require RECEIVE_TIME replay")
        if self.decision_timestamp != self.replay_frame.decision_timestamp:
            raise ValueError("decision timestamp must match replay frame")
        if not isinstance(self.resolved_calendar, ResolvedTradingCalendar):
            raise TypeError("resolved_calendar must be ResolvedTradingCalendar")
        if not isinstance(self.resolved_calendar, ResolvedTradingCalendar):
            raise TypeError("resolved_calendar must be ResolvedTradingCalendar")
        if self.resolved_calendar.decision_timestamp != self.decision_timestamp:
            raise ValueError("decision calendar must be resolved at this decision")
        if self.resolved_calendar.valid_timestamp != self.decision_timestamp:
            raise ValueError("decision calendar valid-time instant must equal decision")
        if len(self.newly_scoped_events) != len(self.replay_frame.newly_available_events):
            raise ValueError("newly scoped events must preserve every incremental arrival")
        if len(self.newly_event_resolutions) != len(self.newly_scoped_events):
            raise ValueError("each incremental event must have one calendar resolution")
        if tuple(item.event for item in self.newly_scoped_events) != (
            self.replay_frame.newly_available_events
        ):
            raise ValueError("newly scoped events must preserve receive order")
        for event, scoped, resolution in zip(
            self.replay_frame.newly_available_events,
            self.newly_scoped_events,
            self.newly_event_resolutions,
        ):
            _validate_event_scope(event, scoped, resolution, self.decision_timestamp)

        has_reclassified_scopes = self.reclassified_visible_scoped_events is not None
        has_reclassified_resolutions = self.reclassified_visible_resolutions is not None
        if has_reclassified_scopes != has_reclassified_resolutions:
            raise ValueError("reclassified scopes and resolutions must be supplied together")
        if has_reclassified_scopes:
            scopes = self.reclassified_visible_scoped_events
            resolutions = self.reclassified_visible_resolutions
            assert scopes is not None and resolutions is not None
            if len(scopes) != self.replay_frame.available_event_count:
                raise ValueError("reclassified visible scopes must match cumulative replay count")
            if len(resolutions) != len(scopes):
                raise ValueError("each reclassified event must have one calendar resolution")
            if self.newly_scoped_events:
                suffix = scopes[-len(self.newly_scoped_events):]
                if suffix != self.newly_scoped_events:
                    raise ValueError("reclassified prefix must end with current incremental scopes")
            previous_receive = None
            for scoped, resolution in zip(scopes, resolutions):
                _validate_event_scope(
                    scoped.event, scoped, resolution, self.decision_timestamp
                )
                if (
                    previous_receive is not None
                    and scoped.event.receive_timestamp < previous_receive
                ):
                    raise ValueError("reclassified event ledger must preserve receive order")
                previous_receive = scoped.event.receive_timestamp


def scope_point_in_time_replay(
    frames: Sequence[ReplayFrame],
    registry: ScheduleRegistry,
    calendars_by_schedule_id: Mapping[str, TradingCalendar] | CalendarArtifactRegistry,
    *,
    instrument: str,
) -> tuple[PointInTimeReplayCalendarFrame, ...]:
    """Resolve event valid time separately from each decision's knowledge time.

    The raw arrival ledger remains in receive order. New arrivals are resolved
    incrementally. When the conservative knowledge cutoff advances, the
    adapter emits one full reclassification ledger so the consumer can update
    old event scopes without rewriting any earlier output frame.
    """
    if not isinstance(registry, ScheduleRegistry):
        raise TypeError("registry must be a ScheduleRegistry")
    if not isinstance(calendars_by_schedule_id, (Mapping, CalendarArtifactRegistry)):
        raise TypeError("calendars_by_schedule_id must be a mapping or CalendarArtifactRegistry")
    if not isinstance(instrument, str) or not instrument.strip():
        raise ValueError("instrument must be a non-empty string")

    calendars = calendars_by_schedule_id
    raw_ledger = []
    scoped_ledger: list[SessionScopedTickEvent] = []
    resolution_ledger: list[ResolvedTradingCalendar] = []
    output: list[PointInTimeReplayCalendarFrame] = []
    previous_decision: datetime | None = None
    previous_count = 0
    previous_knowledge_cutoff = None
    previous_receive_timestamp: datetime | None = None
    stream_identity: tuple[str, str, str] | None = None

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

        decision_resolution = resolve_calendar_for_decision(
            registry, calendars, instrument=instrument, decision_timestamp=decision
        )
        new_scopes = []
        new_resolutions = []
        for event in frame.newly_available_events:
            identity = (event.source_id, event.symbol, event.contract)
            if stream_identity is None:
                stream_identity = identity
            elif identity != stream_identity:
                raise ValueError("replay stream cannot mix source, symbol or contract")
            if event.receive_timestamp is None:
                raise ValueError("operational replay event lacks receive_timestamp")
            if event.receive_timestamp > decision:
                raise ValueError("event was received after decision timestamp")
            if event.event_timestamp > decision:
                raise ValueError("event_timestamp is after decision_timestamp")
            if (
                previous_receive_timestamp is not None
                and event.receive_timestamp < previous_receive_timestamp
            ):
                raise ValueError("incremental arrivals violate receive-time ordering")
            previous_receive_timestamp = event.receive_timestamp

            event_resolution = resolve_calendar_for_timestamp(
                registry,
                calendars,
                instrument=instrument,
                valid_timestamp=event.event_timestamp,
                knowledge_as_of_timestamp=decision,
            )
            scoped = scope_tick_events_with_calendar(
                (event,), event_resolution.calendar
            )[0]
            new_scopes.append(scoped)
            new_resolutions.append(event_resolution)

        raw_ledger.extend(frame.newly_available_events)
        scoped_ledger.extend(new_scopes)
        resolution_ledger.extend(new_resolutions)

        reclassified_scopes = None
        reclassified_resolutions = None
        cutoff_changed = (
            previous_knowledge_cutoff is not None
            and decision_resolution.knowledge_cutoff != previous_knowledge_cutoff
        )
        if cutoff_changed:
            refreshed_resolutions = tuple(
                resolve_calendar_for_timestamp(
                    registry,
                    calendars,
                    instrument=instrument,
                    valid_timestamp=event.event_timestamp,
                    knowledge_as_of_timestamp=decision,
                )
                for event in raw_ledger
            )
            refreshed_scopes = tuple(
                scope_tick_events_with_calendar(
                    (event,), resolution.calendar
                )[0]
                for event, resolution in zip(raw_ledger, refreshed_resolutions)
            )
            scoped_ledger = list(refreshed_scopes)
            resolution_ledger = list(refreshed_resolutions)
            reclassified_scopes = refreshed_scopes
            reclassified_resolutions = refreshed_resolutions

        if not (
            len(raw_ledger) == len(scoped_ledger) == len(resolution_ledger)
            == frame.available_event_count
        ):
            raise ValueError("bitemporal event ledgers do not reconcile to replay count")

        output.append(PointInTimeReplayCalendarFrame(
            decision_timestamp=decision,
            replay_frame=frame,
            resolved_calendar=decision_resolution,
            newly_scoped_events=tuple(new_scopes),
            newly_event_resolutions=tuple(new_resolutions),
            reclassified_visible_scoped_events=reclassified_scopes,
            reclassified_visible_resolutions=reclassified_resolutions,
        ))
        previous_knowledge_cutoff = decision_resolution.knowledge_cutoff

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
        "calendar_artifact_id": resolved.artifact.artifact_id if resolved.artifact else None,
        "calendar_artifact_sha256": resolved.artifact.content_sha256 if resolved.artifact else None,
        "calendar_artifact_published_on": resolved.artifact.published_on.isoformat() if resolved.artifact else None,
        "calendar_artifact_recorded_from": resolved.artifact.recorded_from.isoformat() if resolved.artifact else None,
        "calendar_artifact_recorded_until": resolved.artifact.recorded_until.isoformat() if resolved.artifact and resolved.artifact.recorded_until else None,
        "calendar_source": calendar.source,
        "calendar_source_reference": calendar.source_reference,
        "timezone_name": schedule.timezone_name,
        "trading_date": resolved.trading_date.isoformat(),
        "knowledge_cutoff": resolved.knowledge_cutoff.isoformat(),
        "decision_timestamp": resolved.decision_timestamp.isoformat(),
    }


def _is_quarantined(item: SessionScopedTickEvent) -> bool:
    return (
        item.session_id is None
        or item.segment_status not in {
            CalendarStatus.CONTINUOUS,
            CalendarStatus.AUCTION,
        }
    )


def build_snapshots_from_point_in_time_replay(
    frames: Sequence[PointInTimeReplayCalendarFrame],
    parameters: SnapshotParameters,
    *,
    completeness_attestations: Mapping[str, SessionCompletenessAttestation] | None = None,
) -> tuple[SnapshotBuildResult, ...]:
    """Build snapshots using incremental event ledgers and per-decision calendars.

    Event scopes are updated incrementally. A full ledger is replaced only when
    the date-only knowledge cutoff advances. A per-session index keeps each
    decision's channel input limited to the active session.
    """
    raw_ledger = []
    scoped_ledger: list[SessionScopedTickEvent] = []
    resolution_ledger: list[ResolvedTradingCalendar] = []
    session_index: dict[tuple[str, str], list[SessionScopedTickEvent]] = {}
    quarantined_count = 0
    previous_count = 0
    previous_decision: datetime | None = None
    previous_knowledge_cutoff = None
    previous_receive_timestamp: datetime | None = None
    results: list[SnapshotBuildResult] = []

    for frame in frames:
        if not isinstance(frame, PointInTimeReplayCalendarFrame):
            raise TypeError("frames must contain PointInTimeReplayCalendarFrame instances")
        decision = frame.decision_timestamp
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("decision timestamps must be nondecreasing")
        expected_count = previous_count + len(frame.replay_frame.newly_available_events)
        if frame.replay_frame.available_event_count != expected_count:
            raise ValueError("cumulative replay count does not match incremental arrivals")
        if (
            previous_knowledge_cutoff is not None
            and frame.resolved_calendar.knowledge_cutoff != previous_knowledge_cutoff
            and frame.reclassified_visible_scoped_events is None
        ):
            raise ValueError("knowledge cutoff advanced without a full event reclassification")
        if (
            previous_knowledge_cutoff is not None
            and frame.resolved_calendar.knowledge_cutoff == previous_knowledge_cutoff
            and frame.reclassified_visible_scoped_events is not None
        ):
            raise ValueError("full event reclassification supplied without a knowledge cutoff change")
        for event in frame.replay_frame.newly_available_events:
            if (
                previous_receive_timestamp is not None
                and event.receive_timestamp < previous_receive_timestamp
            ):
                raise ValueError("incremental arrivals violate receive-time ordering")
            previous_receive_timestamp = event.receive_timestamp
        raw_ledger.extend(frame.replay_frame.newly_available_events)
        scoped_ledger.extend(frame.newly_scoped_events)
        resolution_ledger.extend(frame.newly_event_resolutions)
        if len(raw_ledger) != frame.replay_frame.available_event_count:
            raise ValueError("raw ledger does not match cumulative replay count")
        if not (
            len(scoped_ledger) == len(resolution_ledger) == len(raw_ledger)
        ):
            raise ValueError("event scope and resolution ledgers do not reconcile")

        if frame.reclassified_visible_scoped_events is not None:
            refreshed = frame.reclassified_visible_scoped_events
            refreshed_resolutions = frame.reclassified_visible_resolutions
            assert refreshed_resolutions is not None
            if tuple(item.event for item in refreshed) != tuple(raw_ledger):
                raise ValueError("reclassified event ledger does not match raw receive ledger")
            scoped_ledger = list(refreshed)
            resolution_ledger = list(refreshed_resolutions)
            session_index = {}
            quarantined_count = 0
            for item in scoped_ledger:
                if item.session_id is not None:
                    session_index.setdefault(
                        (item.session_id, item.calendar_version), []
                    ).append(item)
                quarantined_count += int(_is_quarantined(item))
        else:
            for item in frame.newly_scoped_events:
                if item.session_id is not None:
                    session_index.setdefault(
                        (item.session_id, item.calendar_version), []
                    ).append(item)
                quarantined_count += int(_is_quarantined(item))

        if len(raw_ledger) != frame.replay_frame.available_event_count:
            raise ValueError("arrival ledger length does not match replay cumulative count")
        previous_count = frame.replay_frame.available_event_count
        previous_decision = decision
        previous_knowledge_cutoff = frame.resolved_calendar.knowledge_cutoff

        calendar = frame.resolved_calendar.calendar
        match = calendar.classify(decision)
        session_events = tuple(
            session_index.get((match.session_id, calendar.calendar_version), ())
            if match.session_id is not None else ()
        )
        prefix = ReplayFrame(
            decision_timestamp=decision,
            clock=ReplayClock.RECEIVE_TIME,
            newly_available_events=tuple(item.event for item in session_events),
            available_event_count=len(session_events),
            late_arrival_count=frame.replay_frame.late_arrival_count,
            max_event_timestamp_seen=frame.replay_frame.max_event_timestamp_seen,
            max_receive_timestamp_seen=frame.replay_frame.max_receive_timestamp_seen,
        )
        calendar_frame = ReplayCalendarFrame(
            decision_timestamp=decision,
            replay_frame=prefix,
            newly_scoped_events=session_events,
        )
        result = build_snapshots_from_replay(
            (calendar_frame,),
            calendar,
            parameters,
            completeness_attestations=completeness_attestations,
        )[0]
        if result.snapshot is not None:
            snapshot = replace(
                result.snapshot,
                calendar_provenance=_calendar_provenance(frame.resolved_calendar),
            )
            result = replace(result, snapshot=snapshot)
        result = replace(result, quarantined_event_count=quarantined_count)
        results.append(result)

    return tuple(results)

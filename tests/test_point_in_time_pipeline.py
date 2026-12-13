"""Synthetic tests for the bitemporal replay-to-snapshot pipeline."""
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from qmsi.market_calendar import (
    CalendarSession,
    SegmentType,
    TradingCalendar,
    TradingSegment,
)
from qmsi.schedule_registry import (
    FactStatus,
    ScheduleFact,
    ScheduleRegistry,
    ScheduleVersion,
)
from qmsi.tick_contract import AggressorSide, TickEvent
from qmsi.validation.point_in_time_pipeline import (
    PointInTimeReplayCalendarFrame,
    build_snapshots_from_point_in_time_replay,
    scope_point_in_time_replay,
)
from qmsi.validation.replay import ReplayClock, replay_at_decisions
from qmsi.validation.snapshot import ChannelId, ObservationStatus
from qmsi.validation.snapshot_orchestrator import SnapshotParameters


TZ = "America/Sao_Paulo"
UTC = timezone.utc
SOURCE = "https://example.test/schedule"
INSTRUMENT = "FUT WIN"


def make_schedule(
    schedule_id,
    *,
    published=date(2026, 12, 1),
    recorded_from=None,
    recorded_until=None,
    supersedes=(),
):
    return ScheduleVersion(
        schedule_id=schedule_id,
        exchange="B3",
        instrument=INSTRUMENT,
        timezone_name=TZ,
        effective_from=date(2026, 12, 1),
        effective_until=date(2026, 12, 31),
        published_on=published,
        recorded_from=recorded_from,
        recorded_until=recorded_until,
        supersedes_schedule_ids=supersedes,
        source_title=f"Synthetic schedule {schedule_id}",
        source_reference=f"{SOURCE}/{schedule_id}",
        facts=(ScheduleFact(
            "REGULAR_TRADING_OPEN", FactStatus.DOCUMENTED, "09:00",
            "Regular trading open", "Synthetic test fixture",
        ),),
    )


def utc_session_bounds(day):
    local = datetime(day.year, day.month, day.day, 9, 0, tzinfo=ZoneInfo(TZ))
    opened = local.astimezone(UTC)
    closed = (local + timedelta(hours=4)).astimezone(UTC)
    return opened, closed


def make_calendar(schedule_id, days):
    sessions = []
    for day in days:
        opened, closed = utc_session_bounds(day)
        sessions.append(CalendarSession(
            session_id=f"{schedule_id}-{day.isoformat()}",
            session_date=day,
            open_timestamp=opened,
            close_timestamp=closed,
            segments=(TradingSegment(
                f"CONT-{day.isoformat()}",
                SegmentType.CONTINUOUS,
                opened,
                closed,
            ),),
            schedule_id=schedule_id,
            source_reference=f"{SOURCE}/{schedule_id}",
        ))
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name=TZ,
        calendar_version=f"CAL-{schedule_id}",
        source="B3",
        source_reference=f"{SOURCE}/{schedule_id}",
        sessions=tuple(sessions),
    )


def make_events(day, *, count=5, source="synthetic-feed"):
    opened, _ = utc_session_bounds(day)
    events = []
    for index in range(count):
        event_time = opened + timedelta(seconds=index * 10)
        events.append(TickEvent(
            event_timestamp=event_time,
            receive_timestamp=event_time + timedelta(seconds=1),
            symbol="WIN",
            contract="WINZ26",
            price=Decimal(100 + index),
            quantity=Decimal(index + 1),
            source_id=source,
            trade_id=f"{day.isoformat()}-{index}",
            sequence_number=index + 1,
            aggressor_side=(
                AggressorSide.BUY if index % 2 == 0 else AggressorSide.SELL
            ),
            aggressor_method="SYNTHETIC-LABEL",
        ))
    return tuple(events)


def decision(day, second=60):
    opened, _ = utc_session_bounds(day)
    return opened + timedelta(seconds=second)


def test_point_in_time_adapter_resolves_calendar_for_each_decision():
    day = date(2026, 12, 14)
    schedule = make_schedule("S1")
    registry = ScheduleRegistry((schedule,))
    calendar = make_calendar("S1", (day,))
    events = make_events(day)
    replay = replay_at_decisions(
        events,
        (decision(day),),
        clock=ReplayClock.RECEIVE_TIME,
    )

    frames = scope_point_in_time_replay(
        replay, registry, {"S1": calendar}, instrument=INSTRUMENT
    )

    assert len(frames) == 1
    frame = frames[0]
    assert frame.resolved_calendar.schedule.schedule_id == "S1"
    assert frame.resolved_calendar.calendar.calendar_version == "CAL-S1"
    assert len(frame.newly_scoped_events) == len(events)
    assert len(frame.newly_event_resolutions) == len(events)
    assert all(item.session_id == "S1-2026-12-14" for item in frame.newly_scoped_events)


def test_retroactive_correction_changes_only_later_decision_classification():
    day1 = date(2026, 12, 19)
    day2 = date(2026, 12, 21)
    first = make_schedule(
        "V1", published=date(2026, 12, 1),
        recorded_until=date(2026, 12, 20),
    )
    correction = make_schedule(
        "V2", published=date(2026, 12, 20),
        recorded_from=date(2026, 12, 20),
        supersedes=("V1",),
    )
    registry = ScheduleRegistry((first, correction))
    calendars = {
        "V1": make_calendar("V1", (day1, day2)),
        "V2": make_calendar("V2", (day1, day2)),
    }
    first_events = make_events(day1, count=2)
    second_events = make_events(day2, count=2)
    stream = (*first_events, *second_events)
    replay = replay_at_decisions(
        stream,
        (decision(day1, 30), decision(day2, 30)),
        clock=ReplayClock.RECEIVE_TIME,
    )

    frames = scope_point_in_time_replay(
        replay, registry, calendars, instrument=INSTRUMENT
    )

    assert frames[0].resolved_calendar.schedule.schedule_id == "V1"
    assert frames[1].resolved_calendar.schedule.schedule_id == "V2"
    assert frames[1].reclassified_visible_resolutions[0].schedule.schedule_id == "V2"
    assert all(
        item.calendar_version == "CAL-V1"
        for item in frames[0].newly_scoped_events
    )
    assert all(
        item.calendar_version == "CAL-V2"
        for item in frames[1].reclassified_visible_scoped_events
    )
    assert frames[0].newly_scoped_events[0].session_id == "V1-2026-12-19"
    assert frames[1].reclassified_visible_scoped_events[0].session_id == "V2-2026-12-19"


def test_point_in_time_orchestrator_persists_calendar_and_schedule_provenance():
    day = date(2026, 12, 14)
    schedule = make_schedule("S1")
    registry = ScheduleRegistry((schedule,))
    calendar = make_calendar("S1", (day,))
    replay = replay_at_decisions(
        make_events(day),
        (decision(day),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    frames = scope_point_in_time_replay(
        replay, registry, {"S1": calendar}, instrument=INSTRUMENT
    )

    results = build_snapshots_from_point_in_time_replay(
        frames,
        SnapshotParameters(3, timedelta(seconds=30), 2),
    )
    snapshot = results[0].snapshot

    assert snapshot is not None
    assert snapshot.calendar_version == "CAL-S1"
    assert snapshot.calendar_provenance["schedule_id"] == "S1"
    assert snapshot.calendar_provenance["calendar_version"] == "CAL-S1"
    assert snapshot.calendar_provenance["knowledge_cutoff"] == "2026-12-13"
    assert snapshot.calendar_provenance["decision_timestamp"] == decision(day).isoformat()
    assert snapshot.observations[ChannelId.P].status is ObservationStatus.AVAILABLE
    assert snapshot.observations[ChannelId.L].status is ObservationStatus.UNAVAILABLE


def test_point_in_time_orchestrator_rejects_mixed_frame_types():
    with pytest.raises(TypeError, match="PointInTimeReplayCalendarFrame"):
        build_snapshots_from_point_in_time_replay(
            (object(),), SnapshotParameters(3, timedelta(seconds=30), 2)
        )


def test_point_in_time_adapter_rejects_replay_count_mismatch():
    day = date(2026, 12, 14)
    registry = ScheduleRegistry((make_schedule("S1"),))
    calendar = make_calendar("S1", (day,))
    replay = replay_at_decisions(
        make_events(day), (decision(day),), clock=ReplayClock.RECEIVE_TIME
    )
    malformed = (
        replay[0].__class__(
            decision_timestamp=replay[0].decision_timestamp,
            clock=replay[0].clock,
            newly_available_events=replay[0].newly_available_events,
            available_event_count=replay[0].available_event_count + 1,
            late_arrival_count=replay[0].late_arrival_count,
            max_event_timestamp_seen=replay[0].max_event_timestamp_seen,
            max_receive_timestamp_seen=replay[0].max_receive_timestamp_seen,
        ),
    )
    with pytest.raises(ValueError, match="cumulative replay count"):
        scope_point_in_time_replay(
            malformed, registry, {"S1": calendar}, instrument=INSTRUMENT
        )


def test_point_in_time_adapter_requires_calendar_for_resolved_schedule():
    day = date(2026, 12, 14)
    registry = ScheduleRegistry((make_schedule("S1"),))
    replay = replay_at_decisions(
        make_events(day), (decision(day),), clock=ReplayClock.RECEIVE_TIME
    )
    with pytest.raises(LookupError, match="no TradingCalendar"):
        scope_point_in_time_replay(
            replay, registry, {}, instrument=INSTRUMENT
        )


def test_event_valid_time_and_decision_knowledge_time_are_resolved_independently():
    old_day = date(2026, 12, 19)
    new_day = date(2026, 12, 21)
    first = ScheduleVersion(
        schedule_id="V1",
        exchange="B3",
        instrument=INSTRUMENT,
        timezone_name=TZ,
        effective_from=date(2026, 12, 1),
        effective_until=date(2026, 12, 19),
        published_on=date(2026, 12, 1),
        source_title="Synthetic schedule V1",
        source_reference=f"{SOURCE}/V1",
        facts=(ScheduleFact(
            "REGULAR_TRADING_OPEN", FactStatus.DOCUMENTED, "09:00",
            "Regular trading open", "Synthetic test fixture",
        ),),
    )
    nonretroactive = ScheduleVersion(
        schedule_id="V2",
        exchange="B3",
        instrument=INSTRUMENT,
        timezone_name=TZ,
        effective_from=date(2026, 12, 20),
        effective_until=date(2026, 12, 31),
        published_on=date(2026, 12, 20),
        recorded_from=date(2026, 12, 20),
        supersedes_schedule_ids=("V1",),
        source_title="Synthetic schedule V2",
        source_reference=f"{SOURCE}/V2",
        facts=(ScheduleFact(
            "REGULAR_TRADING_OPEN", FactStatus.DOCUMENTED, "09:00",
            "Regular trading open", "Synthetic test fixture",
        ),),
    )
    registry = ScheduleRegistry((first, nonretroactive))
    calendars = {
        "V1": make_calendar("V1", (old_day,)),
        "V2": make_calendar("V2", (new_day,)),
    }
    events = (*make_events(old_day, count=2), *make_events(new_day, count=2))
    replay = replay_at_decisions(
        events,
        (decision(new_day, 30),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    frame = scope_point_in_time_replay(
        replay, registry, calendars, instrument=INSTRUMENT
    )[0]

    assert frame.resolved_calendar.schedule.schedule_id == "V2"
    assert frame.newly_event_resolutions[0].schedule.schedule_id == "V1"
    assert frame.newly_event_resolutions[-1].schedule.schedule_id == "V2"
    assert frame.newly_scoped_events[0].calendar_version == "CAL-V1"
    assert frame.newly_scoped_events[-1].calendar_version == "CAL-V2"


def test_same_knowledge_cutoff_keeps_event_scoping_incremental():
    day = date(2026, 12, 14)
    registry = ScheduleRegistry((make_schedule("S1"),))
    calendar = make_calendar("S1", (day,))
    replay = replay_at_decisions(
        make_events(day),
        (decision(day, 20), decision(day, 60)),
        clock=ReplayClock.RECEIVE_TIME,
    )
    frames = scope_point_in_time_replay(
        replay, registry, {"S1": calendar}, instrument=INSTRUMENT
    )
    assert frames[0].reclassified_visible_scoped_events is None
    assert frames[1].reclassified_visible_scoped_events is None
    assert len(frames[0].newly_scoped_events) == 2
    assert len(frames[1].newly_scoped_events) == 3


def test_snapshot_builder_rejects_missing_reclassification_after_cutoff_change():
    day1 = date(2026, 12, 19)
    day2 = date(2026, 12, 21)
    first = make_schedule(
        "V1", published=date(2026, 12, 1),
        recorded_until=date(2026, 12, 20),
    )
    correction = make_schedule(
        "V2", published=date(2026, 12, 20),
        recorded_from=date(2026, 12, 20),
        supersedes=("V1",),
    )
    registry = ScheduleRegistry((first, correction))
    calendars = {
        "V1": make_calendar("V1", (day1, day2)),
        "V2": make_calendar("V2", (day1, day2)),
    }
    replay = replay_at_decisions(
        (*make_events(day1, count=2), *make_events(day2, count=2)),
        (decision(day1, 30), decision(day2, 30)),
        clock=ReplayClock.RECEIVE_TIME,
    )
    frames = scope_point_in_time_replay(
        replay, registry, calendars, instrument=INSTRUMENT
    )
    tampered_second = replace(
        frames[1],
        reclassified_visible_scoped_events=None,
        reclassified_visible_resolutions=None,
    )
    with pytest.raises(ValueError, match="knowledge cutoff advanced"):
        build_snapshots_from_point_in_time_replay(
            (frames[0], tampered_second),
            SnapshotParameters(3, timedelta(seconds=30), 2),
        )


def test_point_in_time_pipeline_resolves_calendar_artifact_registry_and_persists_hash():
    from qmsi.calendar_artifact_registry import (
        CalendarArtifactRegistry,
        CalendarArtifactVersion,
    )

    day = date(2026, 12, 14)
    schedule = make_schedule("S1")
    schedules = ScheduleRegistry((schedule,))
    calendar = make_calendar("S1", (day,))
    artifact = CalendarArtifactVersion(
        artifact_id="ARTIFACT-S1-V1",
        schedule_id="S1",
        calendar_version=calendar.calendar_version,
        effective_from=date(2026, 12, 1),
        effective_until=date(2026, 12, 31),
        published_on=date(2026, 12, 1),
        recorded_from=date(2026, 12, 1),
        recorded_until=None,
        source_reference=calendar.source_reference,
        calendar=calendar,
    )
    artifacts = CalendarArtifactRegistry((artifact,))
    replay = replay_at_decisions(
        make_events(day),
        (decision(day),),
        clock=ReplayClock.RECEIVE_TIME,
    )

    frames = scope_point_in_time_replay(
        replay, schedules, artifacts, instrument=INSTRUMENT
    )
    assert frames[0].resolved_calendar.artifact == artifact

    results = build_snapshots_from_point_in_time_replay(
        frames,
        SnapshotParameters(3, timedelta(seconds=30), 2),
    )
    snapshot = results[0].snapshot
    assert snapshot is not None
    assert snapshot.calendar_provenance["calendar_artifact_id"] == "ARTIFACT-S1-V1"
    assert snapshot.calendar_provenance["calendar_artifact_sha256"] == artifact.content_sha256

from dataclasses import replace
from datetime import date, datetime, timezone
import json

import pytest

from qmsi.calendar_artifact_registry import (
    CalendarArtifactRegistry,
    CalendarArtifactUnavailableError,
    CalendarArtifactVersion,
)
from qmsi.market_calendar import (
    CalendarSession,
    SegmentType,
    TradingCalendar,
    TradingSegment,
)


def make_calendar(version="CAL-V1", source_ref="fixture-ref"):
    day = date(2026, 12, 10)
    start = datetime(2026, 12, 10, 13, tzinfo=timezone.utc)
    end = datetime(2026, 12, 10, 21, tzinfo=timezone.utc)
    session = CalendarSession(
        session_id="WIN-2026-12-10",
        session_date=day,
        open_timestamp=start,
        close_timestamp=end,
        segments=(TradingSegment("CONT", SegmentType.CONTINUOUS, start, end),),
        schedule_id="SCHEDULE-1",
        source_reference=source_ref,
    )
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version=version,
        source="synthetic fixture",
        source_reference=source_ref,
        sessions=(session,),
    )


def make_artifact(
    artifact_id="A1",
    version="CAL-V1",
    recorded_from=date(2026, 12, 1),
    recorded_until=None,
    effective_from=date(2026, 12, 1),
    effective_until=None,
    calendar=None,
):
    return CalendarArtifactVersion(
        artifact_id=artifact_id,
        schedule_id="SCHEDULE-1",
        calendar_version=version,
        effective_from=effective_from,
        effective_until=effective_until,
        published_on=date(2026, 11, 30),
        recorded_from=recorded_from,
        recorded_until=recorded_until,
        source_reference="fixture-ref",
        calendar=calendar or make_calendar(version),
    )


def test_artifact_hash_is_derived_and_verified():
    artifact = make_artifact()
    assert len(artifact.content_sha256) == 64
    with pytest.raises(ValueError, match="does not match"):
        replace(artifact, content_sha256="0" * 64)


def test_registry_resolves_by_valid_and_knowledge_time():
    old = make_artifact(
        "A1", "CAL-V1",
        recorded_from=date(2026, 11, 30),
        recorded_until=date(2026, 12, 5),
    )
    revised = make_artifact(
        "A2", "CAL-V2",
        recorded_from=date(2026, 12, 5),
        calendar=make_calendar("CAL-V2"),
    )
    registry = CalendarArtifactRegistry((old, revised))
    assert registry.resolve(
        "SCHEDULE-1", date(2026, 12, 10), date(2026, 12, 4)
    ).artifact_id == "A1"
    assert registry.resolve(
        "SCHEDULE-1", date(2026, 12, 10), date(2026, 12, 5)
    ).artifact_id == "A2"


def test_registry_rejects_simultaneous_bitemporal_overlap():
    first = make_artifact()
    second = make_artifact("A2", "CAL-V2", calendar=make_calendar("CAL-V2"))
    with pytest.raises(ValueError, match="both valid time and transaction time"):
        CalendarArtifactRegistry((first, second))


def test_registry_allows_valid_overlap_when_knowledge_intervals_are_sequential():
    old = make_artifact(
        "A1", "CAL-V1",
        recorded_from=date(2026, 11, 30),
        recorded_until=date(2026, 12, 5),
    )
    new = make_artifact(
        "A2", "CAL-V2",
        recorded_from=date(2026, 12, 5),
        calendar=make_calendar("CAL-V2"),
    )
    registry = CalendarArtifactRegistry((old, new))
    assert registry.resolve(
        "SCHEDULE-1", date(2026, 12, 10), date(2026, 12, 4)
    ).calendar_version == "CAL-V1"


def test_registry_rejects_missing_or_ambiguous_artifact():
    registry = CalendarArtifactRegistry((make_artifact(),))
    with pytest.raises(CalendarArtifactUnavailableError):
        registry.resolve("SCHEDULE-1", date(2026, 12, 10), date(2026, 11, 29))
    with pytest.raises(CalendarArtifactUnavailableError):
        registry.resolve("UNKNOWN", date(2026, 12, 10), date(2026, 12, 10))


def test_calendar_payload_is_immutable_by_content_hash():
    original = make_artifact()
    altered_calendar = make_calendar("CAL-V1", source_ref="different-ref")
    with pytest.raises(ValueError):
        replace(original, calendar=altered_calendar)


def test_registry_json_round_trip_is_deterministic():
    registry = CalendarArtifactRegistry((make_artifact(),))
    restored = CalendarArtifactRegistry.from_dict(json.loads(registry.to_json()))
    assert restored == registry
    assert restored.to_json() == registry.to_json()


def test_artifact_rejects_calendar_with_wrong_schedule_id():
    calendar = make_calendar()
    session = replace(calendar.sessions[0], schedule_id="WRONG")
    bad_calendar = replace(calendar, sessions=(session,))
    with pytest.raises(ValueError, match="schedule_id"):
        make_artifact(calendar=bad_calendar)


def test_artifact_rejects_calendar_coverage_outside_valid_interval():
    with pytest.raises(ValueError, match="after effective_until"):
        make_artifact(effective_until=date(2026, 12, 9))

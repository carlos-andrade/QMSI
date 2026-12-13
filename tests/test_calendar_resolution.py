from dataclasses import replace
from datetime import date, datetime, timezone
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
from qmsi.validation.calendar_resolution import (
    CalendarResolutionError,
    resolve_calendar_for_decision,
)


TZ = "America/Sao_Paulo"
SOURCE = "https://example.test/b3-schedule"


def version(schedule_id, *, published, recorded_from=None, recorded_until=None,
            effective_from=date(2026, 1, 1), effective_until=date(2026, 12, 31),
            supersedes=()):
    return ScheduleVersion(
        schedule_id=schedule_id,
        exchange="B3",
        instrument="FUT WIN",
        timezone_name=TZ,
        effective_from=effective_from,
        effective_until=effective_until,
        published_on=published,
        recorded_from=recorded_from,
        recorded_until=recorded_until,
        supersedes_schedule_ids=supersedes,
        source_title="Synthetic B3 schedule",
        source_reference=SOURCE + "/" + schedule_id,
        facts=(ScheduleFact(
            "REGULAR_TRADING_OPEN", FactStatus.DOCUMENTED, "09:00",
            "Regular session open", "Synthetic fixture",
        ),),
    )


def calendar(schedule_id, trading_day=date(2026, 6, 15)):
    opened = datetime(trading_day.year, trading_day.month, trading_day.day,
                      12, 0, tzinfo=timezone.utc)
    closed = datetime(trading_day.year, trading_day.month, trading_day.day,
                      21, 0, tzinfo=timezone.utc)
    session = CalendarSession(
        session_id=f"WIN-{trading_day.isoformat()}",
        session_date=trading_day,
        open_timestamp=opened,
        close_timestamp=closed,
        segments=(TradingSegment("CONT", SegmentType.CONTINUOUS, opened, closed),),
        schedule_id=schedule_id,
        source_reference=SOURCE + "/" + schedule_id,
    )
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name=TZ,
        calendar_version=f"CALENDAR-ARTIFACT-{schedule_id}",
        source="B3",
        source_reference=SOURCE,
        sessions=(session,),
    )


def decision(day=date(2026, 6, 15), hour=13):
    return datetime(day.year, day.month, day.day, hour, 0, tzinfo=ZoneInfo(TZ))


def test_resolves_calendar_using_prior_exchange_local_knowledge_date():
    v = version("S1", published=date(2026, 6, 1))
    result = resolve_calendar_for_decision(
        ScheduleRegistry((v,)), {"S1": calendar("S1")},
        instrument="FUT WIN", decision_timestamp=decision(),
    )
    assert result.schedule.schedule_id == "S1"
    assert result.trading_date == date(2026, 6, 15)
    assert result.knowledge_cutoff == date(2026, 6, 14)
    assert result.calendar.calendar_version == "CALENDAR-ARTIFACT-S1"


def test_same_day_publication_is_not_assumed_available_intraday():
    v = version("S1", published=date(2026, 6, 15))
    with pytest.raises(CalendarResolutionError, match="certainly known"):
        resolve_calendar_for_decision(
            ScheduleRegistry((v,)), {"S1": calendar("S1")},
            instrument="FUT WIN", decision_timestamp=decision(),
        )


def test_retroactive_correction_does_not_rewrite_earlier_decision():
    original = version(
        "V1", published=date(2026, 6, 1),
        recorded_until=date(2026, 6, 20),
    )
    correction = version(
        "V2", published=date(2026, 6, 20),
        recorded_from=date(2026, 6, 20),
        supersedes=("V1",),
    )
    registry = ScheduleRegistry((original, correction))
    early = resolve_calendar_for_decision(
        registry, {"V1": calendar("V1", date(2026, 6, 19)), "V2": calendar("V2", date(2026, 6, 19))},
        instrument="FUT WIN", decision_timestamp=decision(day=date(2026, 6, 19)),
    )
    later = resolve_calendar_for_decision(
        registry,
        {"V1": calendar("V1", date(2026, 6, 21)),
         "V2": calendar("V2", date(2026, 6, 21))},
        instrument="FUT WIN", decision_timestamp=decision(day=date(2026, 6, 21)),
    )
    assert early.schedule.schedule_id == "V1"
    assert later.schedule.schedule_id == "V2"


def test_rejects_calendar_from_a_future_or_wrong_schedule_version():
    v = version("S1", published=date(2026, 6, 1))
    with pytest.raises(CalendarResolutionError, match="no TradingCalendar"):
        resolve_calendar_for_decision(
            ScheduleRegistry((v,)), {"S2": calendar("S2")},
            instrument="FUT WIN", decision_timestamp=decision(),
        )


def test_rejects_session_without_matching_schedule_provenance():
    v = version("S1", published=date(2026, 6, 1))
    cal = calendar("S1")
    session = replace(cal.sessions[0], source_reference="other-source")
    bad = replace(cal, sessions=(session,))
    with pytest.raises(CalendarResolutionError, match="source_reference"):
        resolve_calendar_for_decision(
            ScheduleRegistry((v,)), {"S1": bad},
            instrument="FUT WIN", decision_timestamp=decision(),
        )


def test_rejects_naive_decision_timestamp():
    v = version("S1", published=date(2026, 6, 1))
    with pytest.raises(ValueError, match="timezone-aware"):
        resolve_calendar_for_decision(
            ScheduleRegistry((v,)), {"S1": calendar("S1")},
            instrument="FUT WIN",
            decision_timestamp=datetime(2026, 6, 15, 13),
        )


def test_exchange_local_date_controls_valid_time_resolution():
    v = version("S1", published=date(2026, 6, 1))
    instant = datetime(2026, 6, 16, 2, 0, tzinfo=timezone.utc)
    result = resolve_calendar_for_decision(
        ScheduleRegistry((v,)), {"S1": calendar("S1")},
        instrument="FUT WIN", decision_timestamp=instant,
    )
    assert result.trading_date == date(2026, 6, 15)

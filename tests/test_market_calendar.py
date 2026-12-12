from datetime import date, datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import json

import pytest

from qmsi.market_calendar import (
    CalendarSession,
    NonTradingDay,
    CalendarStatus,
    SegmentType,
    SessionKind,
    TradingCalendar,
    TradingSegment,
)


def dt(hour, minute=0):
    return datetime(2026, 12, 10, hour, minute, tzinfo=timezone.utc)


def make_session():
    return CalendarSession(
        session_id="S-2026-12-10",
        session_date=date(2026, 12, 10),
        open_timestamp=dt(12),
        close_timestamp=dt(22),
        segments=(
            TradingSegment("OPEN-AUCTION", SegmentType.AUCTION, dt(12), dt(13)),
            TradingSegment("CONT-1", SegmentType.CONTINUOUS, dt(13), dt(17)),
            TradingSegment("BREAK-1", SegmentType.BREAK, dt(17), dt(17, 15)),
            TradingSegment("CONT-2", SegmentType.CONTINUOUS, dt(17, 15), dt(21, 55)),
            TradingSegment("CLOSE-AUCTION", SegmentType.AUCTION, dt(21, 55), dt(22)),
        ),
    )


def make_calendar():
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTHETIC-TEST-V1",
        source="synthetic test fixture",
        source_reference="tests/test_market_calendar.py",
        sessions=(make_session(),),
    )


def test_classifies_continuous_auction_break_and_outside_session():
    calendar = make_calendar()
    assert calendar.classify(dt(13)).status is CalendarStatus.CONTINUOUS
    assert calendar.classify(dt(12, 30)).status is CalendarStatus.AUCTION
    assert calendar.classify(dt(17, 5)).status is CalendarStatus.BREAK
    assert calendar.classify(dt(11, 59)).status is CalendarStatus.OUTSIDE_SESSION


def test_segment_boundaries_are_left_closed_right_open():
    calendar = make_calendar()
    assert calendar.classify(dt(13)).status is CalendarStatus.CONTINUOUS
    assert calendar.classify(dt(17)).status is CalendarStatus.BREAK
    assert calendar.classify(dt(22)).status is CalendarStatus.OUTSIDE_SESSION


def test_gap_inside_session_is_not_silently_classified_as_continuous():
    session = CalendarSession(
        session_id="S",
        session_date=date(2026, 12, 10),
        open_timestamp=dt(12),
        close_timestamp=dt(22),
        segments=(
            TradingSegment("C1", SegmentType.CONTINUOUS, dt(13), dt(15)),
            TradingSegment("C2", SegmentType.CONTINUOUS, dt(16), dt(17)),
        ),
    )
    calendar = TradingCalendar(
        "B3_DERIVATIVES", "America/Sao_Paulo", "SYNTHETIC",
        "synthetic", "fixture", (session,)
    )
    match = calendar.classify(dt(15, 30))
    assert match.status is CalendarStatus.OUTSIDE_SEGMENT
    assert match.session_id == "S"


def test_rejects_naive_segment_timestamps():
    with pytest.raises(ValueError, match="timezone-aware"):
        TradingSegment(
            "C", SegmentType.CONTINUOUS,
            datetime(2026, 12, 10, 13), dt(14)
        )


def test_rejects_segment_outside_session():
    with pytest.raises(ValueError, match="inside session"):
        CalendarSession(
            "S", date(2026, 12, 10), dt(13), dt(15),
            (TradingSegment("C", SegmentType.CONTINUOUS, dt(12), dt(14)),)
        )


def test_rejects_overlapping_segments():
    with pytest.raises(ValueError, match="must not overlap"):
        CalendarSession(
            "S", date(2026, 12, 10), dt(12), dt(22),
            (
                TradingSegment("C1", SegmentType.CONTINUOUS, dt(13), dt(16)),
                TradingSegment("C2", SegmentType.CONTINUOUS, dt(15), dt(17)),
            )
        )


def test_rejects_sessions_without_continuous_segment():
    with pytest.raises(ValueError, match="at least one CONTINUOUS"):
        CalendarSession(
            "S", date(2026, 12, 10), dt(12), dt(22),
            (TradingSegment("A", SegmentType.AUCTION, dt(12), dt(13)),)
        )


def test_rejects_unknown_timezone():
    with pytest.raises(ValueError, match="unknown IANA timezone"):
        TradingCalendar(
            "B3", "Mars/Olympus", "v1", "test", "fixture", (make_session(),)
        )


def test_rejects_duplicate_session_ids():
    session = make_session()
    with pytest.raises(ValueError, match="unique"):
        TradingCalendar(
            "B3", "America/Sao_Paulo", "v1", "test", "fixture",
            (session, session)
        )


def test_round_trip_json_preserves_calendar():
    calendar = make_calendar()
    decoded = TradingCalendar.from_dict(json.loads(calendar.to_json()))
    assert decoded == calendar
    assert decoded.to_json() == calendar.to_json()


def test_classify_requires_aware_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_calendar().classify(datetime(2026, 12, 10, 13))


def test_calendar_sessions_must_not_overlap():
    first = make_session()
    second = CalendarSession(
        "S2", date(2026, 12, 11), dt(21), dt(23),
        (TradingSegment("C", SegmentType.CONTINUOUS, dt(21), dt(23)),)
    )
    with pytest.raises(ValueError, match="sessions must not overlap"):
        TradingCalendar(
            "B3", "America/Sao_Paulo", "v1", "test", "fixture",
            (first, second)
        )



def test_classification_is_invariant_to_equivalent_timezone_representation():
    calendar = make_calendar()
    utc_instant = dt(13)
    sao_paulo_instant = utc_instant.astimezone(ZoneInfo("America/Sao_Paulo"))
    assert calendar.classify(utc_instant) == calendar.classify(sao_paulo_instant)


def test_local_exchange_wall_clock_maps_to_expected_utc_instant():
    calendar = make_calendar()
    local_open = datetime(
        2026, 12, 10, 10, 0,
        tzinfo=ZoneInfo("America/Sao_Paulo"),
    )
    match = calendar.classify(local_open)
    assert match.status is CalendarStatus.CONTINUOUS
    assert match.segment_id == "CONT-1"


def test_timezone_name_is_metadata_for_exchange_local_interpretation():
    calendar = make_calendar()
    instant = dt(13)
    local = instant.astimezone(ZoneInfo(calendar.timezone_name))
    assert local.date() == date(2026, 12, 10)
    assert calendar.classify(local).status is CalendarStatus.CONTINUOUS



def test_declared_non_trading_date_returns_source_reason():
    calendar = TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTHETIC-HOLIDAY-V1",
        source="synthetic test fixture",
        source_reference="tests/test_market_calendar.py",
        sessions=(make_session(),),
        non_trading_days=(
            NonTradingDay(
                date(2026, 12, 11),
                "Officially declared no trading session",
                "B3 circular test reference",
            ),
        ),
    )
    instant = datetime(2026, 12, 11, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    match = calendar.classify(instant)
    assert match.status is CalendarStatus.OUTSIDE_SESSION
    assert match.non_trading_reason == "Officially declared no trading session"


def test_non_trading_date_is_not_allowed_to_overlap_session_date():
    with pytest.raises(ValueError, match="both a session and a non-trading"):
        TradingCalendar(
            market="B3_DERIVATIVES",
            timezone_name="America/Sao_Paulo",
            calendar_version="SYNTHETIC-CONFLICT-V1",
            source="synthetic test fixture",
            source_reference="tests/test_market_calendar.py",
            sessions=(make_session(),),
            non_trading_days=(
                NonTradingDay(
                    date(2026, 12, 10),
                    "Conflicting no-session declaration",
                    "fixture",
                ),
            ),
        )


def test_non_trading_dates_round_trip_through_json():
    calendar = TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTHETIC-HOLIDAY-V1",
        source="synthetic test fixture",
        source_reference="tests/test_market_calendar.py",
        sessions=(make_session(),),
        non_trading_days=(
            NonTradingDay(
                date(2026, 12, 11),
                "Holiday",
                "B3 circular fixture",
            ),
        ),
    )
    decoded = TradingCalendar.from_dict(json.loads(calendar.to_json()))
    assert decoded == calendar
    assert decoded.to_json() == calendar.to_json()


def test_non_trading_days_must_be_chronological():
    with pytest.raises(ValueError, match="chronological"):
        TradingCalendar(
            market="B3_DERIVATIVES",
            timezone_name="America/Sao_Paulo",
            calendar_version="SYNTHETIC-HOLIDAY-V1",
            source="synthetic test fixture",
            source_reference="tests/test_market_calendar.py",
            sessions=(make_session(),),
            non_trading_days=(
                NonTradingDay(date(2026, 12, 12), "Later", "fixture"),
                NonTradingDay(date(2026, 12, 11), "Earlier", "fixture"),
            ),
        )



def test_special_session_requires_schedule_and_source_provenance():
    with pytest.raises(ValueError, match="SPECIAL sessions require"):
        CalendarSession(
            session_id="SPECIAL-2026-02-18",
            session_date=date(2026, 2, 18),
            open_timestamp=dt(12),
            close_timestamp=dt(22),
            segments=(
                TradingSegment("CONT", SegmentType.CONTINUOUS, dt(13), dt(22)),
            ),
            session_kind=SessionKind.SPECIAL,
        )


def test_special_session_round_trip_preserves_provenance():
    from qmsi.market_calendar import SessionKind

    special = CalendarSession(
        session_id="SPECIAL-2026-02-18",
        session_date=date(2026, 2, 18),
        open_timestamp=datetime(2026, 2, 18, 12, 55, tzinfo=timezone.utc),
        close_timestamp=datetime(2026, 2, 18, 22, 0, tzinfo=timezone.utc),
        segments=(
            TradingSegment(
                "CONT",
                SegmentType.CONTINUOUS,
                datetime(2026, 2, 18, 13, 0, tzinfo=timezone.utc),
                datetime(2026, 2, 18, 22, 0, tzinfo=timezone.utc),
            ),
        ),
        session_kind=SessionKind.SPECIAL,
        schedule_id="B3-DERIVATIVES-GRID-2026-02",
        source_reference="B3 Circular 003/2026-VNC, Annex 2",
    )
    calendar = TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SPECIAL-SESSION-TEST-V1",
        source="B3",
        source_reference="B3 Circular 003/2026-VNC",
        sessions=(special,),
    )
    restored = TradingCalendar.from_dict(json.loads(calendar.to_json()))
    assert restored.sessions[0].session_kind is SessionKind.SPECIAL
    assert restored.sessions[0].schedule_id == "B3-DERIVATIVES-GRID-2026-02"
    assert restored.sessions[0].source_reference == "B3 Circular 003/2026-VNC, Annex 2"


def test_legacy_calendar_payload_without_session_metadata_defaults_regular():
    calendar = make_calendar()
    payload = json.loads(calendar.to_json())
    for session in payload["sessions"]:
        session.pop("session_kind")
        session.pop("schedule_id")
        session.pop("source_reference")
    restored = TradingCalendar.from_dict(payload)
    session = restored.sessions[0]
    assert session.session_kind is SessionKind.REGULAR
    assert session.schedule_id is None
    assert session.source_reference is None

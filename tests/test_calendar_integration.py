from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_p import calculate_scoped_price_features
from qmsi.channels.windows import (
    WindowUnavailableError,
    select_clock_time_window,
    select_trade_count_window,
)
from qmsi.market_calendar import (
    CalendarSession,
    CalendarStatus,
    SegmentType,
    TradingCalendar,
    TradingSegment,
)
from qmsi.session import scope_tick_events_with_calendar
from qmsi.tick_contract import TickEvent


BASE = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)


def at(minutes):
    return BASE + timedelta(minutes=minutes)


def make_calendar():
    session = CalendarSession(
        session_id="S1",
        session_date=date(2026, 12, 12),
        open_timestamp=at(0),
        close_timestamp=at(540),
        segments=(
            TradingSegment("OPEN-AUCTION", SegmentType.AUCTION, at(0), at(60)),
            TradingSegment("CONT-1", SegmentType.CONTINUOUS, at(60), at(180)),
            TradingSegment("BREAK-1", SegmentType.BREAK, at(180), at(195)),
            TradingSegment("CONT-2", SegmentType.CONTINUOUS, at(195), at(535)),
            TradingSegment("CLOSE-AUCTION", SegmentType.AUCTION, at(535), at(540)),
        ),
    )
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTHETIC-INTEGRATION-V1",
        source="synthetic test",
        source_reference="tests/test_calendar_integration.py",
        sessions=(session,),
    )


def event(minute, price, sequence):
    return TickEvent(
        event_timestamp=at(minute),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal(str(price)),
        quantity=Decimal("1"),
        source_id="synthetic-calendar-integration",
        sequence_number=sequence,
    )


def test_calendar_scoping_preserves_events_and_tags_all_segment_types():
    raw = (
        event(30, 100, 1),
        event(90, 101, 2),
        event(185, 102, 3),
        event(200, 103, 4),
        event(536, 104, 5),
        event(550, 105, 6),
    )
    scoped = scope_tick_events_with_calendar(raw, make_calendar())
    assert tuple(item.event for item in scoped) == raw
    assert [item.segment_status for item in scoped] == [
        CalendarStatus.AUCTION,
        CalendarStatus.CONTINUOUS,
        CalendarStatus.BREAK,
        CalendarStatus.CONTINUOUS,
        CalendarStatus.AUCTION,
        CalendarStatus.OUTSIDE_SESSION,
    ]


def test_trade_count_window_cannot_cross_auction_into_continuous_segment():
    scoped = scope_tick_events_with_calendar(
        (event(30, 100, 1), event(70, 101, 2), event(80, 102, 3)),
        make_calendar(),
    )
    with pytest.raises(WindowUnavailableError, match="warm-up"):
        select_trade_count_window(scoped, window_size=3)
    result = select_trade_count_window(scoped, window_size=2)
    assert {item.segment_id for item in result.events} == {"CONT-1"}


def test_clock_window_warmup_uses_continuous_segment_open_not_session_open():
    scoped = scope_tick_events_with_calendar(
        (event(61, 100, 1), event(70, 101, 2)),
        make_calendar(),
    )
    with pytest.raises(WindowUnavailableError, match="segment warm-up"):
        select_clock_time_window(
            scoped, duration=timedelta(minutes=11), min_events=2
        )


def test_windows_cannot_bridge_intraday_break_between_continuous_segments():
    scoped = scope_tick_events_with_calendar(
        (
            event(175, 100, 1),
            event(179, 101, 2),
            event(185, 102, 3),
            event(196, 103, 4),
            event(200, 104, 5),
        ),
        make_calendar(),
    )
    with pytest.raises(WindowUnavailableError, match="warm-up"):
        select_trade_count_window(scoped, window_size=3)
    result = select_trade_count_window(scoped, window_size=2)
    assert {item.segment_id for item in result.events} == {"CONT-2"}


def test_non_continuous_latest_event_is_rejected_by_price_window():
    scoped = scope_tick_events_with_calendar(
        (event(536, 100, 1),),
        make_calendar(),
    )
    with pytest.raises(ValueError, match="not in a CONTINUOUS"):
        select_trade_count_window(scoped, window_size=2)


def test_outside_session_event_is_not_eligible_for_price_window():
    scoped = scope_tick_events_with_calendar(
        (event(550, 100, 1),),
        make_calendar(),
    )
    with pytest.raises(ValueError, match="complete versioned session scope"):
        select_trade_count_window(scoped, window_size=2)


def test_strict_price_features_reject_auction_events_even_if_called_directly():
    scoped = scope_tick_events_with_calendar(
        (event(30, 100, 1), event(31, 101, 2)),
        make_calendar(),
    )
    with pytest.raises(ValueError, match="CONTINUOUS segment"):
        calculate_scoped_price_features(scoped, window_size=2)

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_p import calculate_scoped_price_features
from qmsi.market_calendar import CalendarSession, SegmentType, TradingCalendar, TradingSegment
from qmsi.session import scope_tick_events_with_calendar
from qmsi.tick_contract import TickEvent


def event(second, price, sequence=None):
    return TickEvent(
        event_timestamp=datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
        + timedelta(seconds=second),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal(str(price)),
        quantity=Decimal("1"),
        source_id="synthetic",
        sequence_number=sequence,
    )


def calendar():
    opened = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    closed = datetime(2026, 12, 12, 22, 0, tzinfo=timezone.utc)
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="UTC",
        calendar_version="test-calendar-v1",
        source="synthetic test",
        source_reference="tests/test_scoped_channel_p.py",
        sessions=(
            CalendarSession(
                session_id="B3-2026-12-12",
                session_date=opened.date(),
                open_timestamp=opened,
                close_timestamp=closed,
                segments=(
                    TradingSegment("CONT-1", SegmentType.CONTINUOUS, opened, closed),
                ),
            ),
        ),
    )


def test_scoped_p_uses_calendar_derived_session_and_version():
    events = [event(0, 100), event(1, 101), event(2, 103)]
    scoped = scope_tick_events_with_calendar(events, calendar())
    result = calculate_scoped_price_features(scoped, window_size=3)
    assert result.session_id == "B3-2026-12-12"
    assert result.event_count == 3
    assert result.directional_efficiency == pytest.approx(1.0)


def test_scoping_preserves_original_event_and_input_order():
    events = [event(2, 102), event(1, 101)]
    scoped = scope_tick_events_with_calendar(events, calendar())
    assert scoped[0].event is events[0]
    assert scoped[1].event is events[1]


def test_event_outside_calendar_is_unassigned_and_strict_p_rejects_it():
    events = [event(-1, 100), event(1, 101)]
    scoped = scope_tick_events_with_calendar(events, calendar())
    assert scoped[0].session_id is None
    with pytest.raises(ValueError, match="unassigned tick event"):
        calculate_scoped_price_features(scoped, window_size=2)


def test_equal_timestamps_without_sequence_are_rejected_by_strict_p():
    instant = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    events = [
        TickEvent(instant, "WIN", "WINZ26", Decimal("100"), Decimal("1"), "synthetic"),
        TickEvent(instant, "WIN", "WINZ26", Decimal("101"), Decimal("1"), "synthetic"),
    ]
    scoped = scope_tick_events_with_calendar(events, calendar())
    with pytest.raises(ValueError, match="ambiguous equal-timestamp ordering"):
        calculate_scoped_price_features(scoped, window_size=2)


def test_equal_timestamps_with_increasing_sequence_are_accepted():
    instant = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    events = [
        TickEvent(instant, "WIN", "WINZ26", Decimal("100"), Decimal("1"), "synthetic",
                  sequence_number=10),
        TickEvent(instant, "WIN", "WINZ26", Decimal("101"), Decimal("1"), "synthetic",
                  sequence_number=11),
    ]
    scoped = scope_tick_events_with_calendar(events, calendar())
    result = calculate_scoped_price_features(scoped, window_size=2)
    assert result.signed_efficiency == pytest.approx(1.0)


def test_scoped_p_rejects_mixed_sessions():
    events = [event(0, 100), event(1, 101)]
    opened = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    boundary = opened + timedelta(seconds=1)
    closed = datetime(2026, 12, 12, 22, 0, tzinfo=timezone.utc)
    cal = TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="UTC",
        calendar_version="v1",
        source="synthetic test",
        source_reference="tests/test_scoped_channel_p.py",
        sessions=(
            CalendarSession(
                "S1", opened.date(), opened, boundary,
                (TradingSegment("CONT-1", SegmentType.CONTINUOUS, opened, boundary),),
            ),
            CalendarSession(
                "S2", opened.date(), boundary, closed,
                (TradingSegment("CONT-2", SegmentType.CONTINUOUS, boundary, closed),),
            ),
        ),
    )
    scoped = scope_tick_events_with_calendar(events, cal)
    with pytest.raises(ValueError, match="mix calendar sessions"):
        calculate_scoped_price_features(scoped, window_size=2)

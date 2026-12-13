from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest

from qmsi.channels.windows import (
    select_clock_time_window,
    select_trade_count_window,
)
from qmsi.market_calendar import CalendarSession, SegmentType, TradingCalendar, TradingSegment
from qmsi.session import scope_tick_events_with_calendar
from qmsi.tick_contract import EventAction, TickEvent


OPEN = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = datetime(2026, 12, 12, 22, 0, tzinfo=timezone.utc)


def event(seconds, price, *, sequence=None, contract="WINZ26"):
    return TickEvent(
        event_timestamp=OPEN + timedelta(seconds=seconds),
        symbol="WIN",
        contract=contract,
        price=Decimal(str(price)),
        quantity=Decimal("1"),
        source_id="synthetic-window-test",
        sequence_number=sequence,
    )


def scoped(events, *, open_time=OPEN, close_time=CLOSE, session="S1"):
    calendar = TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="UTC",
        calendar_version="calendar-v1",
        source="synthetic test",
        source_reference="tests/test_channel_p_windows.py",
        sessions=(
            CalendarSession(
                session_id=session,
                session_date=open_time.date(),
                open_timestamp=open_time,
                close_timestamp=close_time,
                segments=(
                    TradingSegment(
                        "CONTINUOUS-1",
                        SegmentType.CONTINUOUS,
                        open_time,
                        close_time,
                    ),
                ),
            ),
        ),
    )
    return scope_tick_events_with_calendar(events, calendar)


def test_trade_count_selects_last_n_events_and_reports_exposure():
    items = scoped([event(0, 100), event(1, 101), event(3, 102), event(8, 103)])
    result = select_trade_count_window(items, window_size=3)
    assert [item.event.price for item in result.events] == [
        Decimal("101"), Decimal("102"), Decimal("103")
    ]
    assert result.event_count == 3
    assert result.observed_duration_seconds == 7
    assert result.requested_trade_count == 3
    assert result.window_type == "TRADE_COUNT"


def test_trade_count_rejects_incomplete_session_warmup():
    items = scoped([event(0, 100), event(1, 101)])
    with pytest.raises(ValueError, match="warm-up"):
        select_trade_count_window(items, window_size=3)


def test_trade_count_does_not_cross_session_boundary():
    first = scoped([event(0, 100)], session="S0")
    second = scoped([event(10, 101), event(11, 102)], session="S1")
    with pytest.raises(ValueError, match="warm-up"):
        select_trade_count_window(first + second, window_size=3)


def test_clock_time_uses_open_left_closed_right_interval():
    items = scoped([
        event(0, 100),       # exact cutoff: excluded
        event(1, 101),
        event(5, 102),
        event(10, 103),      # decision time
    ])
    result = select_clock_time_window(
        items, duration=timedelta(seconds=10), min_events=3
    )
    assert [item.event.price for item in result.events] == [
        Decimal("101"), Decimal("102"), Decimal("103")
    ]
    assert result.requested_duration_seconds == 10
    assert result.event_count == 3


def test_clock_time_rejects_incomplete_session_warmup():
    items = scoped([event(0, 100), event(5, 101)])
    with pytest.raises(ValueError, match="warm-up"):
        select_clock_time_window(
            items, duration=timedelta(seconds=10), min_events=2
        )


def test_clock_time_rejects_fewer_than_minimum_events():
    items = scoped([event(0, 100), event(5, 101), event(20, 102)])
    with pytest.raises(ValueError, match="fewer than min_events"):
        select_clock_time_window(
            items, duration=timedelta(seconds=10), min_events=3
        )


def test_clock_time_requires_documented_order_for_equal_timestamps():
    items = scoped([
        event(1, 100, sequence=10),
        event(2, 101, sequence=11),
        event(20, 102, sequence=12),
    ])
    result = select_clock_time_window(
        items, duration=timedelta(seconds=20), min_events=3
    )
    assert result.event_count == 3


def test_clock_time_rejects_equal_timestamps_without_sequence():
    items = scoped([
        event(0, 100),
        event(0, 101),
        event(20, 102),
    ])
    with pytest.raises(ValueError, match="ambiguous"):
        select_clock_time_window(
            items, duration=timedelta(seconds=20), min_events=2
        )


@pytest.mark.parametrize("kwargs, error", [
    ({"window_size": 1}, "at least 2"),
    ({"window_size": True}, "integer"),
])
def test_trade_count_rejects_invalid_parameters(kwargs, error):
    items = scoped([event(0, 100), event(1, 101)])
    with pytest.raises((ValueError, TypeError), match=error):
        select_trade_count_window(items, **kwargs)


def test_clock_time_rejects_invalid_parameters():
    items = scoped([event(0, 100), event(20, 101)])
    with pytest.raises(ValueError, match="greater than zero"):
        select_clock_time_window(
            items, duration=timedelta(seconds=0), min_events=2
        )
    with pytest.raises(ValueError, match="at least 2"):
        select_clock_time_window(
            items, duration=timedelta(seconds=20), min_events=1
        )


def test_scoped_events_retain_calendar_boundaries():
    items = scoped([event(0, 100), event(1, 101)])
    assert items[0].session_open_timestamp == OPEN
    assert items[0].session_close_timestamp == CLOSE



def test_price_windows_reject_corrections_and_cancellations():
    cancelled = TickEvent(
        event_timestamp=OPEN + timedelta(seconds=1),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("101"),
        quantity=Decimal("1"),
        source_id="synthetic-window-test",
        event_action=EventAction.CANCEL,
        reference_trade_id="trade-1",
    )
    items = scoped([event(0, 100), cancelled])
    with pytest.raises(ValueError, match="executed TRADE events only"):
        select_trade_count_window(items, window_size=2)


from datetime import timedelta

from qmsi.channels.window_comparison import compare_price_windows
from qmsi.channels.window_evaluation import evaluate_session_windows


def test_paired_comparison_uses_same_decision_event_but_distinct_windows():
    items = scoped([
        event(0, 100),
        event(2, 101),
        event(11, 102),
        event(12, 103),
        event(20, 104),
    ])
    result = compare_price_windows(
        items,
        trade_count=2,
        clock_duration=timedelta(seconds=10),
        min_clock_events=2,
    )

    assert result.decision_timestamp == items[-1].event.event_timestamp
    assert result.session_id == "S1"
    assert result.trade_count.available
    assert result.clock_time.available
    assert result.trade_count.features.end_timestamp == result.decision_timestamp
    assert result.clock_time.features.end_timestamp == result.decision_timestamp
    assert result.trade_count.selection.start_timestamp != (
        result.clock_time.selection.start_timestamp
    )
    assert result.trade_count.selection.event_count == 2
    assert result.clock_time.selection.event_count == 3


def test_paired_comparison_records_unavailable_variant_without_shortening():
    items = scoped([
        event(0, 100),
        event(2, 101),
        event(20, 102),
    ])
    result = compare_price_windows(
        items,
        trade_count=3,
        clock_duration=timedelta(seconds=10),
        min_clock_events=3,
    )

    assert result.trade_count.available
    assert not result.clock_time.available
    assert result.clock_time.selection is None
    assert result.clock_time.features is None
    assert "fewer than min_events" in result.clock_time.unavailable_reason


def test_paired_comparison_does_not_borrow_events_from_previous_session():
    unscoped_items = scoped([event(0, 100), event(2, 101)])
    outside_calendar = event(40_000, 102)
    latest_time = outside_calendar.event_timestamp
    second_session = scoped(
        [outside_calendar],
        open_time=latest_time - timedelta(seconds=1),
        close_time=latest_time + timedelta(hours=1),
        session="S2",
    )
    # The latest event belongs to a new session with only one observed trade.
    # Neither variant may borrow events from the previous session.
    result = compare_price_windows(
        unscoped_items + second_session,
        trade_count=2,
        clock_duration=timedelta(seconds=1),
        min_clock_events=2,
    )
    assert result.session_id == "S2"
    assert not result.trade_count.available
    assert not result.clock_time.available
    assert "warm-up" in result.trade_count.unavailable_reason


def test_paired_comparison_propagates_structurally_invalid_event_order():
    items = scoped([event(0, 100), event(2, 101), event(5, 102)])
    with pytest.raises(ValueError, match="ordered by event_timestamp"):
        compare_price_windows(
            tuple(reversed(items)),
            trade_count=2,
            clock_duration=timedelta(seconds=2),
            min_clock_events=2,
        )



def test_session_evaluation_reports_coverage_and_rejection_reasons():
    items = scoped([
        event(0, 100),
        event(2, 101),
        event(11, 102),
        event(12, 103),
        event(20, 104),
        event(21, 105),
        event(30, 106),
    ])
    comparisons = [
        compare_price_windows(
            items[:index],
            trade_count=2,
            clock_duration=timedelta(seconds=10),
            min_clock_events=4,
        )
        for index in (5, 6, 7)
    ]
    summary = evaluate_session_windows(comparisons)

    assert summary.decision_count == 3
    assert summary.trade_count.available_count == 3
    assert summary.trade_count.coverage == 1.0
    assert summary.clock_time.available_count == 0
    assert summary.clock_time.coverage == 0.0
    assert summary.clock_time.unavailable_reasons == (
        ("clock-time window has fewer than min_events", 3),
    )


def test_session_evaluation_rejects_non_increasing_decision_timestamps():
    items = scoped([event(0, 100), event(2, 101), event(11, 102), event(20, 103)])
    row = compare_price_windows(
        items,
        trade_count=2,
        clock_duration=timedelta(seconds=10),
        min_clock_events=2,
    )
    with pytest.raises(ValueError, match="strictly increasing"):
        evaluate_session_windows((row, row))


def test_session_evaluation_rejects_mixed_sessions():
    first = scoped([event(0, 100), event(2, 101)], session="S1")
    latest_time = event(20, 102).event_timestamp
    second = scoped(
        [event(20, 102)],
        open_time=latest_time - timedelta(seconds=1),
        close_time=latest_time + timedelta(hours=1),
        session="S2",
    )
    row1 = compare_price_windows(
        first,
        trade_count=2,
        clock_duration=timedelta(seconds=1),
        min_clock_events=2,
    )
    row2 = compare_price_windows(
        second,
        trade_count=2,
        clock_duration=timedelta(seconds=1),
        min_clock_events=2,
    )
    with pytest.raises(ValueError, match="cannot mix sessions"):
        evaluate_session_windows((row1, row2))



def test_session_evaluation_summarizes_available_feature_distributions():
    items = scoped([
        event(0, 100),
        event(2, 101),
        event(11, 102),
        event(12, 103),
        event(20, 104),
        event(21, 105),
        event(30, 106),
    ])
    comparisons = [
        compare_price_windows(
            items[:index],
            trade_count=2,
            clock_duration=timedelta(seconds=10),
            min_clock_events=2,
        )
        for index in (5, 6, 7)
    ]
    summary = evaluate_session_windows(comparisons)
    clock_count = next(
        item for item in summary.clock_time.distributions
        if item.field == "event_count"
    )
    clock_duration = next(
        item for item in summary.clock_time.distributions
        if item.field == "observed_duration_seconds"
    )

    assert summary.clock_time.coverage == 1.0
    assert clock_count.count == 3
    assert clock_count.mean == pytest.approx(8 / 3)
    assert clock_duration.mean == pytest.approx(9.0)

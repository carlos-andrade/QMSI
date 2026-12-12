from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest

from qmsi.channels.windows import (
    select_clock_time_window,
    select_trade_count_window,
)
from qmsi.session import scope_tick_events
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
    calendar = pd.DataFrame({
        "session_id": [session],
        "open_timestamp": [open_time],
        "close_timestamp": [close_time],
        "calendar_version": ["calendar-v1"],
    })
    return scope_tick_events(events, calendar)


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

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_v import calculate_scoped_volume_features
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, TickEvent


OPEN = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = OPEN + timedelta(hours=9)


def scoped_event(seconds, price, quantity, *, sequence=None, session="S1",
                 contract="WINZ26", status=CalendarStatus.CONTINUOUS,\n                 source="synthetic-volume-test"):
    event = TickEvent(
        event_timestamp=OPEN + timedelta(seconds=seconds),
        symbol="WIN",
        contract=contract,
        price=Decimal(str(price)),
        quantity=Decimal(str(quantity)),
        source_id=source,
        sequence_number=sequence,
        aggressor_side=AggressorSide.UNKNOWN,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id=session,
        calendar_version="calendar-v1",
        session_open_timestamp=OPEN,
        session_close_timestamp=CLOSE,
        segment_id="continuous-1",
        segment_status=status,
        segment_open_timestamp=OPEN,
        segment_close_timestamp=CLOSE,
    )


def test_volume_reports_count_quantity_and_trade_size_distribution():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(1, 101, 2),
        scoped_event(2, 99, 3),
        scoped_event(3, 102, 4),
    )
    result = calculate_scoped_volume_features(events, window_size=4)

    assert result.trade_count == 4
    assert result.total_quantity == Decimal("10")
    assert result.mean_trade_quantity == Decimal("2.5")
    assert result.median_trade_quantity == Decimal("2.5")
    assert result.max_trade_quantity == Decimal("4")
    assert result.largest_trade_share == Decimal("0.4")
    assert result.quantity_hhi == Decimal("0.3")


def test_volume_is_independent_of_aggressor_classification():
    events = (
        scoped_event(0, 100, 2),
        scoped_event(1, 99, 5),
    )
    result = calculate_scoped_volume_features(events, window_size=2)
    assert result.total_quantity == Decimal("7")
    assert result.trade_count == 2


def test_volume_median_for_odd_number_of_trades():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(1, 101, 9),
        scoped_event(2, 102, 3),
    )
    result = calculate_scoped_volume_features(events, window_size=3)
    assert result.median_trade_quantity == Decimal("3")


def test_equal_trade_sizes_have_minimum_hhi():
    events = (
        scoped_event(0, 100, 5),
        scoped_event(1, 101, 5),
        scoped_event(2, 102, 5),
        scoped_event(3, 103, 5),
    )
    result = calculate_scoped_volume_features(events, window_size=4)
    assert result.quantity_hhi == Decimal("0.25")
    assert result.largest_trade_share == Decimal("0.25")


def test_one_large_trade_has_high_concentration():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(1, 101, 1),
        scoped_event(2, 102, 1),
        scoped_event(3, 103, 97),
    )
    result = calculate_scoped_volume_features(events, window_size=4)
    assert result.quantity_hhi > Decimal("0.9")
    assert result.largest_trade_share == Decimal("0.97")


def test_volume_rejects_non_continuous_segments():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(1, 101, 1, status=CalendarStatus.AUCTION),
    )
    with pytest.raises(ValueError, match="CONTINUOUS"):
        calculate_scoped_volume_features(events, window_size=2)


def test_volume_requires_sequence_for_equal_timestamps():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(0, 101, 2),
    )
    with pytest.raises(ValueError, match="sequence"):
        calculate_scoped_volume_features(events, window_size=2)


def test_volume_rejects_insufficient_window_warmup():
    with pytest.raises(ValueError, match="warm-up"):
        calculate_scoped_volume_features(
            (scoped_event(0, 100, 1),),
            window_size=2,
        )


def test_volume_rejects_window_size_below_two():
    events = (
        scoped_event(0, 100, 1),
        scoped_event(1, 101, 1),
    )
    with pytest.raises(ValueError, match="at least 2"):
        calculate_scoped_volume_features(events, window_size=1)


def test_volume_rejects_mixed_data_sources():
    events = (
        scoped_event(0, 100, 1, source="feed-A"),
        scoped_event(1, 101, 1, source="feed-B"),
    )
    with pytest.raises(ValueError, match="mix data sources"):
        calculate_scoped_volume_features(events, window_size=2)

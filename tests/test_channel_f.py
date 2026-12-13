from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_f import calculate_scoped_flow_features
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, TickEvent


OPEN = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = OPEN + timedelta(hours=9)


def scoped_event(
    seconds,
    price,
    quantity,
    side=AggressorSide.UNKNOWN,
    *,
    method=None,
    sequence=None,
    session="S1",
    contract="WINZ26",
    status=CalendarStatus.CONTINUOUS,
    source="synthetic-flow-test",
):
    event = TickEvent(
        event_timestamp=OPEN + timedelta(seconds=seconds),
        symbol="WIN",
        contract=contract,
        price=Decimal(str(price)),
        quantity=Decimal(str(quantity)),
        source_id=source,
        sequence_number=sequence,
        aggressor_side=side,
        aggressor_method=method,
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


def test_flow_uses_only_source_classified_aggressor_and_reports_unknowns():
    events = (
        scoped_event(0, 100, 2, AggressorSide.BUY, method="SOURCE_FLAG"),
        scoped_event(1, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG"),
        scoped_event(2, 99, 3, AggressorSide.UNKNOWN),
        scoped_event(3, 102, 4, AggressorSide.BUY, method="SOURCE_FLAG"),
    )

    result = calculate_scoped_flow_features(events, window_size=4)

    assert result.event_count == 4
    assert result.buy_trade_count == 2
    assert result.sell_trade_count == 1
    assert result.unknown_trade_count == 1
    assert result.buy_quantity == Decimal("6")
    assert result.sell_quantity == Decimal("1")
    assert result.unknown_quantity == Decimal("3")
    assert result.classified_quantity == Decimal("7")
    assert result.total_quantity == Decimal("10")
    assert result.signed_quantity == Decimal("5")
    assert result.signed_imbalance_classified == pytest.approx(5 / 7)
    assert result.aggressor_coverage == pytest.approx(0.7)
    assert result.unknown_quantity_share == pytest.approx(0.3)
    assert result.aggressor_methods == ("SOURCE_FLAG",)


def test_all_unknown_flow_has_no_classified_imbalance_not_zero_imbalance():
    events = (
        scoped_event(0, 100, 2),
        scoped_event(1, 103, 5),
    )
    result = calculate_scoped_flow_features(events, window_size=2)

    assert result.buy_quantity == Decimal("0")
    assert result.sell_quantity == Decimal("0")
    assert result.unknown_quantity == Decimal("7")
    assert result.signed_quantity == Decimal("0")
    assert result.signed_imbalance_classified is None
    assert result.aggressor_coverage == 0.0
    assert result.unknown_quantity_share == 1.0


def test_fully_classified_buy_flow_has_unit_positive_imbalance():
    events = (
        scoped_event(0, 100, 2, AggressorSide.BUY, method="EXCHANGE_FLAG"),
        scoped_event(1, 99, 3, AggressorSide.BUY, method="EXCHANGE_FLAG"),
    )
    result = calculate_scoped_flow_features(events, window_size=2)

    assert result.signed_quantity == Decimal("5")
    assert result.signed_imbalance_classified == 1.0
    assert result.aggressor_coverage == 1.0


def test_fully_classified_sell_flow_has_unit_negative_imbalance():
    events = (
        scoped_event(0, 100, 2, AggressorSide.SELL, method="EXCHANGE_FLAG"),
        scoped_event(1, 101, 3, AggressorSide.SELL, method="EXCHANGE_FLAG"),
    )
    result = calculate_scoped_flow_features(events, window_size=2)

    assert result.signed_quantity == Decimal("-5")
    assert result.signed_imbalance_classified == -1.0
    assert result.aggressor_coverage == 1.0


def test_flow_rejects_mixed_aggressor_classification_methods():
    events = (
        scoped_event(0, 100, 2, AggressorSide.BUY, method="METHOD_A"),
        scoped_event(1, 100, 3, AggressorSide.SELL, method="METHOD_B"),
    )
    with pytest.raises(ValueError, match="multiple aggressor classification methods"):
        calculate_scoped_flow_features(events, window_size=2)


def test_flow_rejects_non_continuous_market_segments():
    events = (
        scoped_event(0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG"),
        scoped_event(1, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG",
                     status=CalendarStatus.AUCTION),
    )
    with pytest.raises(ValueError, match="CONTINUOUS"):
        calculate_scoped_flow_features(events, window_size=2)


def test_flow_rejects_mixed_sessions():
    events = (
        scoped_event(0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG", session="S1"),
        scoped_event(1, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG", session="S2"),
    )
    with pytest.raises(ValueError, match="warm-up"):
        calculate_scoped_flow_features(events, window_size=2)


def test_flow_rejects_mixed_contracts():
    events = (
        scoped_event(0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG", contract="WINZ26"),
        scoped_event(1, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG", contract="WING27"),
    )
    with pytest.raises(ValueError, match="warm-up"):
        calculate_scoped_flow_features(events, window_size=2)


def test_flow_requires_sequence_for_equal_timestamp_ordering():
    first = scoped_event(0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG")
    second = scoped_event(0, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG")
    with pytest.raises(ValueError, match="sequence"):
        calculate_scoped_flow_features((first, second), window_size=2)


def test_flow_accepts_equal_timestamp_with_increasing_source_sequence():
    first = scoped_event(
        0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG", sequence=10
    )
    second = scoped_event(
        0, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG", sequence=11
    )
    result = calculate_scoped_flow_features((first, second), window_size=2)
    assert result.signed_quantity == Decimal("0")


def test_flow_window_size_must_be_at_least_two():
    events = (
        scoped_event(0, 100, 1, AggressorSide.BUY, method="SOURCE_FLAG"),
        scoped_event(1, 101, 1, AggressorSide.SELL, method="SOURCE_FLAG"),
    )
    with pytest.raises(ValueError, match="at least 2"):
        calculate_scoped_flow_features(events, window_size=1)


def test_flow_rejects_mixed_data_sources():
    events = (
        scoped_event(0, 100, 1, source="feed-A"),
        scoped_event(1, 101, 1, source="feed-B"),
    )
    with pytest.raises(ValueError, match="mix data sources"):
        calculate_scoped_flow_features(events, window_size=2)

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_l import calculate_scoped_location_features
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, EventAction, TickEvent


OPEN = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = OPEN + timedelta(hours=9)


def scoped_event(seconds, price, quantity, *, status=CalendarStatus.CONTINUOUS,
                 session="S1", contract="WINZ26", source="feed-A",
                 segment="continuous-1", sequence=None, action=EventAction.TRADE):
    event = TickEvent(
        event_timestamp=OPEN + timedelta(seconds=seconds),
        symbol="WIN",
        contract=contract,
        price=Decimal(str(price)),
        quantity=Decimal(str(quantity)),
        source_id=source,
        sequence_number=sequence,
        aggressor_side=AggressorSide.UNKNOWN,
        event_action=action,
        reference_trade_id="T1" if action is not EventAction.TRADE else None,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id=session,
        calendar_version="calendar-v1",
        session_open_timestamp=OPEN,
        session_close_timestamp=CLOSE,
        segment_id=segment if status is CalendarStatus.CONTINUOUS else (
            "auction-1" if status is CalendarStatus.AUCTION else None
        ),
        segment_status=status,
        segment_open_timestamp=OPEN if status is CalendarStatus.CONTINUOUS else None,
        segment_close_timestamp=CLOSE if status is CalendarStatus.CONTINUOUS else None,
    )


def test_session_vwap_is_quantity_weighted_and_price_location_is_reported():
    events = (
        scoped_event(1, 100, 2),
        scoped_event(2, 110, 1),
        scoped_event(3, 105, 3),
    )
    result = calculate_scoped_location_features(
        events, session_stream_complete=True
    )

    assert result.continuous_trade_count == 3
    assert result.cumulative_quantity == Decimal("6")
    assert result.price_quantity_sum == Decimal("625")
    assert result.vwap == Decimal("625") / Decimal("6")
    assert result.last_price == Decimal("105")
    assert abs(result.distance_from_vwap - (Decimal("5") / Decimal("6"))) < Decimal("1e-24")
    assert result.location == "ABOVE"


def test_auction_events_are_excluded_but_vwap_carries_across_continuous_segments():
    events = (
        scoped_event(1, 100, 2, segment="continuous-morning"),
        scoped_event(2, 999, 100, status=CalendarStatus.AUCTION),
        scoped_event(3, 110, 2, segment="continuous-afternoon"),
    )
    result = calculate_scoped_location_features(
        events, session_stream_complete=True
    )

    assert result.continuous_trade_count == 2
    assert result.excluded_auction_event_count == 1
    assert result.cumulative_quantity == Decimal("4")
    assert result.vwap == Decimal("105")


def test_vwap_equal_to_last_price_reports_at_location():
    events = (
        scoped_event(1, 100, 2),
        scoped_event(2, 100, 5),
    )
    result = calculate_scoped_location_features(
        events, session_stream_complete=True
    )
    assert result.vwap == Decimal("100")
    assert result.distance_from_vwap == Decimal("0")
    assert result.relative_distance_ratio == Decimal("0")
    assert result.location == "AT"


def test_vwap_below_last_price_reports_below():
    events = (
        scoped_event(1, 110, 1),
        scoped_event(2, 100, 1),
    )
    result = calculate_scoped_location_features(
        events, session_stream_complete=True
    )
    assert result.vwap == Decimal("105")
    assert result.location == "BELOW"
    assert result.relative_distance_ratio == Decimal("-5") / Decimal("105")


def test_incomplete_from_open_stream_is_rejected():
    events = (scoped_event(1, 100, 1),)
    with pytest.raises(ValueError, match="complete-from-open"):
        calculate_scoped_location_features(
            events, session_stream_complete=False
        )


def test_latest_auction_event_is_rejected():
    events = (
        scoped_event(1, 100, 1),
        scoped_event(2, 101, 1, status=CalendarStatus.AUCTION),
    )
    with pytest.raises(ValueError, match="latest event"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_mixed_contracts_are_rejected():
    events = (
        scoped_event(1, 100, 1, contract="WINZ26"),
        scoped_event(2, 101, 1, contract="WING27"),
    )
    with pytest.raises(ValueError, match="cannot mix"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_mixed_sources_are_rejected():
    events = (
        scoped_event(1, 100, 1, source="feed-A"),
        scoped_event(2, 101, 1, source="feed-B"),
    )
    with pytest.raises(ValueError, match="cannot mix"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_equal_timestamps_require_increasing_sequence_numbers():
    events = (
        scoped_event(1, 100, 1),
        scoped_event(1, 101, 1),
    )
    with pytest.raises(ValueError, match="sequence"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_equal_timestamps_accept_increasing_sequence_numbers():
    events = (
        scoped_event(1, 100, 1, sequence=10),
        scoped_event(1, 101, 1, sequence=11),
    )
    result = calculate_scoped_location_features(
        events, session_stream_complete=True
    )
    assert result.continuous_trade_count == 2


def test_corrections_and_cancellations_are_rejected():
    events = (
        scoped_event(1, 100, 1),
        scoped_event(2, 101, 1, action=EventAction.CANCEL),
    )
    with pytest.raises(ValueError, match="corrections/cancellations"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_non_continuous_unclassified_status_is_rejected():
    events = (
        scoped_event(1, 100, 1),
        scoped_event(2, 101, 1, status=CalendarStatus.OTHER),
    )
    with pytest.raises(ValueError, match="CONTINUOUS"):
        calculate_scoped_location_features(
            events, session_stream_complete=True
        )


def test_empty_stream_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        calculate_scoped_location_features(
            (), session_stream_complete=True
        )

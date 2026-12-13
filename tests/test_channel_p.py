import pytest
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from qmsi.channels.channel_p import calculate_price_features
from qmsi.tick_contract import EventAction, TickEvent


def make_event(second, price, *, contract="WINZ26", sequence=None, timestamp=None,\n               source="synthetic-test", action=EventAction.TRADE):
    instant = timestamp or (datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
                            + timedelta(seconds=second))
    return TickEvent(
        event_timestamp=instant,
        symbol="WIN",
        contract=contract,
        price=Decimal(str(price)),
        quantity=Decimal("1"),
        source_id=source,
        sequence_number=sequence,
        event_action=action,
        reference_trade_id="T1" if action is not EventAction.TRADE else None,
    )


def test_price_channel_calculates_directional_path_features():
    events = [make_event(0, 100), make_event(1, 102), make_event(2, 101),
              make_event(3, 104)]
    result = calculate_price_features(events, session_id="2026-12-12", window_size=4)
    assert result.net_displacement == Decimal("4")
    assert result.path_length == Decimal("6")
    assert result.signed_efficiency == pytest.approx(2 / 3)
    assert result.directional_efficiency == pytest.approx(2 / 3)
    assert result.log_return == pytest.approx(__import__("math").log(1.04))
    assert result.zero_change_count == 0


def test_price_channel_efficiency_is_negative_for_downward_path():
    events = [make_event(0, 104), make_event(1, 102), make_event(2, 100)]
    result = calculate_price_features(events, session_id="S1", window_size=3)
    assert result.signed_efficiency == pytest.approx(-1.0)
    assert result.directional_efficiency == pytest.approx(1.0)


def test_price_channel_handles_repeated_prices_without_fake_movement():
    events = [make_event(0, 100), make_event(1, 100), make_event(2, 100)]
    result = calculate_price_features(events, session_id="S1", window_size=3)
    assert result.path_length == Decimal("0")
    assert result.net_displacement == Decimal("0")
    assert result.directional_efficiency == 0.0
    assert result.zero_change_count == 2


def test_window_uses_only_last_n_events():
    events = [make_event(0, 90), make_event(1, 100), make_event(2, 101)]
    result = calculate_price_features(events, session_id="S1", window_size=2)
    assert result.first_price == Decimal("100")
    assert result.last_price == Decimal("101")


def test_rejects_mixed_contracts():
    events = [make_event(0, 100), make_event(1, 101, contract="WINZ27")]
    with pytest.raises(ValueError, match="mix symbols or contracts"):
        calculate_price_features(events, session_id="S1", window_size=2)


def test_rejects_out_of_order_timestamps():
    events = [make_event(2, 101), make_event(1, 100)]
    with pytest.raises(ValueError, match="ordered"):
        calculate_price_features(events, session_id="S1", window_size=2)


def test_equal_timestamps_require_increasing_sequence_when_both_available():
    instant = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
    events = [make_event(0, 100, sequence=5, timestamp=instant),
              make_event(0, 101, sequence=4, timestamp=instant)]
    with pytest.raises(ValueError, match="sequence_number must increase"):
        calculate_price_features(events, session_id="S1", window_size=2)


def test_equal_timestamps_without_sequence_are_flagged_not_reordered():
    instant = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
    events = [make_event(0, 100, timestamp=instant),
              make_event(0, 101, timestamp=instant)]
    result = calculate_price_features(events, session_id="S1", window_size=2)
    assert result.timestamp_ties_without_sequence == 1


@pytest.mark.parametrize("kwargs", [
    {"session_id": "", "window_size": 2},
    {"session_id": "S1", "window_size": 1},
])
def test_rejects_invalid_session_or_window(kwargs):
    events = [make_event(0, 100), make_event(1, 101)]
    with pytest.raises(ValueError):
        calculate_price_features(events, **kwargs)


def test_rejects_insufficient_events():
    with pytest.raises(ValueError, match="not enough events"):
        calculate_price_features([make_event(0, 100)],
                                 session_id="S1", window_size=2)


def test_price_channel_rejects_mixed_data_sources():
    events = [
        make_event(0, 100, source="feed-A"),
        make_event(1, 101, source="feed-B"),
    ]
    with pytest.raises(ValueError, match="mix data sources"):
        calculate_price_features(events, session_id="S1", window_size=2)


def test_price_channel_rejects_corrections_until_reconciliation():
    events = [
        make_event(0, 100),
        make_event(1, 101, action=EventAction.CANCEL),
    ]
    with pytest.raises(ValueError, match="TRADE events only"):
        calculate_price_features(events, session_id="S1", window_size=2)

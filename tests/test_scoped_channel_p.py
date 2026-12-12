from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest

from qmsi.channels.channel_p import calculate_scoped_price_features
from qmsi.session import scope_tick_events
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
    return pd.DataFrame({
        "session_id": ["B3-2026-12-12"],
        "open_timestamp": pd.to_datetime(["2026-12-12T13:00:00Z"]),
        "close_timestamp": pd.to_datetime(["2026-12-12T22:00:00Z"]),
        "calendar_version": ["test-calendar-v1"],
    })


def test_scoped_p_uses_calendar_derived_session_and_version():
    events = [event(0, 100), event(1, 101), event(2, 103)]
    scoped = scope_tick_events(events, calendar())
    result = calculate_scoped_price_features(scoped, window_size=3)
    assert result.session_id == "B3-2026-12-12"
    assert result.event_count == 3
    assert result.directional_efficiency == pytest.approx(1.0)


def test_scoping_preserves_original_event_and_input_order():
    events = [event(2, 102), event(1, 101)]
    scoped = scope_tick_events(events, calendar())
    assert scoped[0].event is events[0]
    assert scoped[1].event is events[1]


def test_event_outside_calendar_is_unassigned_and_strict_p_rejects_it():
    events = [event(-1, 100), event(1, 101)]
    scoped = scope_tick_events(events, calendar())
    assert scoped[0].session_id is None
    with pytest.raises(ValueError, match="unassigned tick event"):
        calculate_scoped_price_features(scoped, window_size=2)


def test_equal_timestamps_without_sequence_are_rejected_by_strict_p():
    instant = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    events = [
        TickEvent(instant, "WIN", "WINZ26", Decimal("100"), Decimal("1"), "synthetic"),
        TickEvent(instant, "WIN", "WINZ26", Decimal("101"), Decimal("1"), "synthetic"),
    ]
    scoped = scope_tick_events(events, calendar())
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
    scoped = scope_tick_events(events, calendar())
    result = calculate_scoped_price_features(scoped, window_size=2)
    assert result.signed_efficiency == pytest.approx(1.0)


def test_scoped_p_rejects_mixed_sessions():
    events = [event(0, 100), event(1, 101)]
    cal = pd.DataFrame({
        "session_id": ["S1", "S2"],
        "open_timestamp": pd.to_datetime(["2026-12-12T13:00:00Z", "2026-12-12T13:00:01Z"]),
        "close_timestamp": pd.to_datetime(["2026-12-12T13:00:01Z", "2026-12-12T22:00:00Z"]),
        "calendar_version": ["v1", "v1"],
    })
    scoped = scope_tick_events(events, cal)
    with pytest.raises(ValueError, match="mix calendar sessions"):
        calculate_scoped_price_features(scoped, window_size=2)

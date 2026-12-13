from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import math

import pytest

from qmsi.channels.channel_r import calculate_scoped_risk_features
from qmsi.channels.windows import WindowUnavailableError
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, EventAction, TickEvent


OPEN = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = OPEN + timedelta(hours=9)


def scoped_event(seconds, price, *, source="feed-A", sequence=None,
                 status=CalendarStatus.CONTINUOUS, action=EventAction.TRADE):
    event = TickEvent(
        event_timestamp=OPEN + timedelta(seconds=seconds),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal(str(price)),
        quantity=Decimal("1"),
        source_id=source,
        sequence_number=sequence,
        aggressor_side=AggressorSide.UNKNOWN,
        event_action=action,
        reference_trade_id="T1" if action is not EventAction.TRADE else None,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id="S1",
        calendar_version="calendar-v1",
        session_open_timestamp=OPEN,
        session_close_timestamp=CLOSE,
        segment_id="continuous-1" if status is CalendarStatus.CONTINUOUS else None,
        segment_status=status,
        segment_open_timestamp=OPEN if status is CalendarStatus.CONTINUOUS else None,
        segment_close_timestamp=CLOSE if status is CalendarStatus.CONTINUOUS else None,
    )


def calculate(events, duration=timedelta(seconds=10)):
    return calculate_scoped_risk_features(events, duration=duration, min_events=2)


def test_downside_and_upside_semivariances_use_all_returns_as_denominator():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100),
        scoped_event(15, 90),
        scoped_event(20, 99),
    )
    result = calculate(events)
    r1 = math.log(90 / 100)
    r2 = math.log(99 / 90)
    assert result.event_count == 3
    assert result.log_return_count == 2
    assert result.downside_semivariance == pytest.approx(r1**2 / 2)
    assert result.upside_semivariance == pytest.approx(r2**2 / 2)
    assert result.downside_share == pytest.approx(r1**2 / (r1**2 + r2**2))


def test_maximum_drawdown_uses_running_peak_and_is_not_signed_return():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100),
        scoped_event(15, 120),
        scoped_event(20, 90),
    )
    result = calculate(events)
    assert result.maximum_drawdown == pytest.approx(0.25)


def test_monotonic_increase_has_zero_drawdown_and_no_downside_semivariance():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100),
        scoped_event(15, 110),
        scoped_event(20, 121),
    )
    result = calculate(events)
    assert result.maximum_drawdown == 0
    assert result.downside_semivariance == 0
    assert result.downside_share == 0


def test_flat_path_reports_undefined_downside_share_not_zero():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100),
        scoped_event(15, 100),
        scoped_event(20, 100),
    )
    result = calculate(events)
    assert result.downside_semivariance == 0
    assert result.upside_semivariance == 0
    assert result.downside_share is None
    assert result.maximum_drawdown == 0


def test_clock_window_excludes_left_boundary_and_includes_latest_event():
    events = (
        scoped_event(0, 100),
        scoped_event(10, 200),
        scoped_event(11, 100),
        scoped_event(20, 110),
    )
    result = calculate(events)
    assert result.event_count == 2
    assert result.start_timestamp == OPEN + timedelta(seconds=11)
    assert result.end_timestamp == OPEN + timedelta(seconds=20)


def test_incomplete_clock_window_is_rejected():
    events = (
        scoped_event(0, 100),
        scoped_event(5, 101),
        scoped_event(9, 102),
    )
    with pytest.raises(WindowUnavailableError, match="warm-up"):
        calculate(events)


def test_insufficient_event_count_is_rejected():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 101),
        scoped_event(20, 102),
    )
    with pytest.raises(WindowUnavailableError, match="fewer than"):
        calculate_scoped_risk_features(
            events, duration=timedelta(seconds=10), min_events=3
        )


def test_latest_auction_event_is_rejected():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 101),
        scoped_event(20, 102, status=CalendarStatus.AUCTION),
    )
    with pytest.raises(ValueError, match="CONTINUOUS"):
        calculate(events)


def test_corrections_and_cancellations_are_rejected():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 101),
        scoped_event(20, 102, action=EventAction.CANCEL),
    )
    with pytest.raises(ValueError, match="corrections/cancellations"):
        calculate(events)


def test_equal_timestamps_require_increasing_sequence_numbers():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 101),
        scoped_event(11, 102),
        scoped_event(20, 103),
    )
    with pytest.raises(ValueError, match="sequence"):
        calculate(events)


def test_equal_timestamps_accept_increasing_sequence_numbers():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100, sequence=10),
        scoped_event(11, 101, sequence=11),
        scoped_event(20, 102),
    )
    result = calculate(events)
    assert result.event_count == 3


def test_mixed_sources_inside_selected_window_are_rejected():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 101, source="feed-A"),
        scoped_event(15, 102, source="feed-B"),
        scoped_event(20, 103, source="feed-A"),
    )
    with pytest.raises(ValueError, match="cannot mix data sources"):
        calculate(events)


def test_maximum_absolute_log_return_reports_largest_single_move():
    events = (
        scoped_event(0, 100),
        scoped_event(11, 100),
        scoped_event(15, 120),
        scoped_event(20, 108),
    )
    result = calculate(events)
    assert result.maximum_absolute_log_return == pytest.approx(math.log(1.2))


def test_risk_rejects_events_without_explicit_continuous_segment():
    events = (
        scoped_event(0, 100),
        replace(
            scoped_event(11, 101),
            segment_id=None,
            segment_status=None,
            segment_open_timestamp=None,
            segment_close_timestamp=None,
        ),
        replace(
            scoped_event(20, 102),
            segment_id=None,
            segment_status=None,
            segment_open_timestamp=None,
            segment_close_timestamp=None,
        ),
    )
    with pytest.raises(ValueError, match="CONTINUOUS segment"):
        calculate(events)

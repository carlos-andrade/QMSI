"""Synthetic tests for the QMSI pre-calculation event integrity gate."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, EventAction, TickEvent
from qmsi.validation.event_integrity import validate_scoped_tick_stream


T0 = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
CLOSE = T0 + timedelta(hours=8)


def scoped_event(second, *, trade_id=None, receive=True,
                 status=CalendarStatus.CONTINUOUS, action=EventAction.TRADE,
                 reference_trade_id=None, sequence=None):
    event = TickEvent(
        event_timestamp=T0 + timedelta(seconds=second),
        receive_timestamp=(T0 + timedelta(seconds=second, milliseconds=10)) if receive else None,
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("100"),
        quantity=Decimal("1"),
        source_id="synthetic-feed",
        trade_id=trade_id,
        sequence_number=sequence if sequence is not None else second,
        aggressor_side=AggressorSide.UNKNOWN,
        event_action=action,
        reference_trade_id=reference_trade_id,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id="SYNTHETIC-SESSION",
        calendar_version="synthetic-calendar-v1",
        session_open_timestamp=T0,
        session_close_timestamp=CLOSE,
        segment_id="continuous-1" if status is CalendarStatus.CONTINUOUS else "auction-1",
        segment_status=status,
        segment_open_timestamp=T0,
        segment_close_timestamp=CLOSE,
    )


def test_valid_synthetic_continuous_stream_is_accepted():
    events = (scoped_event(1, trade_id="T1"), scoped_event(2, trade_id="T2"))
    result = validate_scoped_tick_stream(
        events,
        decision_timestamp=T0 + timedelta(seconds=3),
        require_receive_timestamps=True,
        require_single_continuous_segment=True,
    )
    assert result.accepted
    assert result.trade_count == 2
    assert result.receive_time_coverage == 1.0


def test_duplicate_trade_id_is_rejected():
    events = (scoped_event(1, trade_id="T1"), scoped_event(2, trade_id="T1"))
    result = validate_scoped_tick_stream(events)
    assert not result.accepted
    assert result.duplicate_trade_ids == ("T1",)
    assert any(issue.code == "DUPLICATE_TRADE_ID" for issue in result.issues)


def test_missing_trade_ids_are_counted_but_not_assumed_duplicate():
    result = validate_scoped_tick_stream((scoped_event(1), scoped_event(2)))
    assert result.accepted
    assert result.missing_trade_id_count == 2


def test_correction_and_cancellation_require_reconciliation():
    events = (
        scoped_event(1, trade_id="T1"),
        scoped_event(2, action=EventAction.CANCEL, reference_trade_id="T1"),
    )
    result = validate_scoped_tick_stream(events)
    assert not result.accepted
    assert result.cancellation_count == 1
    assert any(issue.code == "UNRECONCILED_CANCELLATION" for issue in result.issues)


def test_receive_timestamp_missing_fails_only_when_policy_requires_it():
    events = (scoped_event(1, receive=False), scoped_event(2))
    permissive = validate_scoped_tick_stream(events)
    strict = validate_scoped_tick_stream(events, require_receive_timestamps=True)
    assert permissive.accepted
    assert not strict.accepted
    assert strict.receive_timestamp_count == 1


def test_event_or_receive_after_decision_is_rejected():
    events = (scoped_event(1), scoped_event(2))
    result = validate_scoped_tick_stream(
        events, decision_timestamp=T0 + timedelta(seconds=2)
    )
    assert not result.accepted
    assert any(issue.code == "RECEIVE_AFTER_DECISION" for issue in result.issues)


def test_event_time_regression_is_rejected():
    events = (scoped_event(2), scoped_event(1))
    result = validate_scoped_tick_stream(events)
    assert not result.accepted
    assert any(issue.code == "EVENT_TIME_REGRESSION" for issue in result.issues)


def test_auction_is_allowed_by_default_but_rejected_for_continuous_only_policy():
    events = (
        scoped_event(1),
        scoped_event(2, status=CalendarStatus.AUCTION),
        scoped_event(3),
    )
    assert validate_scoped_tick_stream(events).accepted
    strict = validate_scoped_tick_stream(events, allow_auctions=False)
    assert not strict.accepted


def test_sequence_gaps_are_not_assumed_to_be_missing_events():
    events = (
        scoped_event(1, sequence=10),
        scoped_event(2, sequence=900),
    )
    result = validate_scoped_tick_stream(events)
    assert result.accepted


def test_equal_timestamps_require_increasing_sequence_numbers():
    events = (
        scoped_event(1, sequence=10),
        scoped_event(1, sequence=9),
    )
    result = validate_scoped_tick_stream(events)
    assert not result.accepted
    assert any(issue.code == "AMBIGUOUS_EQUAL_TIMESTAMP_ORDER" for issue in result.issues)


def test_mixed_contract_is_rejected():
    first = scoped_event(1)
    second = scoped_event(2)
    second = replace(second, event=replace(second.event, contract="WING27"))
    result = validate_scoped_tick_stream((first, second))
    assert not result.accepted
    assert any(issue.code == "MIXED_STREAM_IDENTITY" for issue in result.issues)


def test_aware_non_utc_decision_timestamp_is_rejected():
    non_utc = datetime(2026, 12, 12, 15, 0, tzinfo=timezone(timedelta(hours=2)))
    with pytest.raises(ValueError, match="normalized to UTC"):
        validate_scoped_tick_stream((scoped_event(1),), decision_timestamp=non_utc)

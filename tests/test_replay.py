"""Synthetic tests for deterministic point-in-time replay."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.tick_contract import EventAction, TickEvent
from qmsi.validation.replay import ReplayClock, replay_at_decisions


T0 = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def event(seconds, *, receive_seconds=None, sequence=1, **overrides):
    values = {
        "event_timestamp": T0 + timedelta(seconds=seconds),
        "symbol": "WIN",
        "contract": "WING27",
        "price": Decimal("158430"),
        "quantity": Decimal("1"),
        "source_id": "synthetic-feed",
        "trade_id": f"trade-{sequence}",
        "sequence_number": sequence,
    }
    if receive_seconds is not None:
        values["receive_timestamp"] = T0 + timedelta(seconds=receive_seconds)
    values.update(overrides)
    return TickEvent(**values)


def test_event_time_replay_excludes_events_after_decision():
    events = (event(1, sequence=1), event(3, sequence=2))
    frames = replay_at_decisions(
        events,
        (T0 + timedelta(seconds=2), T0 + timedelta(seconds=4)),
        clock=ReplayClock.EVENT_TIME,
    )
    assert [frame.available_count for frame in frames] == [1, 2]
    assert [len(frame.newly_available_events) for frame in frames] == [1, 1]


def test_event_equal_to_decision_is_available():
    frame, = replay_at_decisions(
        (event(2),),
        (T0 + timedelta(seconds=2),),
        clock=ReplayClock.EVENT_TIME,
    )
    assert frame.available_count == 1


def test_receive_time_replay_preserves_late_arrival_instead_of_reordering_by_event_time():
    stream = (
        event(2, receive_seconds=3, sequence=1),
        event(1, receive_seconds=4, sequence=2),
    )
    frames = replay_at_decisions(
        stream,
        (T0 + timedelta(seconds=3), T0 + timedelta(seconds=4)),
        clock=ReplayClock.RECEIVE_TIME,
    )
    assert frames[0].newly_available_events == (stream[0],)
    assert frames[1].newly_available_events == (stream[1],)
    assert frames[1].late_arrival_count == 1
    assert frames[1].max_event_timestamp_seen == T0 + timedelta(seconds=2)


def test_receive_time_replay_requires_receive_timestamp_on_every_event():
    with pytest.raises(ValueError, match="requires receive_timestamp"):
        replay_at_decisions(
            (event(1, receive_seconds=2), event(2)),
            (T0 + timedelta(seconds=3),),
            clock=ReplayClock.RECEIVE_TIME,
        )


def test_replay_rejects_input_not_ordered_by_selected_clock():
    with pytest.raises(ValueError, match="ordered by EVENT_TIME"):
        replay_at_decisions(
            (event(2, sequence=1), event(1, sequence=2)),
            (T0 + timedelta(seconds=3),),
            clock=ReplayClock.EVENT_TIME,
        )
    with pytest.raises(ValueError, match="ordered by RECEIVE_TIME"):
        replay_at_decisions(
            (
                event(1, receive_seconds=3, sequence=1),
                event(2, receive_seconds=2, sequence=2),
            ),
            (T0 + timedelta(seconds=4),),
            clock=ReplayClock.RECEIVE_TIME,
        )


def test_equal_event_time_requires_increasing_sequence():
    with pytest.raises(ValueError, match="strictly increasing"):
        replay_at_decisions(
            (event(1, sequence=2), event(1, sequence=2)),
            (T0 + timedelta(seconds=2),),
            clock=ReplayClock.EVENT_TIME,
        )


def test_receive_time_ties_preserve_capture_order():
    stream = (
        event(2, receive_seconds=3, sequence=9),
        event(1, receive_seconds=3, sequence=4),
    )
    frame, = replay_at_decisions(
        stream,
        (T0 + timedelta(seconds=3),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    assert frame.newly_available_events == stream
    assert frame.late_arrival_count == 1


def test_replay_rejects_mixed_instrument_identity():
    with pytest.raises(ValueError, match="cannot mix"):
        replay_at_decisions(
            (event(1), event(2, contract="WINM27", sequence=2)),
            (T0 + timedelta(seconds=3),),
            clock=ReplayClock.EVENT_TIME,
        )


def test_replay_blocks_unreconciled_corrections_and_cancellations():
    correction = event(
        1,
        event_action=EventAction.CORRECTION,
        reference_trade_id="trade-original",
    )
    with pytest.raises(ValueError, match="reconciliation"):
        replay_at_decisions(
            (correction,),
            (T0 + timedelta(seconds=2),),
            clock=ReplayClock.EVENT_TIME,
        )


def test_decisions_must_be_nondecreasing_utc():
    with pytest.raises(ValueError, match="nondecreasing"):
        replay_at_decisions(
            (event(1),),
            (T0 + timedelta(seconds=2), T0 + timedelta(seconds=1)),
            clock=ReplayClock.EVENT_TIME,
        )
    non_utc = datetime(2026, 12, 13, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    with pytest.raises(ValueError, match="normalized to UTC"):
        replay_at_decisions(
            (event(1),),
            (non_utc,),
            clock=ReplayClock.EVENT_TIME,
        )


def test_empty_stream_returns_empty_frames_without_fabricating_events():
    frames = replay_at_decisions(
        (),
        (T0, T0 + timedelta(seconds=1)),
        clock=ReplayClock.EVENT_TIME,
    )
    assert [frame.available_count for frame in frames] == [0, 0]
    assert all(not frame.newly_available_events for frame in frames)


def test_empty_stream_and_empty_decisions_returns_empty_tuple():
    assert replay_at_decisions((), (), clock=ReplayClock.EVENT_TIME) == ()


def test_receive_time_metadata_is_not_exposed_before_it_is_observed():
    frame, = replay_at_decisions(
        (event(1, receive_seconds=3),),
        (T0 + timedelta(seconds=2),),
        clock=ReplayClock.EVENT_TIME,
    )
    assert frame.max_receive_timestamp_seen is None
    assert frame.represents_operational_availability is False


def test_receive_time_frame_represents_operational_availability():
    frame, = replay_at_decisions(
        (event(1, receive_seconds=2),),
        (T0 + timedelta(seconds=2),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    assert frame.max_receive_timestamp_seen == T0 + timedelta(seconds=2)
    assert frame.represents_operational_availability is True

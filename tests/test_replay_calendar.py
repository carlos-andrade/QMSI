"""Tests for causal operational replay/calendar integration."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.market_calendar import (
    CalendarSession,
    CalendarStatus,
    SegmentType,
    TradingCalendar,
    TradingSegment,
)
from qmsi.tick_contract import TickEvent
from qmsi.validation.replay import ReplayClock, replay_at_decisions
from qmsi.validation.replay_calendar import scope_operational_replay


UTC = timezone.utc
T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def make_calendar():
    session = CalendarSession(
        session_id="SESSION-1",
        session_date=date(2026, 12, 14),
        open_timestamp=T0,
        close_timestamp=T0 + timedelta(hours=8),
        segments=(
            TradingSegment(
                "CONT-1", SegmentType.CONTINUOUS,
                T0, T0 + timedelta(hours=2),
            ),
            TradingSegment(
                "BREAK-1", SegmentType.BREAK,
                T0 + timedelta(hours=2), T0 + timedelta(hours=2, minutes=15),
            ),
            TradingSegment(
                "CONT-2", SegmentType.CONTINUOUS,
                T0 + timedelta(hours=2, minutes=15), T0 + timedelta(hours=8),
            ),
        ),
    )
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTHETIC-CALENDAR-V1",
        source="synthetic test fixture",
        source_reference="tests/test_replay_calendar.py",
        sessions=(session,),
    )


def event(event_second, receive_second, sequence):
    return TickEvent(
        event_timestamp=T0 + timedelta(seconds=event_second),
        receive_timestamp=T0 + timedelta(seconds=receive_second),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("100"),
        quantity=Decimal("1"),
        source_id="synthetic-replay-feed",
        trade_id=f"T-{sequence}",
        sequence_number=sequence,
    )


def test_receive_replay_is_scoped_incrementally_without_reordering_late_arrivals():
    # The second event occurred earlier but arrived later.
    events = (event(10, 12, 1), event(9, 15, 2), event(20, 20, 3))
    decisions = (T0 + timedelta(seconds=12),
                 T0 + timedelta(seconds=15),
                 T0 + timedelta(seconds=20))
    replay = replay_at_decisions(
        events, decisions, clock=ReplayClock.RECEIVE_TIME
    )

    scoped = scope_operational_replay(replay, make_calendar())

    assert [len(frame.newly_scoped_events) for frame in scoped] == [1, 1, 1]
    assert [item.event.trade_id for frame in scoped
            for item in frame.newly_scoped_events] == ["T-1", "T-2", "T-3"]
    assert scoped[1].newly_scoped_events[0].event.event_timestamp == (
        T0 + timedelta(seconds=9)
    )
    assert scoped[1].replay_frame.late_arrival_count == 1
    assert all(
        item.segment_status is CalendarStatus.CONTINUOUS
        for frame in scoped for item in frame.newly_scoped_events
    )


def test_calendar_scope_uses_event_time_not_receive_time():
    # Received at 12s, event occurred at 2h+5m: inside the BREAK segment.
    raw = event(7500, 12, 1)
    replay = replay_at_decisions(
        (raw,), (T0 + timedelta(seconds=12),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    scoped = scope_operational_replay(replay, make_calendar())
    assert scoped[0].newly_scoped_events[0].segment_status is CalendarStatus.BREAK


def test_outside_session_event_is_preserved_for_quarantine():
    raw = event(9 * 60 * 60, 9 * 60 * 60 + 1, 1)
    replay = replay_at_decisions(
        (raw,), (T0 + timedelta(hours=9, seconds=1),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    scoped = scope_operational_replay(replay, make_calendar())
    item = scoped[0].newly_scoped_events[0]
    assert item.event == raw
    assert item.session_id is None
    assert item.segment_status is CalendarStatus.OUTSIDE_SESSION


def test_event_time_replay_is_not_accepted_as_operational():
    replay = replay_at_decisions(
        (event(10, 12, 1),), (T0 + timedelta(seconds=12),),
        clock=ReplayClock.EVENT_TIME,
    )
    with pytest.raises(ValueError, match="RECEIVE_TIME"):
        scope_operational_replay(replay, make_calendar())


def test_future_dated_event_is_rejected_even_if_already_received():
    raw = event(20, 10, 1)
    replay = replay_at_decisions(
        (raw,), (T0 + timedelta(seconds=10),),
        clock=ReplayClock.RECEIVE_TIME,
    )
    with pytest.raises(ValueError, match="after decision_timestamp"):
        scope_operational_replay(replay, make_calendar())


def test_empty_incremental_frames_are_preserved():
    replay = replay_at_decisions(
        (event(10, 10, 1),),
        (T0 + timedelta(seconds=5), T0 + timedelta(seconds=10),
         T0 + timedelta(seconds=15)),
        clock=ReplayClock.RECEIVE_TIME,
    )
    scoped = scope_operational_replay(replay, make_calendar())
    assert [len(frame.newly_scoped_events) for frame in scoped] == [0, 1, 0]
    assert [frame.replay_frame.available_event_count for frame in scoped] == [0, 1, 1]

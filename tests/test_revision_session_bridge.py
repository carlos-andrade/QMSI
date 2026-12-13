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
from qmsi.validation.revision_replay import ReconciledReplayFrame
from qmsi.validation.revision_session_bridge import scope_reconciled_trade_views


UTC = timezone.utc
OPEN = datetime(2026, 12, 10, 13, 0, tzinfo=UTC)
CLOSE = OPEN + timedelta(hours=8)


def _calendar():
    return TradingCalendar(
        market="B3",
        timezone_name="America/Sao_Paulo",
        calendar_version="test-calendar-v1",
        source="synthetic-test",
        source_reference="fixture",
        sessions=(
            CalendarSession(
                session_id="B3-2026-12-10",
                session_date=date(2026, 12, 10),
                open_timestamp=OPEN,
                close_timestamp=CLOSE,
                segments=(
                    TradingSegment(
                        segment_id="continuous-1",
                        segment_type=SegmentType.CONTINUOUS,
                        start_timestamp=OPEN,
                        end_timestamp=CLOSE,
                    ),
                ),
            ),
        ),
    )


def _event(event_time, receive_time=None, *, source="feed-a", symbol="WIN", contract="WINZ26", trade_id="trade-1"):
    return TickEvent(
        event_timestamp=event_time,
        receive_timestamp=receive_time or event_time,
        symbol=symbol,
        contract=contract,
        price=Decimal("100000"),
        quantity=Decimal("1"),
        source_id=source,
        trade_id=trade_id,
    )


def _frame(decision, events):
    return ReconciledReplayFrame(
        decision_timestamp=decision,
        active_events=tuple(events),
        inactive_trade_ids=(),
        applied_revision_ids=(),
    )


def test_scopes_full_effective_view_and_preserves_out_of_session_events():
    inside = _event(OPEN + timedelta(minutes=1))
    outside = _event(OPEN - timedelta(minutes=1), trade_id="outside")
    result = scope_reconciled_trade_views(
        (_frame(OPEN + timedelta(minutes=2), (outside, inside)),),
        _calendar(),
    )[0]

    assert len(result.active_scoped_events) == 2
    assert result.active_scoped_events[0].session_id is None
    assert result.active_scoped_events[1].segment_status is CalendarStatus.CONTINUOUS
    assert result.quarantined_event_count == 1


def test_rejects_event_received_after_decision():
    decision = OPEN + timedelta(minutes=2)
    event = _event(OPEN + timedelta(minutes=1), decision + timedelta(seconds=1))
    with pytest.raises(ValueError, match="received after"):
        scope_reconciled_trade_views((_frame(decision, (event,)),), _calendar())


def test_rejects_future_event_timestamp():
    decision = OPEN + timedelta(minutes=1)
    event = _event(decision + timedelta(seconds=1), OPEN)
    with pytest.raises(ValueError, match="event_timestamp is after"):
        scope_reconciled_trade_views((_frame(decision, (event,)),), _calendar())


def test_rejects_mixed_stream_identity_across_decisions():
    first = _event(OPEN + timedelta(minutes=1))
    second = _event(OPEN + timedelta(minutes=2), source="other-feed")
    decisions = (
        _frame(OPEN + timedelta(minutes=2), (first,)),
        _frame(OPEN + timedelta(minutes=3), (second,)),
    )
    with pytest.raises(ValueError, match="cannot mix source"):
        scope_reconciled_trade_views(decisions, _calendar())


def test_preserves_revision_provenance_and_full_view_shape():
    event = _event(OPEN + timedelta(minutes=1))
    frame = ReconciledReplayFrame(
        decision_timestamp=OPEN + timedelta(minutes=2),
        active_events=(event,),
        inactive_trade_ids=("cancelled-trade",),
        applied_revision_ids=("revision-7",),
    )
    result = scope_reconciled_trade_views((frame,), _calendar())[0]
    assert result.inactive_trade_ids == ("cancelled-trade",)
    assert result.applied_revision_ids == ("revision-7",)
    assert result.active_scoped_events[0].event == event

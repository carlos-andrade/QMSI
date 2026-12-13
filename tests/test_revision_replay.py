"""Synthetic integration tests for revision ledger point-in-time replay views."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.tick_contract import TickEvent
from qmsi.validation.revision_ledger import RevisionAction, TradeRevision
from qmsi.validation.revision_replay import replay_reconciled_trade_views

T0 = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def trade(trade_id, event_seconds, receive_seconds, price):
    return TickEvent(
        event_timestamp=T0 + timedelta(seconds=event_seconds),
        receive_timestamp=T0 + timedelta(seconds=receive_seconds),
        symbol="WIN", contract="WING27", price=Decimal(price),
        quantity=Decimal("1"), source_id="synthetic",
        trade_id=trade_id, sequence_number=event_seconds,
    )


def test_replay_views_keep_original_then_apply_late_correction():
    original = trade("T1", 1, 2, "100")
    replacement = trade("T1", 1, 5, "105")
    correction = TradeRevision(
        revision_id="R1", target_trade_id="T1",
        knowledge_time=T0 + timedelta(seconds=5),
        action=RevisionAction.REPLACE, replacement=replacement,
    )
    frames = replay_reconciled_trade_views(
        (original,), (correction,),
        (T0 + timedelta(seconds=4), T0 + timedelta(seconds=5)),
    )
    assert frames[0].active_events[0].price == Decimal("100")
    assert frames[0].applied_revision_ids == ()
    assert frames[1].active_events[0].price == Decimal("105")
    assert frames[1].applied_revision_ids == ("R1",)


def test_replay_view_excludes_cancelled_trade_only_after_cancel_known():
    original = trade("T1", 1, 2, "100")
    cancel = TradeRevision(
        revision_id="C1", target_trade_id="T1",
        knowledge_time=T0 + timedelta(seconds=5),
        action=RevisionAction.CANCEL,
    )
    frames = replay_reconciled_trade_views(
        (original,), (cancel,),
        (T0 + timedelta(seconds=4), T0 + timedelta(seconds=5)),
    )
    assert len(frames[0].active_events) == 1
    assert frames[1].active_events == ()
    assert frames[1].inactive_trade_ids == ("T1",)


def test_replay_view_is_rebuilt_from_immutable_history_not_previous_frame():
    original = trade("T1", 1, 2, "100")
    correction = TradeRevision(
        revision_id="R1", target_trade_id="T1",
        knowledge_time=T0 + timedelta(seconds=5),
        action=RevisionAction.REPLACE,
        replacement=trade("T1", 1, 5, "105"),
    )
    frames = replay_reconciled_trade_views(
        (original,), (correction,),
        tuple(T0 + timedelta(seconds=s) for s in (4, 5, 6)),
    )
    assert [frame.active_events[0].price for frame in frames[:1]] == [Decimal("100")]
    assert [frame.active_events[0].price for frame in frames[1:]] == [
        Decimal("105"), Decimal("105")
    ]


def test_replay_view_orders_effective_events_by_event_time():
    later = trade("T2", 3, 3, "103")
    earlier = trade("T1", 1, 2, "101")
    frame, = replay_reconciled_trade_views(
        (later, earlier), (), (T0 + timedelta(seconds=4),)
    )
    assert [event.trade_id for event in frame.active_events] == ["T1", "T2"]


def test_replay_view_rejects_non_monotonic_decisions():
    with pytest.raises(ValueError, match="nondecreasing"):
        replay_reconciled_trade_views(
            (trade("T1", 1, 2, "100"),), (),
            (T0 + timedelta(seconds=3), T0 + timedelta(seconds=2)),
        )


def test_replay_view_rejects_ambiguous_equal_event_timestamp_order():
    first = trade("T1", 1, 2, "100")
    second = trade("T2", 1, 2, "101")
    # Remove sequence metadata to make the event-time order unprovable.
    first = TickEvent(
        event_timestamp=first.event_timestamp,
        receive_timestamp=first.receive_timestamp,
        symbol=first.symbol, contract=first.contract, price=first.price,
        quantity=first.quantity, source_id=first.source_id, trade_id=first.trade_id,
    )
    second = TickEvent(
        event_timestamp=second.event_timestamp,
        receive_timestamp=second.receive_timestamp,
        symbol=second.symbol, contract=second.contract, price=second.price,
        quantity=second.quantity, source_id=second.source_id, trade_id=second.trade_id,
    )
    with pytest.raises(ValueError, match="equal effective event timestamps"):
        replay_reconciled_trade_views(
            (first, second), (), (T0 + timedelta(seconds=3),)
        )

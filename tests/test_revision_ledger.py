"""Synthetic tests for bitemporal trade revision reconciliation."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.tick_contract import TickEvent
from qmsi.validation.revision_ledger import (
    RevisionAction, TradeRevision, resolve_trades_as_of,
)

T0 = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def trade(price="100", *, received=1, trade_id="T1", seconds=0):
    return TickEvent(
        event_timestamp=T0 + timedelta(seconds=seconds),
        receive_timestamp=T0 + timedelta(seconds=received),
        symbol="WIN", contract="WING27", price=Decimal(price),
        quantity=Decimal("1"), source_id="synthetic",
        trade_id=trade_id,
    )


def revision(revision_id, action, *, known=5, replacement=None, target="T1"):
    return TradeRevision(
        revision_id=revision_id, target_trade_id=target,
        knowledge_time=T0 + timedelta(seconds=known),
        action=action, replacement=replacement,
    )


def test_late_correction_does_not_rewrite_earlier_decision():
    original = trade("100")
    correction = revision("R1", RevisionAction.REPLACE, replacement=trade("102", received=5))
    before = resolve_trades_as_of((original,), (correction,), T0 + timedelta(seconds=4))
    after = resolve_trades_as_of((original,), (correction,), T0 + timedelta(seconds=5))
    assert before.active_trades[0].price == Decimal("100")
    assert after.active_trades[0].price == Decimal("102")


def test_cancellation_only_removes_trade_after_knowledge_time():
    original = trade()
    cancel = revision("C1", RevisionAction.CANCEL, known=7)
    before = resolve_trades_as_of((original,), (cancel,), T0 + timedelta(seconds=6))
    after = resolve_trades_as_of((original,), (cancel,), T0 + timedelta(seconds=7))
    assert len(before.active_trades) == 1
    assert after.active_trades == ()
    assert after.trades[0].active is False


def test_multiple_replacements_apply_in_knowledge_order():
    original = trade()
    first = revision("R1", RevisionAction.REPLACE, known=5, replacement=trade("101", received=5))
    second = revision("R2", RevisionAction.REPLACE, known=8, replacement=trade("103", received=8))
    result = resolve_trades_as_of(
        (original,), (second, first), T0 + timedelta(seconds=9)
    )
    assert result.active_trades[0].price == Decimal("103")
    assert result.trades[0].applied_revision_ids == ("R1", "R2")


def test_orphan_revision_is_rejected():
    with pytest.raises(ValueError, match="orphan"):
        resolve_trades_as_of(
            (trade(),), (revision("R1", RevisionAction.CANCEL, target="missing"),), T0
        )


def test_duplicate_revision_id_is_rejected():
    r = revision("R1", RevisionAction.CANCEL)
    with pytest.raises(ValueError, match="duplicate revision_id"):
        resolve_trades_as_of((trade(),), (r, r), T0 + timedelta(seconds=9))


def test_competing_revisions_at_same_knowledge_time_are_rejected():
    a = revision("R1", RevisionAction.CANCEL, known=5)
    b = revision("R2", RevisionAction.CANCEL, known=5)
    with pytest.raises(ValueError, match="competing revisions"):
        resolve_trades_as_of((trade(),), (a, b), T0 + timedelta(seconds=6))


def test_revision_after_cancellation_is_rejected():
    cancel = revision("C1", RevisionAction.CANCEL, known=5)
    correction = revision(
        "R2", RevisionAction.REPLACE, known=8, replacement=trade("105", received=8)
    )
    with pytest.raises(ValueError, match="follows cancellation"):
        resolve_trades_as_of((trade(),), (cancel, correction), T0 + timedelta(seconds=9))


def test_revision_cannot_be_known_before_original_receipt():
    correction = revision(
        "R1", RevisionAction.REPLACE, known=0, replacement=trade("105", received=0)
    )
    with pytest.raises(ValueError, match="precedes original"):
        resolve_trades_as_of((trade(),), (correction,), T0 + timedelta(seconds=9))


def test_replacement_must_preserve_trade_identity():
    wrong = trade("105", received=5, trade_id="OTHER")
    with pytest.raises(ValueError, match="replacement trade_id"):
        revision("R1", RevisionAction.REPLACE, replacement=wrong)


def test_revision_is_not_applied_before_its_knowledge_timestamp():
    original = trade()
    correction = revision("R1", RevisionAction.REPLACE, known=5, replacement=trade("101", received=5))
    result = resolve_trades_as_of((original,), (correction,), T0 + timedelta(seconds=4))
    assert result.active_trades[0] == original
    assert result.trades[0].applied_revision_ids == ()


def test_original_trade_not_received_by_decision_is_not_visible():
    future_receipt = trade("100", received=8)
    result = resolve_trades_as_of((future_receipt,), (), T0 + timedelta(seconds=7))
    assert result.trades == ()
    assert result.active_trades == ()


def test_received_original_with_future_event_timestamp_is_rejected():
    future_event = trade("100", received=5, seconds=9)
    with pytest.raises(ValueError, match="future-dated"):
        resolve_trades_as_of((future_event,), (), T0 + timedelta(seconds=6))


def test_replacement_receive_timestamp_must_match_knowledge_time():
    original = trade()
    replacement = trade("102", received=6)
    correction = revision("R1", RevisionAction.REPLACE, known=5, replacement=replacement)
    with pytest.raises(ValueError, match="must equal knowledge_time"):
        resolve_trades_as_of((original,), (correction,), T0 + timedelta(seconds=7))


def test_replacement_with_future_event_timestamp_is_rejected():
    original = trade()
    replacement = trade("102", received=5, seconds=9)
    correction = revision("R1", RevisionAction.REPLACE, known=5, replacement=replacement)
    with pytest.raises(ValueError, match="future-dated"):
        resolve_trades_as_of((original,), (correction,), T0 + timedelta(seconds=6))

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.bars.trade_count import build_trade_count_bars
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import (
    AggressorSide,
    EventAction,
    TickEvent,
)


BASE = datetime(2026, 12, 10, 13, 0, tzinfo=timezone.utc)


def scoped(
    index: int,
    *,
    price: str = "100",
    quantity: str = "2",
    session: str = "S1",
    calendar: str = "C1",
    segment: str = "CONT",
    contract: str = "WINZ26",
    source: str = "fixture",
    timestamp=None,
    sequence=None,
    action: EventAction = EventAction.TRADE,
    status: CalendarStatus = CalendarStatus.CONTINUOUS,
):
    event = TickEvent(
        event_timestamp=timestamp or BASE + timedelta(seconds=index),
        symbol="WIN",
        contract=contract,
        price=Decimal(price),
        quantity=Decimal(quantity),
        source_id=source,
        trade_id=f"T{index}",
        sequence_number=index if sequence is None else sequence,
        aggressor_side=AggressorSide.UNKNOWN,
        event_action=action,
        reference_trade_id="T0" if action is not EventAction.TRADE else None,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id=session,
        calendar_version=calendar,
        segment_id=segment,
        segment_status=status,
    )


def test_builds_fixed_trade_count_ohlc_and_quantity():
    events = [
        scoped(0, price="100", quantity="2"),
        scoped(1, price="103", quantity="3"),
        scoped(2, price="99", quantity="4"),
    ]
    bars = build_trade_count_bars(events, trades_per_bar=3)
    assert len(bars) == 1
    bar = bars[0]
    assert bar.trade_count == 3
    assert bar.is_complete is True
    assert (bar.open, bar.high, bar.low, bar.close) == (
        Decimal("100"), Decimal("103"), Decimal("99"), Decimal("99")
    )
    assert bar.quantity == Decimal("9")
    assert (bar.first_trade_id, bar.last_trade_id) == ("T0", "T2")


def test_emits_final_partial_bar_and_can_suppress_it():
    events = [scoped(i) for i in range(2)]
    emitted = build_trade_count_bars(events, trades_per_bar=3)
    suppressed = build_trade_count_bars(
        events, trades_per_bar=3, emit_incomplete=False
    )
    assert len(emitted) == 1
    assert emitted[0].trade_count == 2
    assert emitted[0].is_complete is False
    assert suppressed == ()


def test_never_crosses_session_segment_or_contract_boundary():
    events = [
        scoped(0, session="S1", segment="A", contract="WINZ26"),
        scoped(1, session="S1", segment="A", contract="WINZ26"),
        scoped(2, session="S1", segment="B", contract="WINZ26"),
        scoped(3, session="S2", segment="C", contract="WINZ26"),
        scoped(4, session="S2", segment="C", contract="WING27"),
    ]
    bars = build_trade_count_bars(events, trades_per_bar=10)
    assert [bar.trade_count for bar in bars] == [2, 1, 1, 1]
    assert [(bar.session_id, bar.segment_id, bar.contract) for bar in bars] == [
        ("S1", "A", "WINZ26"),
        ("S1", "B", "WINZ26"),
        ("S2", "C", "WINZ26"),
        ("S2", "C", "WING27"),
    ]


def test_rejects_noncontinuous_events():
    with pytest.raises(ValueError, match="CONTINUOUS"):
        build_trade_count_bars(
            [scoped(0, status=CalendarStatus.AUCTION)], trades_per_bar=1
        )


@pytest.mark.parametrize("action", [EventAction.CORRECTION, EventAction.CANCEL])
def test_rejects_unreconciled_corrections_and_cancellations(action):
    with pytest.raises(ValueError, match="reconciliation"):
        build_trade_count_bars([scoped(0, action=action)], trades_per_bar=1)


def test_rejects_regressive_event_timestamps_without_sorting():
    events = [
        scoped(0, timestamp=BASE + timedelta(seconds=2)),
        scoped(1, timestamp=BASE + timedelta(seconds=1)),
    ]
    with pytest.raises(ValueError, match="nondecreasing"):
        build_trade_count_bars(events, trades_per_bar=10)


def test_equal_timestamps_require_increasing_source_sequence():
    timestamp = BASE
    events = [
        scoped(0, timestamp=timestamp, sequence=10),
        scoped(1, timestamp=timestamp, sequence=9),
    ]
    with pytest.raises(ValueError, match="sequence numbers"):
        build_trade_count_bars(events, trades_per_bar=10)


def test_accepts_equal_timestamps_with_increasing_source_sequence():
    timestamp = BASE
    events = [
        scoped(0, timestamp=timestamp, sequence=10),
        scoped(1, timestamp=timestamp, sequence=11),
    ]
    bars = build_trade_count_bars(events, trades_per_bar=2)
    assert len(bars) == 1
    assert bars[0].first_sequence_number == 10
    assert bars[0].last_sequence_number == 11


def test_rejects_invalid_bar_size():
    with pytest.raises(ValueError, match="positive"):
        build_trade_count_bars([], trades_per_bar=0)
    with pytest.raises(TypeError, match="integer"):
        build_trade_count_bars([], trades_per_bar=True)

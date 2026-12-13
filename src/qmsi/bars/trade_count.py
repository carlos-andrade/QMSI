"""Trade-count bar aggregation over explicitly scoped canonical trade events.

The aggregator is source-neutral. It preserves input order and never repairs,
sorts, deduplicates, or reconciles source events.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Sequence

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import EventAction


@dataclass(frozen=True, slots=True)
class TradeCountBar:
    """One OHLC bar formed from a fixed count of executed trade events."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    segment_id: str
    bar_index: int
    trades_per_bar: int
    trade_count: int
    open_timestamp: datetime
    close_timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    quantity: Decimal
    first_trade_id: str | None
    last_trade_id: str | None
    first_sequence_number: int | None
    last_sequence_number: int | None
    is_complete: bool

    def __post_init__(self) -> None:
        if self.trade_count <= 0 or self.trade_count > self.trades_per_bar:
            raise ValueError("trade_count must be in [1, trades_per_bar]")
        if self.is_complete != (self.trade_count == self.trades_per_bar):
            raise ValueError("is_complete must agree with trade_count")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high is inconsistent with OHLC")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low is inconsistent with OHLC")
        if self.quantity <= 0:
            raise ValueError("bar quantity must be positive")


def build_trade_count_bars(
    events: Sequence[SessionScopedTickEvent],
    trades_per_bar: int = 60_000,
    *,
    emit_incomplete: bool = True,
) -> tuple[TradeCountBar, ...]:
    """Build bars from a source-ordered sequence of scoped trade events.

    Only TRADE events classified as CONTINUOUS are accepted. Session,
    calendar-version, segment, symbol, contract, and source changes close the
    current group; no bar crosses one of those boundaries. A final partial bar
    is emitted only when emit_incomplete is true.

    Event order is never changed. Event timestamps must be nondecreasing. When
    timestamps tie, both sequence numbers must exist and strictly increase.
    Corrections and cancellations are rejected until source reconciliation is
    implemented upstream.
    """
    if isinstance(trades_per_bar, bool) or not isinstance(trades_per_bar, int):
        raise TypeError("trades_per_bar must be an integer")
    if trades_per_bar <= 0:
        raise ValueError("trades_per_bar must be positive")
    if not isinstance(emit_incomplete, bool):
        raise TypeError("emit_incomplete must be bool")

    bars: list[TradeCountBar] = []
    group: list[SessionScopedTickEvent] = []
    previous_event = None
    previous_group_key = None
    group_bar_index = 0

    def flush(*, final: bool) -> None:
        nonlocal group, group_bar_index
        if not group:
            return
        if len(group) < trades_per_bar and not (final and emit_incomplete):
            group = []
            return
        first = group[0].event
        last = group[-1].event
        prices = [item.event.price for item in group]
        bars.append(
            TradeCountBar(
                symbol=first.symbol,
                contract=first.contract,
                source_id=first.source_id,
                session_id=group[0].session_id,
                calendar_version=group[0].calendar_version,
                segment_id=group[0].segment_id,
                bar_index=group_bar_index,
                trades_per_bar=trades_per_bar,
                trade_count=len(group),
                open_timestamp=first.event_timestamp,
                close_timestamp=last.event_timestamp,
                open=first.price,
                high=max(prices),
                low=min(prices),
                close=last.price,
                quantity=sum((item.event.quantity for item in group), Decimal("0")),
                first_trade_id=first.trade_id,
                last_trade_id=last.trade_id,
                first_sequence_number=first.sequence_number,
                last_sequence_number=last.sequence_number,
                is_complete=len(group) == trades_per_bar,
            )
        )
        group = []
        if bars[-1].is_complete:
            group_bar_index += 1
        else:
            group_bar_index = 0

    for scoped in events:
        if not isinstance(scoped, SessionScopedTickEvent):
            raise TypeError("events must contain SessionScopedTickEvent instances")
        event = scoped.event
        if event.event_action is not EventAction.TRADE:
            raise ValueError(
                "CORRECTION/CANCEL events require reconciliation before bar aggregation"
            )
        if scoped.segment_status is not CalendarStatus.CONTINUOUS:
            raise ValueError("only explicitly classified CONTINUOUS events can be aggregated")
        if not all((scoped.session_id, scoped.calendar_version, scoped.segment_id)):
            raise ValueError("event lacks complete session/calendar/segment scope")

        if previous_event is not None:
            if event.event_timestamp < previous_event.event_timestamp:
                raise ValueError("event timestamps must be nondecreasing; input is never sorted")
            if event.event_timestamp == previous_event.event_timestamp:
                if (
                    event.sequence_number is None
                    or previous_event.sequence_number is None
                    or event.sequence_number <= previous_event.sequence_number
                ):
                    raise ValueError(
                        "equal event timestamps require strictly increasing source sequence numbers"
                    )

        current_key = (
            scoped.session_id,
            scoped.calendar_version,
            scoped.segment_id,
            event.symbol,
            event.contract,
            event.source_id,
        )
        if previous_group_key is not None and current_key != previous_group_key:
            flush(final=True)
            group_bar_index = 0
        group.append(scoped)
        if len(group) == trades_per_bar:
            flush(final=False)
        previous_event = event
        previous_group_key = current_key

    flush(final=True)
    return tuple(bars)

"""Flow channel F: source-classified aggressor measurements.

Only source-documented BUY/SELL aggressor labels contribute to signed flow.
UNKNOWN trades remain in total quantity and are reported separately.
No aggressor side is inferred from price changes, quote rules, or OHLC data.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Sequence

from qmsi.channels.windows import select_trade_count_window
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide


@dataclass(frozen=True, slots=True)
class FlowFeatures:
    """Descriptive aggressor-flow totals for one strict session window."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    segment_id: str
    start_timestamp: datetime
    end_timestamp: datetime
    event_count: int
    buy_trade_count: int
    sell_trade_count: int
    unknown_trade_count: int
    buy_quantity: Decimal
    sell_quantity: Decimal
    unknown_quantity: Decimal
    classified_quantity: Decimal
    total_quantity: Decimal
    signed_quantity: Decimal
    signed_imbalance_classified: float | None
    aggressor_coverage: float
    unknown_quantity_share: float
    aggressor_methods: tuple[str, ...]


def calculate_scoped_flow_features(
    events: Sequence[SessionScopedTickEvent],
    *,
    window_size: int,
) -> FlowFeatures:
    """Calculate F from the last N continuously traded, calendar-scoped events.

    BUY/SELL labels must already be present in TickEvent and carry a documented
    aggressor_method. UNKNOWN events are never assigned a side. The imbalance
    denominator includes only classified quantity; coverage is reported
    separately so low coverage cannot masquerade as a reliable imbalance.
    """
    selection = select_trade_count_window(events, window_size=window_size)
    window = selection.events

    if any(item.session_id is None or item.calendar_version is None for item in window):
        raise ValueError("unassigned tick event; quarantine before calculating F")
    if any(
        item.segment_status is not CalendarStatus.CONTINUOUS
        or not item.segment_id
        for item in window
    ):
        raise ValueError("flow channel F accepts CONTINUOUS segment events only")

    first = window[0]
    symbol = first.event.symbol
    contract = first.event.contract
    session_id = first.session_id
    calendar_version = first.calendar_version
    segment_id = first.segment_id

    buy_count = sell_count = unknown_count = 0
    buy_quantity = Decimal("0")
    sell_quantity = Decimal("0")
    unknown_quantity = Decimal("0")
    methods: set[str] = set()

    for item in window:
        event = item.event
        if (
            item.session_id != session_id
            or item.calendar_version != calendar_version
            or item.segment_id != segment_id
            or event.symbol != symbol
            or event.contract != contract
        ):
            raise ValueError("a flow window cannot mix sessions, segments, symbols or contracts")

        if event.aggressor_side is AggressorSide.BUY:
            buy_count += 1
            buy_quantity += event.quantity
            if not event.aggressor_method:
                raise ValueError("BUY aggressor event is missing aggressor_method")
            methods.add(event.aggressor_method)
        elif event.aggressor_side is AggressorSide.SELL:
            sell_count += 1
            sell_quantity += event.quantity
            if not event.aggressor_method:
                raise ValueError("SELL aggressor event is missing aggressor_method")
            methods.add(event.aggressor_method)
        elif event.aggressor_side is AggressorSide.UNKNOWN:
            unknown_count += 1
            unknown_quantity += event.quantity
        else:  # defensive guard against invalid runtime objects
            raise TypeError("unsupported aggressor_side")

    # Do not combine BUY/SELL classifications produced by different
    # methodologies: their semantics may not be comparable even when the
    # source_id is identical. UNKNOWN events do not contribute a method.
    if len(methods) > 1:
        raise ValueError(
            "a flow window cannot combine multiple aggressor classification methods"
        )

    total_quantity = buy_quantity + sell_quantity + unknown_quantity
    classified_quantity = buy_quantity + sell_quantity
    signed_quantity = buy_quantity - sell_quantity
    signed_imbalance = (
        float(signed_quantity / classified_quantity)
        if classified_quantity > 0 else None
    )
    coverage = float(classified_quantity / total_quantity)
    unknown_share = float(unknown_quantity / total_quantity)

    return FlowFeatures(
        symbol=symbol,
        contract=contract,
        source_id=first.event.source_id,
        session_id=session_id,
        calendar_version=calendar_version,
        segment_id=segment_id,
        start_timestamp=selection.start_timestamp,
        end_timestamp=selection.end_timestamp,
        event_count=selection.event_count,
        buy_trade_count=buy_count,
        sell_trade_count=sell_count,
        unknown_trade_count=unknown_count,
        buy_quantity=buy_quantity,
        sell_quantity=sell_quantity,
        unknown_quantity=unknown_quantity,
        classified_quantity=classified_quantity,
        total_quantity=total_quantity,
        signed_quantity=signed_quantity,
        signed_imbalance_classified=signed_imbalance,
        aggressor_coverage=coverage,
        unknown_quantity_share=unknown_share,
        aggressor_methods=tuple(sorted(methods)),
    )

"""Volume channel V: descriptive trade-count and quantity statistics.

This module deliberately does not infer monetary turnover or aggressor flow.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Sequence

from qmsi.channels.windows import select_trade_count_window
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent


@dataclass(frozen=True, slots=True)
class VolumeFeatures:
    """Descriptive activity and trade-size statistics for one strict window."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    segment_id: str
    start_timestamp: datetime
    end_timestamp: datetime
    trade_count: int
    total_quantity: Decimal
    mean_trade_quantity: Decimal
    median_trade_quantity: Decimal
    max_trade_quantity: Decimal
    largest_trade_share: Decimal
    quantity_hhi: Decimal


def calculate_scoped_volume_features(
    events: Sequence[SessionScopedTickEvent],
    *,
    window_size: int,
) -> VolumeFeatures:
    """Calculate V from the last N continuous, calendar-scoped trades.

    Quantities are retained as Decimal. HHI is the sum of squared trade
    quantity shares, so it lies in [1/N, 1]. It describes concentration
    within this window and is not a forecast or a measure of market-wide
    concentration. No monetary turnover is calculated.
    """
    selection = select_trade_count_window(events, window_size=window_size)
    window = selection.events

    if any(item.session_id is None or item.calendar_version is None for item in window):
        raise ValueError("unassigned tick event; quarantine before calculating V")
    if any(
        item.segment_status is not CalendarStatus.CONTINUOUS
        or not item.segment_id
        for item in window
    ):
        raise ValueError("volume channel V accepts CONTINUOUS segment events only")

    first = window[0]
    symbol = first.event.symbol
    contract = first.event.contract
    session_id = first.session_id
    calendar_version = first.calendar_version
    segment_id = first.segment_id
    quantities: list[Decimal] = []

    for item in window:
        event = item.event
        if (
            item.session_id != session_id
            or item.calendar_version != calendar_version
            or item.segment_id != segment_id
            or event.symbol != symbol
            or event.contract != contract
        ):
            raise ValueError(
                "a volume window cannot mix sessions, segments, symbols or contracts"
            )
        quantities.append(event.quantity)

    total = sum(quantities, start=Decimal("0"))
    count = len(quantities)
    ordered = sorted(quantities)
    midpoint = count // 2
    if count % 2:
        median = ordered[midpoint]
    else:
        median = (ordered[midpoint - 1] + ordered[midpoint]) / Decimal("2")

    maximum = ordered[-1]
    shares = tuple(quantity / total for quantity in quantities)
    hhi = sum((share * share for share in shares), start=Decimal("0"))

    return VolumeFeatures(
        symbol=symbol,
        contract=contract,
        source_id=first.event.source_id,
        session_id=session_id,
        calendar_version=calendar_version,
        segment_id=segment_id,
        start_timestamp=selection.start_timestamp,
        end_timestamp=selection.end_timestamp,
        trade_count=count,
        total_quantity=total,
        mean_trade_quantity=total / Decimal(count),
        median_trade_quantity=median,
        max_trade_quantity=maximum,
        largest_trade_share=maximum / total,
        quantity_hhi=hhi,
    )

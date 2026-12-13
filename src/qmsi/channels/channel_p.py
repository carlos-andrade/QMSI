"""Price channel P: causal, trade-by-trade descriptive features.

This module emits raw/bounded price features only. It does not produce a
bullish/bearish score, infer aggressor flow, or estimate future probabilities.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import Sequence

from qmsi.tick_contract import EventAction, TickEvent
from qmsi.session import SessionScopedTickEvent
from qmsi.market_calendar import CalendarStatus


@dataclass(frozen=True, slots=True)
class PriceFeatures:
    """Price-channel measurements for one contract and one explicit session."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    start_timestamp: datetime
    end_timestamp: datetime
    event_count: int
    first_price: Decimal
    last_price: Decimal
    net_displacement: Decimal
    path_length: Decimal
    signed_efficiency: float
    directional_efficiency: float
    log_return: float
    realized_variation: float
    zero_change_count: int
    timestamp_ties_without_sequence: int


def calculate_price_features(
    events: Sequence[TickEvent],
    *,
    session_id: str,
    window_size: int,
) -> PriceFeatures:
    """Calculate causal P-channel features over the last N trades.

    The caller must pass events already scoped to a single calendar session.
    The function validates that all events belong to the same symbol/contract,
    are timestamp-ordered, and that available sequence numbers do not regress
    for equal timestamps. It never sorts events or looks beyond the last event.

    signed_efficiency is (last - first) / sum(abs(price changes)), bounded
    by [-1, 1]. directional_efficiency is its absolute value, bounded by
    [0, 1]. Both are zero when the observed path length is zero; that case is
    explicitly detectable through path_length == 0 and must not be read as
    evidence of a neutral future market.
    """
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    if isinstance(window_size, bool) or not isinstance(window_size, int):
        raise TypeError("window_size must be an integer")
    if window_size < 2:
        raise ValueError("window_size must be at least 2 trades")
    if len(events) < window_size:
        raise ValueError("not enough events for the requested window")

    window = tuple(events[-window_size:])
    if any(not isinstance(event, TickEvent) for event in window):
        raise TypeError("events must contain TickEvent instances")
    first = window[0]
    symbol, contract = first.symbol, first.contract
    source_id = first.source_id
    ties_without_sequence = 0
    previous = None
    for event in window:
        if event.event_action is not EventAction.TRADE:
            raise ValueError("price channel P accepts executed TRADE events only")
        if event.symbol != symbol or event.contract != contract:
            raise ValueError("a price window cannot mix symbols or contracts")
        if event.source_id != source_id:
            raise ValueError("a price window cannot mix data sources")
        if previous is not None:
            if event.event_timestamp < previous.event_timestamp:
                raise ValueError("events must be ordered by event_timestamp")
            if event.event_timestamp == previous.event_timestamp:
                if (event.sequence_number is not None and
                        previous.sequence_number is not None):
                    if event.sequence_number <= previous.sequence_number:
                        raise ValueError(
                            "sequence_number must increase for equal timestamps"
                        )
                else:
                    ties_without_sequence += 1
        previous = event

    prices = [event.price for event in window]
    net_displacement = prices[-1] - prices[0]
    path_length = sum(
        (abs(prices[i] - prices[i - 1]) for i in range(1, len(prices))),
        start=Decimal("0"),
    )
    if path_length == 0:
        signed_efficiency = 0.0
        directional_efficiency = 0.0
    else:
        signed_efficiency = float(net_displacement / path_length)
        signed_efficiency = min(1.0, max(-1.0, signed_efficiency))
        directional_efficiency = abs(signed_efficiency)

    log_return = math.log(float(prices[-1] / prices[0]))
    log_returns = [
        math.log(float(prices[i] / prices[i - 1]))
        for i in range(1, len(prices))
    ]
    realized_variation = math.fsum(value * value for value in log_returns)
    zero_change_count = sum(
        prices[i] == prices[i - 1] for i in range(1, len(prices))
    )

    return PriceFeatures(
        symbol=symbol,
        contract=contract,
        source_id=source_id,
        session_id=session_id,
        start_timestamp=window[0].event_timestamp,
        end_timestamp=window[-1].event_timestamp,
        event_count=len(window),
        first_price=prices[0],
        last_price=prices[-1],
        net_displacement=net_displacement,
        path_length=path_length,
        signed_efficiency=signed_efficiency,
        directional_efficiency=directional_efficiency,
        log_return=log_return,
        realized_variation=realized_variation,
        zero_change_count=zero_change_count,
        timestamp_ties_without_sequence=ties_without_sequence,
    )



def calculate_scoped_price_features(
    events: Sequence[SessionScopedTickEvent],
    *,
    window_size: int,
) -> PriceFeatures:
    """Calculate P only from events with verified, versioned calendar scope.

    This strict entry point rejects out-of-session events, mixed sessions or
    calendar versions, and ambiguous equal-timestamp ordering. When timestamps
    tie, both adjacent sequence numbers must exist and strictly increase.
    It does not sort, infer, or fabricate sequence numbers.
    """
    if len(events) < window_size:
        raise ValueError("not enough scoped events for the requested window")
    window = tuple(events[-window_size:])
    if any(not isinstance(item, SessionScopedTickEvent) for item in window):
        raise TypeError("events must contain SessionScopedTickEvent instances")
    if any(item.session_id is None or item.calendar_version is None for item in window):
        raise ValueError("unassigned tick event; quarantine before calculating P")
    if any(
        item.segment_status is not CalendarStatus.CONTINUOUS
        or not item.segment_id
        for item in window
    ):
        raise ValueError("price channel P requires CONTINUOUS segment events with segment_id")

    session_ids = {item.session_id for item in window}
    calendar_versions = {item.calendar_version for item in window}
    if len(session_ids) != 1:
        raise ValueError("a price window cannot mix calendar sessions")
    if len(calendar_versions) != 1:
        raise ValueError("a price window cannot mix calendar versions")

    segment_ids = {item.segment_id for item in window}
    segment_statuses = {item.segment_status for item in window}
    if len(segment_ids) != 1 or len(segment_statuses) != 1:
        raise ValueError("a price window cannot mix intraday calendar segments")

    raw_events = tuple(item.event for item in window)
    for previous, current in zip(raw_events, raw_events[1:]):
        if current.event_timestamp == previous.event_timestamp:
            if previous.sequence_number is None or current.sequence_number is None:
                raise ValueError(
                    "ambiguous equal-timestamp ordering: both sequence numbers are required"
                )
            if current.sequence_number <= previous.sequence_number:
                raise ValueError(
                    "sequence_number must increase for equal timestamps"
                )

    return calculate_price_features(
        raw_events,
        session_id=next(iter(session_ids)),
        window_size=window_size,
    )

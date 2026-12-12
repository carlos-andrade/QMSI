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

from qmsi.tick_contract import TickEvent


@dataclass(frozen=True, slots=True)
class PriceFeatures:
    """Price-channel measurements for one contract and one explicit session."""

    symbol: str
    contract: str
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
    ties_without_sequence = 0
    previous = None
    for event in window:
        if event.symbol != symbol or event.contract != contract:
            raise ValueError("a price window cannot mix symbols or contracts")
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

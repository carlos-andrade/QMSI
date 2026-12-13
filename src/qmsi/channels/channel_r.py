"""Risk channel R: downside asymmetry and intrawindow drawdown.

R uses a fixed clock-time window. It reports descriptive path-risk features;
it does not estimate future loss, volatility forecasts, or trading signals.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Sequence

from qmsi.channels.windows import select_clock_time_window
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent


@dataclass(frozen=True, slots=True)
class RiskFeatures:
    """Descriptive risk measurements for one causal clock-time window."""

    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    start_timestamp: datetime
    end_timestamp: datetime
    requested_duration_seconds: float
    event_count: int
    log_return_count: int
    downside_semivariance: float
    upside_semivariance: float
    downside_semideviation: float
    upside_semideviation: float
    downside_share: float | None
    maximum_drawdown: float
    maximum_absolute_log_return: float


def calculate_scoped_risk_features(
    events: Sequence[SessionScopedTickEvent],
    *,
    duration: timedelta,
    min_events: int = 2,
) -> RiskFeatures:
    """Calculate R over (t-duration, t] within the latest continuous segment.

    Semivariances are zero-threshold lower/upper partial second moments:
    mean(min(r_i, 0)^2) and mean(max(r_i, 0)^2), divided by the total
    number of observed returns, not by the number of negative/positive returns.
    Maximum drawdown is the largest peak-to-subsequent-trough decline relative
    to the running peak inside the selected window. It is not session drawdown.

    The caller must provide a chronologically ordered, calendar-scoped stream.
    The selector requires a complete clock-time warm-up and rejects events
    outside continuous trading, corrections/cancellations, mixed trailing
    segments, and ambiguous equal-timestamp ordering. This module additionally
    rejects mixed data sources within the selected window.
    """
    selection = select_clock_time_window(
        events, duration=duration, min_events=min_events
    )
    selected = selection.events
    if any(
        item.segment_status is not CalendarStatus.CONTINUOUS or not item.segment_id
        for item in selected
    ):
        raise ValueError("risk channel R requires CONTINUOUS segment events with segment_id")
    latest = selected[-1]
    source_id = latest.event.source_id
    if any(item.event.source_id != source_id for item in selected):
        raise ValueError("a risk window cannot mix data sources")

    prices = [float(item.event.price) for item in selected]
    if any(not math.isfinite(price) or price <= 0 for price in prices):
        raise ValueError("risk window prices must be finite and positive")

    returns = [
        math.log(current / previous)
        for previous, current in zip(prices, prices[1:])
    ]
    if not returns:
        raise ValueError("risk calculation requires at least one price return")

    downside = math.fsum(min(value, 0.0) ** 2 for value in returns) / len(returns)
    upside = math.fsum(max(value, 0.0) ** 2 for value in returns) / len(returns)
    total_semivariance = downside + upside
    downside_share = (
        downside / total_semivariance if total_semivariance > 0 else None
    )

    running_peak = prices[0]
    maximum_drawdown = 0.0
    for price in prices[1:]:
        running_peak = max(running_peak, price)
        maximum_drawdown = max(
            maximum_drawdown, (running_peak - price) / running_peak
        )

    return RiskFeatures(
        symbol=latest.event.symbol,
        contract=latest.event.contract,
        source_id=source_id,
        session_id=latest.session_id,
        calendar_version=latest.calendar_version,
        start_timestamp=selection.start_timestamp,
        end_timestamp=selection.end_timestamp,
        requested_duration_seconds=selection.requested_duration_seconds,
        event_count=selection.event_count,
        log_return_count=len(returns),
        downside_semivariance=downside,
        upside_semivariance=upside,
        downside_semideviation=math.sqrt(downside),
        upside_semideviation=math.sqrt(upside),
        downside_share=downside_share,
        maximum_drawdown=maximum_drawdown,
        maximum_absolute_log_return=max(abs(value) for value in returns),
    )

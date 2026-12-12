"""Paired comparison of causal price windows at a common decision event."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Sequence

from qmsi.channels.channel_p import PriceFeatures, calculate_scoped_price_features
from qmsi.channels.windows import (
    WindowSelection,
    WindowUnavailableError,
    select_clock_time_window,
    select_trade_count_window,
)
from qmsi.session import SessionScopedTickEvent


@dataclass(frozen=True, slots=True)
class WindowVariantResult:
    """One window variant; unavailable variants retain an explicit reason."""

    window_type: str
    selection: WindowSelection | None
    features: PriceFeatures | None
    unavailable_reason: str | None

    @property
    def available(self) -> bool:
        return self.selection is not None and self.features is not None


@dataclass(frozen=True, slots=True)
class PriceWindowComparison:
    """Paired, same-decision-time comparison of two price-window definitions."""

    decision_timestamp: datetime
    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    trade_count: WindowVariantResult
    clock_time: WindowVariantResult


def _evaluate_variant(
    window_type: str,
    selector,
    events: Sequence[SessionScopedTickEvent],
    *,
    selector_kwargs: dict,
) -> WindowVariantResult:
    try:
        selection = selector(events, **selector_kwargs)
    except WindowUnavailableError as exc:
        return WindowVariantResult(
            window_type=window_type,
            selection=None,
            features=None,
            unavailable_reason=str(exc),
        )

    features = calculate_scoped_price_features(
        selection.events,
        window_size=selection.event_count,
    )
    return WindowVariantResult(
        window_type=window_type,
        selection=selection,
        features=features,
        unavailable_reason=None,
    )


def compare_price_windows(
    events: Sequence[SessionScopedTickEvent],
    *,
    trade_count: int,
    clock_duration: timedelta,
    min_clock_events: int,
) -> PriceWindowComparison:
    """Compare trade-count and clock-time P features at the latest event.

    Both variants end at the same latest observed event. A variant may be
    unavailable because its warm-up or minimum-event requirements are not met;
    that absence is recorded rather than silently shortening its window.
    """
    stream = tuple(events)
    if not stream:
        raise ValueError("events cannot be empty")

    latest = stream[-1]
    if (
        latest.session_id is None
        or latest.calendar_version is None
        or latest.session_open_timestamp is None
        or latest.session_close_timestamp is None
    ):
        raise ValueError("latest event has no complete versioned session scope")

    trade_result = _evaluate_variant(
        "TRADE_COUNT",
        select_trade_count_window,
        stream,
        selector_kwargs={"window_size": trade_count},
    )
    clock_result = _evaluate_variant(
        "CLOCK_TIME",
        select_clock_time_window,
        stream,
        selector_kwargs={
            "duration": clock_duration,
            "min_events": min_clock_events,
        },
    )
    return PriceWindowComparison(
        decision_timestamp=latest.event.event_timestamp,
        symbol=latest.event.symbol,
        contract=latest.event.contract,
        session_id=latest.session_id,
        calendar_version=latest.calendar_version,
        trade_count=trade_result,
        clock_time=clock_result,
    )

"""Causal future-window extraction for target construction.

This module does not classify market states. It isolates future observations for
label builders while keeping them separate from point-in-time predictors.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from typing import Mapping

import pandas as pd


class HorizonKind(StrEnum):
    CLOCK_TIME = "CLOCK_TIME"
    TRADE_COUNT = "TRADE_COUNT"


class LabelWindowStatus(StrEnum):
    COMPLETE = "COMPLETE"
    CENSORED_COVERAGE = "CENSORED_COVERAGE"
    CENSORED_SESSION = "CENSORED_SESSION"
    NO_FUTURE_EVENTS = "NO_FUTURE_EVENTS"


@dataclass(frozen=True, slots=True)
class LabelHorizon:
    """Immutable horizon configuration; values are experiment parameters."""
    kind: HorizonKind
    value: int

    def __post_init__(self) -> None:
        if not isinstance(self.kind, HorizonKind):
            raise TypeError("kind must be HorizonKind")
        if isinstance(self.value, bool) or not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("horizon value must be a positive integer")
        if self.kind is HorizonKind.CLOCK_TIME and self.value < 1:
            raise ValueError("clock horizon must be at least one second")


@dataclass(frozen=True, slots=True)
class FutureLabelWindow:
    """Future-only observations and completeness metadata for one decision."""
    decision_timestamp: datetime
    horizon_start: datetime
    horizon_end: datetime
    horizon_kind: HorizonKind
    horizon_value: int
    session_id: str
    event_timestamps: tuple[datetime, ...]
    prices: tuple[float, ...]
    status: LabelWindowStatus
    observed_through: datetime | None

    @property
    def is_complete(self) -> bool:
        return self.status is LabelWindowStatus.COMPLETE


def _utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError(f"{field} must be timezone-aware")
    normalized = value.astimezone(timezone.utc)
    if value.utcoffset() != timedelta(0):
        raise ValueError(f"{field} must be expressed in UTC")
    return normalized


def build_future_label_window(
    events: pd.DataFrame,
    *,
    decision_timestamp: datetime,
    session_id: str,
    horizon: LabelHorizon,
    event_timestamp_column: str = "event_timestamp",
    price_column: str = "price",
    session_column: str = "session_id",
    session_coverage: Mapping[str, datetime] | None = None,
) -> FutureLabelWindow:
    """Extract (t, t+H] or the next N events for target construction only.

    For CLOCK_TIME, completeness requires an external session coverage
    attestation at or beyond the horizon end. For TRADE_COUNT, completeness
    requires N future events in the same session. This function does not prove
    that the upstream feed is complete or that its session identity is correct.
    """
    decision = _utc(decision_timestamp, "decision_timestamp")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id must be non-empty")
    if not isinstance(horizon, LabelHorizon):
        raise TypeError("horizon must be LabelHorizon")
    if not isinstance(events, pd.DataFrame):
        raise TypeError("events must be a pandas.DataFrame")
    required = {event_timestamp_column, price_column, session_column}
    missing = required.difference(events.columns)
    if missing:
        raise ValueError(f"events missing columns: {sorted(missing)}")
    if events.empty:
        raise ValueError("events cannot be empty")

    frame = events.loc[:, [event_timestamp_column, price_column, session_column]].copy()
    timestamps = []
    for value in frame[event_timestamp_column].tolist():
        timestamps.append(_utc(value, event_timestamp_column))
    frame[event_timestamp_column] = timestamps
    if frame[event_timestamp_column].is_monotonic_increasing is False:
        raise ValueError("events must be sorted by nondecreasing event timestamp")
    if frame[price_column].isna().any():
        raise ValueError("event prices cannot be missing")
    numeric_prices = pd.to_numeric(frame[price_column], errors="coerce")
    if numeric_prices.isna().any() or not numeric_prices.map(pd.notna).all():
        raise ValueError("event prices must be numeric")
    if not numeric_prices.map(lambda x: float("-inf") < float(x) < float("inf")).all():
        raise ValueError("event prices must be finite")
    if frame[session_column].isna().any():
        raise ValueError("session IDs cannot be missing")

    future = frame.loc[frame[event_timestamp_column] > decision].copy()
    if horizon.kind is HorizonKind.CLOCK_TIME:
        end = decision + timedelta(seconds=horizon.value)
        in_interval = future.loc[future[event_timestamp_column] <= end]
        other_session = in_interval.loc[in_interval[session_column] != session_id]
        selected = in_interval.loc[in_interval[session_column] == session_id]
        coverage_value = (session_coverage or {}).get(session_id)
        coverage = _utc(coverage_value, "session_coverage") if coverage_value is not None else None
        if not other_session.empty:
            status = LabelWindowStatus.CENSORED_SESSION
        elif coverage is None or coverage < end:
            status = LabelWindowStatus.CENSORED_COVERAGE
        elif selected.empty:
            status = LabelWindowStatus.NO_FUTURE_EVENTS
        else:
            status = LabelWindowStatus.COMPLETE
        horizon_end = end
    else:
        end = decision
        selected = future.head(horizon.value)
        foreign_positions = [
            position for position, value in enumerate(selected[session_column].tolist())
            if value != session_id
        ]
        crosses_session = bool(foreign_positions)
        if crosses_session:
            selected = selected.iloc[:foreign_positions[0]]
            status = LabelWindowStatus.CENSORED_SESSION
        elif len(selected) < horizon.value:
            status = LabelWindowStatus.NO_FUTURE_EVENTS
        else:
            status = LabelWindowStatus.COMPLETE
            end = selected.iloc[-1][event_timestamp_column]
        horizon_end = end

    out_times = tuple(selected[event_timestamp_column].tolist())
    out_prices = tuple(float(value) for value in selected[price_column].tolist())
    return FutureLabelWindow(
        decision_timestamp=decision,
        horizon_start=decision,
        horizon_end=horizon_end,
        horizon_kind=horizon.kind,
        horizon_value=horizon.value,
        session_id=session_id,
        event_timestamps=out_times,
        prices=out_prices,
        status=status,
        observed_through=coverage if horizon.kind is HorizonKind.CLOCK_TIME else (
            out_times[-1] if out_times else None
        ),
    )

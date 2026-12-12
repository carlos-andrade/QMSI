"""Descriptive aggregation of paired price-window comparisons.

This module summarizes only the decision timestamps supplied by the caller.
It does not choose a sampling cadence or perform statistical inference.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import fsum
from statistics import median, pstdev
from typing import Sequence

from qmsi.channels.window_comparison import (
    PriceWindowComparison,
    WindowVariantResult,
)


@dataclass(frozen=True, slots=True)
class FeatureDistribution:
    """Descriptive distribution for one numeric field over available windows."""

    field: str
    count: int
    mean: float
    median: float
    population_std: float


@dataclass(frozen=True, slots=True)
class WindowVariantSummary:
    """Coverage, rejection reasons, and feature distributions for one variant."""

    window_type: str
    decision_count: int
    available_count: int
    coverage: float
    unavailable_reasons: tuple[tuple[str, int], ...]
    distributions: tuple[FeatureDistribution, ...]


@dataclass(frozen=True, slots=True)
class SessionWindowEvaluation:
    """Descriptive paired-window summary for one session and contract."""

    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    first_decision_timestamp: datetime
    last_decision_timestamp: datetime
    decision_count: int
    trade_count: WindowVariantSummary
    clock_time: WindowVariantSummary


def _summarize_variant(
    window_type: str,
    comparisons: tuple[PriceWindowComparison, ...],
    results: Sequence[WindowVariantResult],
) -> WindowVariantSummary:
    available = [result for result in results if result.available]
    unavailable: dict[str, int] = {}
    for result in results:
        if result.available:
            continue
        reason = result.unavailable_reason or "unspecified unavailability"
        unavailable[reason] = unavailable.get(reason, 0) + 1

    values: dict[str, list[float]] = {
        "event_count": [],
        "observed_duration_seconds": [],
        "signed_efficiency": [],
        "directional_efficiency": [],
        "log_return": [],
        "realized_variation": [],
        "zero_change_count": [],
    }
    for result in available:
        selection = result.selection
        features = result.features
        if selection is None or features is None:
            raise ValueError("available window result is missing selection/features")
        values["event_count"].append(float(selection.event_count))
        values["observed_duration_seconds"].append(
            selection.observed_duration_seconds
        )
        values["signed_efficiency"].append(features.signed_efficiency)
        values["directional_efficiency"].append(features.directional_efficiency)
        values["log_return"].append(features.log_return)
        values["realized_variation"].append(features.realized_variation)
        values["zero_change_count"].append(float(features.zero_change_count))

    distributions = []
    for field, observations in values.items():
        if not observations:
            continue
        distributions.append(
            FeatureDistribution(
                field=field,
                count=len(observations),
                mean=fsum(observations) / len(observations),
                median=float(median(observations)),
                population_std=float(pstdev(observations)),
            )
        )

    decision_count = len(comparisons)
    return WindowVariantSummary(
        window_type=window_type,
        decision_count=decision_count,
        available_count=len(available),
        coverage=len(available) / decision_count,
        unavailable_reasons=tuple(sorted(unavailable.items())),
        distributions=tuple(distributions),
    )


def evaluate_session_windows(
    comparisons: Sequence[PriceWindowComparison],
) -> SessionWindowEvaluation:
    """Aggregate caller-selected decision points for one session/contract.

    Decision timestamps must be strictly increasing. The function does not
    infer missing decisions, resample, or claim independence between windows.
    """
    rows = tuple(comparisons)
    if not rows:
        raise ValueError("comparisons cannot be empty")

    first = rows[0]
    identity = (
        first.symbol,
        first.contract,
        first.session_id,
        first.calendar_version,
    )
    previous_timestamp = None
    for row in rows:
        row_identity = (
            row.symbol,
            row.contract,
            row.session_id,
            row.calendar_version,
        )
        if row_identity != identity:
            raise ValueError("evaluation cannot mix sessions, contracts or calendars")
        if previous_timestamp is not None:
            if row.decision_timestamp <= previous_timestamp:
                raise ValueError(
                    "decision timestamps must be strictly increasing"
                )
        previous_timestamp = row.decision_timestamp

    return SessionWindowEvaluation(
        symbol=first.symbol,
        contract=first.contract,
        session_id=first.session_id,
        calendar_version=first.calendar_version,
        first_decision_timestamp=first.decision_timestamp,
        last_decision_timestamp=rows[-1].decision_timestamp,
        decision_count=len(rows),
        trade_count=_summarize_variant(
            "TRADE_COUNT", rows, [row.trade_count for row in rows]
        ),
        clock_time=_summarize_variant(
            "CLOCK_TIME", rows, [row.clock_time for row in rows]
        ),
    )

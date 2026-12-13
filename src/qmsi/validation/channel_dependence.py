"""Pairwise dependence diagnostics for synchronized channel features.

The output is descriptive. It deliberately omits p-values because intraday
observations are serially dependent and overlapping windows invalidate naive
independence assumptions.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import pandas as pd
from pandas.api.types import is_numeric_dtype


@dataclass(frozen=True, slots=True)
class PairwiseDependence:
    """Descriptive dependence for two features at shared decision timestamps."""

    feature_a: str
    feature_b: str
    observations: int
    coverage: float
    pearson: float | None
    spearman: float | None
    status: str


def calculate_pairwise_dependence(
    features: pd.DataFrame,
    *,
    min_observations: int = 30,
) -> tuple[PairwiseDependence, ...]:
    """Calculate pairwise Pearson and Spearman correlations.

    Each row must represent the same causal decision timestamp for all
    columns. Missing values are handled pairwise and coverage is reported.
    The index must be a unique, increasing, timezone-aware DatetimeIndex.
    Infinite values, duplicate feature names, and nonnumeric columns are
    rejected. A constant or insufficient pair returns null correlations.

    min_observations is only a computational guard. It is not a claim that
    the sample is statistically sufficient. No p-values or causal claims are
    produced; time dependence, overlapping windows, regime shifts and
    multiple comparisons require separate treatment.
    """
    if not isinstance(features, pd.DataFrame):
        raise TypeError("features must be a pandas DataFrame")
    if isinstance(min_observations, bool) or not isinstance(min_observations, int):
        raise TypeError("min_observations must be an integer")
    if min_observations < 3:
        raise ValueError("min_observations must be at least 3")
    if features.empty:
        raise ValueError("features cannot be empty")
    if not isinstance(features.index, pd.DatetimeIndex):
        raise TypeError("features index must be a DatetimeIndex")
    if features.index.tz is None:
        raise ValueError("decision timestamps must be timezone-aware")
    if str(features.index.tz) != "UTC":
        raise ValueError("decision timestamps must be normalized to UTC")
    if not features.index.is_monotonic_increasing:
        raise ValueError("decision timestamps must be increasing")
    if not features.index.is_unique:
        raise ValueError("decision timestamps must be unique")
    if features.columns.has_duplicates:
        raise ValueError("feature names must be unique")
    if len(features.columns) < 2:
        raise ValueError("at least two feature columns are required")

    for name, series in features.items():
        if not is_numeric_dtype(series.dtype):
            raise TypeError(f"feature {name!r} must be numeric")
        if series.dropna().map(lambda value: not math.isfinite(float(value))).any():
            raise ValueError(f"feature {name!r} contains infinite values")

    results: list[PairwiseDependence] = []
    names = list(features.columns)
    total_rows = len(features)
    for left_index, name_a in enumerate(names):
        for name_b in names[left_index + 1:]:
            paired = features[[name_a, name_b]].dropna()
            count = len(paired)
            coverage = count / total_rows
            if count < min_observations:
                results.append(PairwiseDependence(
                    name_a, name_b, count, coverage, None, None,
                    "INSUFFICIENT_OBSERVATIONS",
                ))
                continue
            if paired[name_a].nunique() < 2 or paired[name_b].nunique() < 2:
                results.append(PairwiseDependence(
                    name_a, name_b, count, coverage, None, None,
                    "CONSTANT_FEATURE",
                ))
                continue

            pearson = float(paired[name_a].corr(paired[name_b], method="pearson"))
            # Spearman is Pearson correlation over average ranks. This avoids
            # pandas' optional SciPy dependency and handles tied ranks.
            rank_a = paired[name_a].rank(method="average")
            rank_b = paired[name_b].rank(method="average")
            spearman = float(rank_a.corr(rank_b, method="pearson"))
            if not math.isfinite(pearson) or not math.isfinite(spearman):
                raise ArithmeticError("correlation calculation produced non-finite output")
            results.append(PairwiseDependence(
                name_a, name_b, count, coverage, pearson, spearman, "OK"
            ))
    return tuple(results)

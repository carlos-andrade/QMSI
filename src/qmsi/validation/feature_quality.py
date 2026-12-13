"""Descriptive feature-quality audit; no automatic feature selection."""
from __future__ import annotations

from dataclasses import dataclass
import math

import pandas as pd

from qmsi.validation.feature_transform import FeatureRegistry


@dataclass(frozen=True, slots=True)
class FeatureQuality:
    """Descriptive quality statistics for one registered feature."""

    feature_id: str
    source_column: str
    total_observations: int
    observed_observations: int
    missing_observations: int
    missing_rate: float
    unique_observations: int
    median: float | None
    q1: float | None
    q3: float | None
    iqr: float | None
    status: str


def audit_feature_frame(
    frame: pd.DataFrame,
    registry: FeatureRegistry,
) -> tuple[FeatureQuality, ...]:
    """Describe coverage and distribution without imposing arbitrary cutoffs.

    Missing registered columns are counted as entirely missing. Non-numeric
    non-null values, booleans and infinities are rejected rather than coerced.
    The function does not infer a feature's usefulness or approve its inclusion.
    """
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas.DataFrame")
    if not isinstance(registry, FeatureRegistry):
        raise TypeError("registry must be a FeatureRegistry")
    if frame.columns.has_duplicates:
        raise ValueError("frame columns must be unique")
    if frame.empty:
        raise ValueError("frame cannot be empty")

    results: list[FeatureQuality] = []
    total = len(frame)
    for spec in registry.features:
        if spec.source_column not in frame.columns:
            values = pd.Series(float("nan"), index=frame.index, dtype="float64")
        else:
            raw = frame[spec.source_column]
            if raw.dropna().map(lambda value: isinstance(value, bool)).any():
                raise TypeError(f"feature {spec.source_column!r} cannot contain booleans")
            converted = pd.to_numeric(raw, errors="coerce")
            if (raw.notna() & converted.isna()).any():
                raise ValueError(f"feature {spec.source_column!r} contains non-numeric values")
            values = converted.astype("float64")
            if not values.dropna().map(math.isfinite).all():
                raise ValueError(f"feature {spec.source_column!r} contains infinite values")

        observed = values.dropna()
        count = len(observed)
        unique = int(observed.nunique())
        if count == 0:
            status = "NO_OBSERVATIONS"
            median = q1 = q3 = iqr = None
        else:
            median = float(observed.median())
            q1 = float(observed.quantile(0.25))
            q3 = float(observed.quantile(0.75))
            iqr = q3 - q1
            status = "CONSTANT" if unique == 1 else "VARIABLE"

        missing = total - count
        results.append(FeatureQuality(
            feature_id=spec.feature_id,
            source_column=spec.source_column,
            total_observations=total,
            observed_observations=count,
            missing_observations=missing,
            missing_rate=missing / total,
            unique_observations=unique,
            median=median,
            q1=q1,
            q3=q3,
            iqr=iqr,
            status=status,
        ))
    return tuple(results)

"""Versioned feature registry and train-only robust transformation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

import numpy as np
import pandas as pd

_ALLOWED_CHANNELS = frozenset({"P", "F", "V", "L", "R"})
_ALLOWED_WINDOWS = frozenset({"TRADE_COUNT", "CLOCK_TIME", "SESSION_CUMULATIVE"})


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    """Immutable metadata for one numeric input feature."""
    feature_id: str
    source_column: str
    channel: str
    unit: str
    window_kind: str
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        for name in ("feature_id", "source_column", "unit", "version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.channel not in _ALLOWED_CHANNELS:
            raise ValueError("channel must be one of P, F, V, L, R")
        if self.window_kind not in _ALLOWED_WINDOWS:
            raise ValueError("unsupported window_kind")


@dataclass(frozen=True, slots=True)
class FeatureRegistry:
    """Ordered, versioned feature schema."""
    features: tuple[FeatureSpec, ...]
    registry_version: str

    def __post_init__(self) -> None:
        if not isinstance(self.registry_version, str) or not self.registry_version.strip():
            raise ValueError("registry_version must be non-empty")
        if not self.features:
            raise ValueError("registry must contain at least one feature")
        ids = [item.feature_id for item in self.features]
        columns = [item.source_column for item in self.features]
        if len(ids) != len(set(ids)):
            raise ValueError("feature_id values must be unique")
        if len(columns) != len(set(columns)):
            raise ValueError("source_column values must be unique")

    @classmethod
    def from_features(cls, features: Iterable[FeatureSpec], *, registry_version: str):
        return cls(tuple(features), registry_version)


@dataclass(frozen=True, slots=True)
class _Scale:
    median: float
    scale: float
    observations: int


class FeatureTransformer:
    """Median/IQR scaler fitted on training data only, with missingness masks."""

    def __init__(self, registry: FeatureRegistry, *, min_observations: int = 2):
        if isinstance(min_observations, bool) or not isinstance(min_observations, int) or min_observations < 2:
            raise ValueError("min_observations must be an integer >= 2")
        self.registry = registry
        self.min_observations = min_observations
        self._scales: dict[str, _Scale] | None = None

    @property
    def is_fitted(self) -> bool:
        return self._scales is not None

    @property
    def fitted_parameters(self) -> Mapping[str, Mapping[str, float | int]]:
        if self._scales is None:
            raise RuntimeError("transformer is not fitted")
        return {
            key: {"median": value.median, "scale": value.scale,
                  "observations": value.observations}
            for key, value in self._scales.items()
        }

    def _column(self, frame: pd.DataFrame, column: str) -> pd.Series:
        if column not in frame.columns:
            return pd.Series(np.nan, index=frame.index, dtype="float64")
        raw = frame[column]
        converted = pd.to_numeric(raw, errors="coerce")
        if (raw.notna() & converted.isna()).any():
            raise ValueError(f"feature {column!r} contains non-numeric values")
        values = converted.astype("float64")
        if np.isinf(values.to_numpy()).any():
            raise ValueError(f"feature {column!r} contains infinite values")
        return values

    def fit(self, training_frame: pd.DataFrame) -> "FeatureTransformer":
        """Estimate robust location/scale from training rows only."""
        if not isinstance(training_frame, pd.DataFrame):
            raise TypeError("training_frame must be a pandas.DataFrame")
        if training_frame.empty:
            raise ValueError("training_frame cannot be empty")
        fitted: dict[str, _Scale] = {}
        for spec in self.registry.features:
            values = self._column(training_frame, spec.source_column).dropna()
            if len(values) < self.min_observations:
                raise ValueError(
                    f"{spec.feature_id}: requires at least {self.min_observations} "
                    "non-missing training observations"
                )
            median = float(values.median())
            q1, q3 = (float(values.quantile(q)) for q in (0.25, 0.75))
            scale = q3 - q1
            if not np.isfinite(scale) or scale <= 0.0:
                raise ValueError(
                    f"{spec.feature_id}: training IQR is zero or invalid; "
                    "feature cannot be robustly scaled"
                )
            fitted[spec.feature_id] = _Scale(median, float(scale), int(len(values)))
        self._scales = fitted
        return self

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Apply frozen training parameters; preserve missingness explicitly."""
        if not isinstance(frame, pd.DataFrame):
            raise TypeError("frame must be a pandas.DataFrame")
        if self._scales is None:
            raise RuntimeError("fit must be called before transform")
        output: dict[str, pd.Series] = {}
        for spec in self.registry.features:
            values = self._column(frame, spec.source_column)
            params = self._scales[spec.feature_id]
            output[spec.feature_id] = (values - params.median) / params.scale
            output[f"{spec.feature_id}__missing"] = values.isna().astype("int8")
        return pd.DataFrame(output, index=frame.index)

    def fit_transform(self, training_frame: pd.DataFrame) -> pd.DataFrame:
        """Fit on the supplied training frame and transform that same frame."""
        return self.fit(training_frame).transform(training_frame)

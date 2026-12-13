"""Registry-aware dependence report for QMSI channel features."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from qmsi.validation.channel_dependence import calculate_pairwise_dependence
from qmsi.validation.feature_transform import FeatureRegistry


@dataclass(frozen=True, slots=True)
class RegisteredPairDependence:
    """Pairwise dependence annotated with channel and window metadata."""

    feature_a: str
    feature_b: str
    channel_a: str
    channel_b: str
    window_a: str
    window_b: str
    same_channel: bool
    same_window_kind: bool
    observations: int
    coverage: float
    pearson: float | None
    spearman: float | None
    status: str


def audit_registered_channel_dependence(
    frame: pd.DataFrame,
    registry: FeatureRegistry,
    *,
    min_observations: int = 30,
) -> tuple[RegisteredPairDependence, ...]:
    """Calculate pairwise associations and annotate their channel provenance.

    A matching window_kind means only that the declared window classes match.
    It does not prove equal window length, equal event set, or equal exposure.
    No p-values, feature ranking, automatic pruning, or causal claims are made.
    """
    if not isinstance(registry, FeatureRegistry):
        raise TypeError("registry must be a FeatureRegistry")
    spec_by_column = {item.source_column: item for item in registry.features}
    selected_columns = [
        item.source_column for item in registry.features
        if item.source_column in frame.columns
    ]
    if len(selected_columns) < 2:
        raise ValueError("at least two registered feature columns must be present")
    pairs = calculate_pairwise_dependence(
        frame.loc[:, selected_columns],
        min_observations=min_observations,
    )
    results = []
    for pair in pairs:
        left = spec_by_column[pair.feature_a]
        right = spec_by_column[pair.feature_b]
        results.append(RegisteredPairDependence(
            feature_a=pair.feature_a,
            feature_b=pair.feature_b,
            channel_a=left.channel,
            channel_b=right.channel,
            window_a=left.window_kind,
            window_b=right.window_kind,
            same_channel=left.channel == right.channel,
            same_window_kind=left.window_kind == right.window_kind,
            observations=pair.observations,
            coverage=pair.coverage,
            pearson=pair.pearson,
            spearman=pair.spearman,
            status=pair.status,
        ))
    return tuple(results)

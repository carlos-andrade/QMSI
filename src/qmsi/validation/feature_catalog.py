"""Default, source-aligned feature catalog for QMSI channel outputs.

The catalog names only numeric fields emitted by the current channel dataclasses
and flattened by SynchronizedSnapshot. It does not imply predictive value.
"""
from __future__ import annotations

from qmsi.validation.feature_transform import FeatureRegistry, FeatureSpec


def default_channel_feature_registry() -> FeatureRegistry:
    """Return the versioned candidate catalog for P/F/V/L/R V1."""
    definitions = (
        ("p.net_displacement", "P.net_displacement", "P", "price_points", "TRADE_COUNT"),
        ("p.path_length", "P.path_length", "P", "price_points", "TRADE_COUNT"),
        ("p.signed_efficiency", "P.signed_efficiency", "P", "ratio", "TRADE_COUNT"),
        ("p.directional_efficiency", "P.directional_efficiency", "P", "ratio", "TRADE_COUNT"),
        ("p.log_return", "P.log_return", "P", "log_return_dimensionless", "TRADE_COUNT"),
        ("p.realized_variation", "P.realized_variation", "P", "squared_log_return", "TRADE_COUNT"),
        ("p.zero_change_count", "P.zero_change_count", "P", "trade_count", "TRADE_COUNT"),
        ("f.buy_quantity", "F.buy_quantity", "F", "source_quantity_unit", "TRADE_COUNT"),
        ("f.sell_quantity", "F.sell_quantity", "F", "source_quantity_unit", "TRADE_COUNT"),
        ("f.unknown_quantity", "F.unknown_quantity", "F", "source_quantity_unit", "TRADE_COUNT"),
        ("f.signed_quantity", "F.signed_quantity", "F", "source_quantity_unit", "TRADE_COUNT"),
        ("f.signed_imbalance_classified", "F.signed_imbalance_classified", "F", "ratio_or_missing", "TRADE_COUNT"),
        ("f.aggressor_coverage", "F.aggressor_coverage", "F", "ratio", "TRADE_COUNT"),
        ("f.unknown_quantity_share", "F.unknown_quantity_share", "F", "ratio", "TRADE_COUNT"),
        ("v.total_quantity", "V.total_quantity", "V", "source_quantity_unit", "TRADE_COUNT"),
        ("v.mean_trade_quantity", "V.mean_trade_quantity", "V", "source_quantity_unit_per_trade", "TRADE_COUNT"),
        ("v.median_trade_quantity", "V.median_trade_quantity", "V", "source_quantity_unit_per_trade", "TRADE_COUNT"),
        ("v.max_trade_quantity", "V.max_trade_quantity", "V", "source_quantity_unit_per_trade", "TRADE_COUNT"),
        ("v.largest_trade_share", "V.largest_trade_share", "V", "ratio", "TRADE_COUNT"),
        ("v.quantity_hhi", "V.quantity_hhi", "V", "concentration_index", "TRADE_COUNT"),
        ("l.distance_from_vwap", "L.distance_from_vwap", "L", "price_points", "SESSION_CUMULATIVE"),
        ("l.relative_distance_ratio", "L.relative_distance_ratio", "L", "ratio", "SESSION_CUMULATIVE"),
        ("r.downside_semivariance", "R.downside_semivariance", "R", "squared_log_return", "CLOCK_TIME"),
        ("r.upside_semivariance", "R.upside_semivariance", "R", "squared_log_return", "CLOCK_TIME"),
        ("r.downside_share", "R.downside_share", "R", "ratio_or_missing", "CLOCK_TIME"),
        ("r.maximum_drawdown", "R.maximum_drawdown", "R", "ratio", "CLOCK_TIME"),
        ("r.maximum_absolute_log_return", "R.maximum_absolute_log_return", "R", "absolute_log_return", "CLOCK_TIME"),
    )
    specs = tuple(
        FeatureSpec(feature_id, source_column, channel, unit, window_kind)
        for feature_id, source_column, channel, unit, window_kind in definitions
    )
    return FeatureRegistry.from_features(specs, registry_version="qmsi-channel-features-v1")

import numpy as np
import pandas as pd
import pytest

from qmsi.validation.feature_transform import FeatureRegistry, FeatureSpec, FeatureTransformer


def registry():
    return FeatureRegistry.from_features([
        FeatureSpec("p.return", "P.return", "P", "log_return", "TRADE_COUNT"),
        FeatureSpec("f.imbalance", "F.imbalance", "F", "ratio", "TRADE_COUNT"),
    ], registry_version="test-v1")


def sample():
    return pd.DataFrame({
        "P.return": [-2.0, -1.0, 1.0, 2.0],
        "F.imbalance": [-0.8, -0.2, 0.2, 0.8],
    })


def test_fit_uses_training_only_and_transform_keeps_index():
    transformer = FeatureTransformer(registry()).fit(sample())
    result = transformer.transform(pd.DataFrame(
        {"P.return": [100.0], "F.imbalance": [None]}, index=[99]))
    assert transformer.fitted_parameters["p.return"]["median"] == 0.0
    assert transformer.fitted_parameters["p.return"]["scale"] == 2.5
    assert result.index.tolist() == [99]
    assert result.loc[99, "p.return"] == 40.0
    assert result.loc[99, "f.imbalance__missing"] == 1
    assert np.isnan(result.loc[99, "f.imbalance"])


def test_absent_column_is_missing_not_zero():
    result = FeatureTransformer(registry()).fit(sample()).transform(
        pd.DataFrame({"P.return": [0.5]}))
    assert np.isnan(result.loc[0, "f.imbalance"])
    assert result.loc[0, "f.imbalance__missing"] == 1


def test_rejects_non_numeric_and_infinite_values():
    transformer = FeatureTransformer(registry()).fit(sample())
    with pytest.raises(ValueError, match="non-numeric"):
        transformer.transform(pd.DataFrame({"P.return": ["bad"], "F.imbalance": [0.0]}))
    with pytest.raises(ValueError, match="infinite"):
        transformer.transform(pd.DataFrame({"P.return": [np.inf], "F.imbalance": [0.0]}))


def test_rejects_zero_iqr_and_insufficient_observations():
    frame = sample()
    frame["P.return"] = 1.0
    with pytest.raises(ValueError, match="IQR is zero"):
        FeatureTransformer(registry()).fit(frame)
    frame = sample()
    frame["P.return"] = [1.0, None, None, None]
    with pytest.raises(ValueError, match="at least 2"):
        FeatureTransformer(registry()).fit(frame)


def test_registry_rejects_duplicate_feature_ids():
    first = FeatureSpec("p.x", "P.x", "P", "unit", "TRADE_COUNT")
    second = FeatureSpec("p.x", "P.y", "P", "unit", "TRADE_COUNT")
    with pytest.raises(ValueError, match="feature_id"):
        FeatureRegistry((first, second), "v1")


def test_registry_rejects_duplicate_source_columns():
    first = FeatureSpec("p.x", "P.x", "P", "unit", "TRADE_COUNT")
    second = FeatureSpec("p.y", "P.x", "P", "unit", "TRADE_COUNT")
    with pytest.raises(ValueError, match="source_column"):
        FeatureRegistry((first, second), "v1")


def test_requires_fit_and_nonempty_training_frame():
    transformer = FeatureTransformer(registry())
    with pytest.raises(RuntimeError, match="fit"):
        transformer.transform(pd.DataFrame())
    with pytest.raises(ValueError, match="cannot be empty"):
        transformer.fit(pd.DataFrame())


def test_rejects_invalid_channel_and_window():
    with pytest.raises(ValueError, match="channel"):
        FeatureSpec("x", "P.x", "X", "unit", "TRADE_COUNT")
    with pytest.raises(ValueError, match="window_kind"):
        FeatureSpec("x", "P.x", "P", "unit", "MIXED")

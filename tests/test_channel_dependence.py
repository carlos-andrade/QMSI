from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from qmsi.validation.channel_dependence import calculate_pairwise_dependence


def frame(data, *, tz=timezone.utc):
    index = pd.date_range(
        datetime(2026, 12, 1, tzinfo=tz),
        periods=len(next(iter(data.values()))),
        freq="min",
    )
    return pd.DataFrame(data, index=index)


def test_reports_pearson_and_spearman_for_shared_timestamps():
    result = calculate_pairwise_dependence(frame({
        "price_efficiency": [1, 2, 3, 4, 5],
        "risk_drawdown": [5, 4, 3, 2, 1],
    }), min_observations=3)
    assert len(result) == 1
    pair = result[0]
    assert pair.observations == 5
    assert pair.coverage == 1
    assert pair.pearson == pytest.approx(-1)
    assert pair.spearman == pytest.approx(-1)
    assert pair.status == "OK"


def test_pairwise_missingness_is_reported_as_coverage():
    result = calculate_pairwise_dependence(frame({
        "flow_imbalance": [1, 2, None, 4, 5],
        "volume_hhi": [2, None, 3, 4, 5],
    }), min_observations=3)
    pair = result[0]
    assert pair.observations == 3
    assert pair.coverage == pytest.approx(0.6)
    assert pair.status == "OK"


def test_insufficient_observations_returns_null_correlations():
    result = calculate_pairwise_dependence(frame({
        "a": [1, 2, 3, 4],
        "b": [4, 3, 2, 1],
    }), min_observations=5)
    assert result[0].pearson is None
    assert result[0].spearman is None
    assert result[0].status == "INSUFFICIENT_OBSERVATIONS"


def test_constant_feature_returns_null_correlations():
    result = calculate_pairwise_dependence(frame({
        "a": [1, 1, 1, 1],
        "b": [4, 3, 2, 1],
    }), min_observations=3)
    assert result[0].status == "CONSTANT_FEATURE"
    assert result[0].pearson is None


def test_rejects_naive_or_ambiguous_decision_index():
    data = pd.DataFrame({
        "a": [1, 2, 3],
        "b": [3, 2, 1],
    }, index=pd.date_range("2026-12-01", periods=3, freq="min"))
    with pytest.raises(ValueError, match="timezone-aware"):
        calculate_pairwise_dependence(data)


def test_rejects_duplicate_decision_timestamps():
    index = pd.DatetimeIndex([
        datetime(2026, 12, 1, tzinfo=timezone.utc),
        datetime(2026, 12, 1, tzinfo=timezone.utc),
        datetime(2026, 12, 1, 0, 2, tzinfo=timezone.utc),
    ])
    data = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1]}, index=index)
    with pytest.raises(ValueError, match="unique"):
        calculate_pairwise_dependence(data)


def test_rejects_non_monotonic_decision_timestamps():
    index = pd.DatetimeIndex([
        datetime(2026, 12, 1, 0, 1, tzinfo=timezone.utc),
        datetime(2026, 12, 1, tzinfo=timezone.utc),
        datetime(2026, 12, 1, 0, 2, tzinfo=timezone.utc),
    ])
    data = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1]}, index=index)
    with pytest.raises(ValueError, match="increasing"):
        calculate_pairwise_dependence(data)


def test_rejects_infinite_values():
    data = frame({"a": [1, 2, float("inf")], "b": [3, 2, 1]})
    with pytest.raises(ValueError, match="infinite"):
        calculate_pairwise_dependence(data)


def test_rejects_nonnumeric_features():
    data = frame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    with pytest.raises(TypeError, match="numeric"):
        calculate_pairwise_dependence(data)


def test_requires_at_least_two_features():
    data = frame({"a": [1, 2, 3]})
    with pytest.raises(ValueError, match="at least two"):
        calculate_pairwise_dependence(data)


def test_rejects_too_small_minimum():
    data = frame({"a": [1, 2, 3], "b": [3, 2, 1]})
    with pytest.raises(ValueError, match="at least 3"):
        calculate_pairwise_dependence(data, min_observations=2)


def test_rejects_non_utc_decision_timestamps():
    index = pd.date_range(
        datetime(2026, 12, 1, tzinfo=timezone(timedelta(hours=-3))),
        periods=3,
        freq="min",
    )
    data = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1]}, index=index)
    with pytest.raises(ValueError, match="normalized to UTC"):
        calculate_pairwise_dependence(data)


def test_spearman_uses_average_ranks_for_ties():
    result = calculate_pairwise_dependence(frame({
        "a": [1, 1, 2, 3],
        "b": [1, 2, 2, 3],
    }), min_observations=3)
    assert result[0].spearman == pytest.approx(5 / 6)

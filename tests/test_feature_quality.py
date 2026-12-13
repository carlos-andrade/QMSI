import numpy as np
import pandas as pd
import pytest

from qmsi.validation.feature_catalog import default_channel_feature_registry
from qmsi.validation.feature_quality import audit_feature_frame


def test_audit_reports_coverage_missingness_and_distribution():
    registry = default_channel_feature_registry()
    frame = pd.DataFrame({
        "P.net_displacement": [1.0, None, 3.0, 5.0],
        "F.signed_imbalance_classified": [None, None, None, None],
        "V.total_quantity": [2.0, 2.0, 2.0, 2.0],
    })
    report = {item.source_column: item for item in audit_feature_frame(frame, registry)}
    p = report["P.net_displacement"]
    assert p.observed_observations == 3
    assert p.missing_observations == 1
    assert p.missing_rate == 0.25
    assert p.status == "VARIABLE"
    assert p.iqr is not None
    assert report["F.signed_imbalance_classified"].status == "NO_OBSERVATIONS"
    assert report["F.signed_imbalance_classified"].missing_rate == 1.0
    assert report["V.total_quantity"].status == "CONSTANT"


def test_absent_column_is_reported_as_fully_missing_not_zero():
    report = audit_feature_frame(
        pd.DataFrame({"P.net_displacement": [1.0, 2.0]}),
        default_channel_feature_registry(),
    )
    by_column = {item.source_column: item for item in report}
    assert by_column["F.buy_quantity"].observed_observations == 0
    assert by_column["F.buy_quantity"].missing_rate == 1.0
    assert by_column["F.buy_quantity"].median is None


@pytest.mark.parametrize("bad", [[True, False], [1.0, np.inf], ["bad", 1.0]])
def test_audit_rejects_invalid_values(bad):
    frame = pd.DataFrame({"P.net_displacement": bad})
    with pytest.raises((TypeError, ValueError)):
        audit_feature_frame(frame, default_channel_feature_registry())


def test_audit_rejects_duplicate_columns_and_empty_frame():
    registry = default_channel_feature_registry()
    duplicate = pd.DataFrame([[1.0, 2.0]], columns=["P.net_displacement", "P.net_displacement"])
    with pytest.raises(ValueError, match="unique"):
        audit_feature_frame(duplicate, registry)
    with pytest.raises(ValueError, match="empty"):
        audit_feature_frame(pd.DataFrame(), registry)

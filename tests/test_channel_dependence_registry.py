from datetime import datetime, timezone

import pandas as pd
import pytest

from qmsi.validation.channel_dependence_registry import audit_registered_channel_dependence
from qmsi.validation.feature_catalog import default_channel_feature_registry


def test_registry_aware_dependence_adds_channel_and_window_metadata():
    index = pd.date_range(datetime(2026, 12, 1, tzinfo=timezone.utc), periods=40, freq="min")
    x = list(range(40))
    frame = pd.DataFrame({
        "P.net_displacement": x,
        "P.path_length": [value + 1 for value in x],
        "F.buy_quantity": list(reversed(x)),
        "R.downside_share": [value % 5 for value in x],
    }, index=index)
    pairs = audit_registered_channel_dependence(frame, default_channel_feature_registry(), min_observations=30)
    by_pair = {(item.feature_a, item.feature_b): item for item in pairs}
    pp = by_pair[("P.net_displacement", "P.path_length")]
    assert pp.same_channel is True
    assert pp.same_window_kind is True
    assert pp.channel_a == pp.channel_b == "P"
    pf = by_pair[("P.net_displacement", "F.buy_quantity")]
    assert pf.same_channel is False
    assert pf.same_window_kind is True
    pr = by_pair[("P.net_displacement", "R.downside_share")]
    assert pr.same_window_kind is False


def test_registry_aware_dependence_requires_two_present_registered_features():
    index = pd.date_range(datetime(2026, 12, 1, tzinfo=timezone.utc), periods=5, freq="min")
    frame = pd.DataFrame({"P.net_displacement": range(5)}, index=index)
    with pytest.raises(ValueError, match="at least two"):
        audit_registered_channel_dependence(frame, default_channel_feature_registry(), min_observations=3)

import pandas as pd

from qmsi.validation.feature_catalog import default_channel_feature_registry


def test_default_catalog_covers_all_five_channels_and_flattened_names():
    registry = default_channel_feature_registry()
    assert registry.registry_version == "qmsi-channel-features-v1"
    assert {item.channel for item in registry.features} == {"P", "F", "V", "L", "R"}
    assert len({item.feature_id for item in registry.features}) == len(registry.features)
    assert len({item.source_column for item in registry.features}) == len(registry.features)
    assert all(item.source_column.startswith(f"{item.channel}.") for item in registry.features)


def test_catalog_preserves_distinct_channel_windows():
    registry = default_channel_feature_registry()
    windows = {item.channel: item.window_kind for item in registry.features}
    assert windows == {
        "P": "TRADE_COUNT", "F": "TRADE_COUNT", "V": "TRADE_COUNT",
        "L": "SESSION_CUMULATIVE", "R": "CLOCK_TIME",
    }


def test_catalog_is_compatible_with_snapshot_flattened_column_names():
    registry = default_channel_feature_registry()
    frame = pd.DataFrame(columns=[item.source_column for item in registry.features])
    assert set(frame.columns) == {item.source_column for item in registry.features}

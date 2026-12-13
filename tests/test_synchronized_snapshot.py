from datetime import datetime, timedelta, timezone

import math
import pytest

from qmsi.validation.synchronized_snapshot import (
    ChannelSnapshot, SnapshotStatus, SynchronizedSnapshot, WindowKind,
    snapshots_to_frame,
)

UTC = timezone.utc
T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def channel(name="P", *, decision=T0, event=T0, receive=T0,
            source="B3_SAMPLE", symbol="WIN", contract="WINZ26",
            session="2026-12-01", calendar="B3-v1", status=SnapshotStatus.AVAILABLE,
            features=None, window_kind=WindowKind.TRADE_COUNT):
    return ChannelSnapshot(
        channel=name, decision_timestamp=decision,
        last_event_timestamp=(None if status is SnapshotStatus.UNAVAILABLE else event),
        last_receive_timestamp=(None if status is SnapshotStatus.UNAVAILABLE else receive),
        source_id=source, symbol=symbol, contract=contract, session_id=session,
        calendar_version=calendar, window_kind=window_kind,
        window_start=decision - timedelta(minutes=5), window_end=decision,
        event_count=5 if status is SnapshotStatus.AVAILABLE else 0,
        parameters_hash="sha256:fixture",
        features={"return": 0.1} if features is None and status is SnapshotStatus.AVAILABLE
        else (features or {}),
        status=status,
    )


def sync(*items, decision=None):
    if decision is None:
        decision = items[0].decision_timestamp
    return SynchronizedSnapshot(decision, "WIN", "WINZ26", "B3_SAMPLE",
                                "2026-12-01", "B3-v1", tuple(items))


def test_utc_normalization_and_feature_flattening():
    s = sync(channel("P"), channel("V", features={"hhi": 0.4}))
    frame = snapshots_to_frame([s])
    assert str(frame.index.tz) == "UTC"
    assert frame.iloc[0]["P.return"] == 0.1
    assert frame.iloc[0]["V.hhi"] == 0.4


def test_unavailable_channel_is_not_zero_filled():
    missing = channel("F", status=SnapshotStatus.UNAVAILABLE)
    frame = snapshots_to_frame([sync(channel("P"), missing)])
    assert "F.imbalance" not in frame.columns
    assert frame.iloc[0]["P.return"] == 0.1


def test_none_feature_becomes_nan():
    frame = snapshots_to_frame([sync(channel("F", features={"imbalance": None}))])
    assert math.isnan(frame.iloc[0]["F.imbalance"])


def test_rejects_future_event_timestamp():
    with pytest.raises(ValueError, match="exceeds decision"):
        channel(event=T0 + timedelta(microseconds=1))


def test_rejects_future_receive_timestamp():
    with pytest.raises(ValueError, match="exceeds decision"):
        channel(receive=T0 + timedelta(seconds=1))


def test_rejects_future_window_end():
    with pytest.raises(ValueError, match="window_end"):
        ChannelSnapshot("P", T0, T0, T0, "B3_SAMPLE", "WIN", "WINZ26",
                        "2026-12-01", "B3-v1", WindowKind.TRADE_COUNT,
                        T0 - timedelta(minutes=1), T0 + timedelta(seconds=1),
                        1, "hash", {"x": 1.0})


def test_rejects_duplicate_channel():
    with pytest.raises(ValueError, match="duplicate channel"):
        sync(channel("P"), channel("P", features={"other": 1.0}))


@pytest.mark.parametrize("field,value", [
    ("source", "OTHER"), ("contract", "WING27"),
    ("session", "2026-12-02"), ("calendar", "B3-v2"),
])
def test_rejects_scope_mismatch(field, value):
    kwargs = {field: value}
    with pytest.raises(ValueError, match="scope mismatch"):
        sync(channel("P"), channel("V", **kwargs, features={"hhi": 0.2}))


def test_rejects_mixed_scope_between_decision_snapshots():
    s1 = sync(channel("P"))
    t1 = T0 + timedelta(minutes=1)
    s2 = SynchronizedSnapshot(t1, "WIN", "WING27", "B3_SAMPLE",
                              "2026-12-01", "B3-v1",
                              (channel("P", decision=t1, event=t1, receive=t1, contract="WING27"),))
    with pytest.raises(ValueError, match="mixes instrument"):
        snapshots_to_frame([s1, s2])


def test_rejects_duplicate_or_nonmonotonic_decision_times():
    s1 = sync(channel("P"))
    t1 = T0 + timedelta(minutes=1)
    s2 = sync(channel("P", decision=t1, event=t1, receive=t1))
    with pytest.raises(ValueError, match="unique and increasing"):
        snapshots_to_frame([s2, s1])
    with pytest.raises(ValueError, match="unique and increasing"):
        snapshots_to_frame([s1, s1])


def test_strict_replay_requires_receive_timestamp():
    s = sync(channel("P", receive=None))
    assert not s.availability_verified
    with pytest.raises(ValueError, match="receive_timestamp"):
        snapshots_to_frame([s], require_receive_time=True)


def test_non_strict_mode_marks_availability_unverified():
    s = sync(channel("P", receive=None))
    assert snapshots_to_frame([s]).shape == (1, 1)


def test_unavailable_snapshot_cannot_contain_features():
    with pytest.raises(ValueError, match="unavailable snapshot"):
        channel("F", status=SnapshotStatus.UNAVAILABLE, features={"x": 1.0})


def test_rejects_invalid_feature_value():
    with pytest.raises(ValueError, match="must be finite"):
        channel(features={"bad": float("inf")})


def test_rejects_empty_snapshots():
    with pytest.raises(ValueError, match="cannot be empty"):
        snapshots_to_frame([])

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from qmsi.validation.label_windows import (
    HorizonKind,
    LabelHorizon,
    LabelWindowStatus,
    build_future_label_window,
)

UTC = timezone.utc
T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def events():
    return pd.DataFrame({
        "event_timestamp": [T0, T0 + timedelta(seconds=1), T0 + timedelta(seconds=2),
                            T0 + timedelta(seconds=3), T0 + timedelta(seconds=4)],
        "price": [100, 101, 102, 101, 103],
        "session_id": ["S1"] * 5,
    })


def test_trade_count_extracts_strictly_future_events():
    result = build_future_label_window(
        events(), decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 3),
    )
    assert result.status is LabelWindowStatus.COMPLETE
    assert result.event_timestamps == (
        T0 + timedelta(seconds=1), T0 + timedelta(seconds=2),
        T0 + timedelta(seconds=3),
    )
    assert result.prices == (101.0, 102.0, 101.0)
    assert all(ts > T0 for ts in result.event_timestamps)


def test_clock_horizon_requires_external_coverage():
    result = build_future_label_window(
        events(), decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.CLOCK_TIME, 3),
    )
    assert result.status is LabelWindowStatus.CENSORED_COVERAGE


def test_clock_horizon_complete_only_with_coverage_attestation():
    end = T0 + timedelta(seconds=3)
    result = build_future_label_window(
        events(), decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.CLOCK_TIME, 3),
        session_coverage={"S1": end},
    )
    assert result.status is LabelWindowStatus.COMPLETE
    assert result.horizon_end == end
    assert len(result.prices) == 3


def test_trade_count_does_not_cross_session_boundary():
    frame = events()
    frame.loc[3:, "session_id"] = "S2"
    result = build_future_label_window(
        frame, decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 3),
    )
    assert result.status is LabelWindowStatus.CENSORED_SESSION
    assert len(result.prices) == 2


def test_clock_horizon_detects_session_crossing():
    frame = events()
    frame.loc[3:, "session_id"] = "S2"
    result = build_future_label_window(
        frame, decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.CLOCK_TIME, 3),
        session_coverage={"S1": T0 + timedelta(seconds=3)},
    )
    assert result.status is LabelWindowStatus.CENSORED_SESSION


def test_event_at_decision_is_excluded():
    result = build_future_label_window(
        events(), decision_timestamp=T0 + timedelta(seconds=1),
        session_id="S1", horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 2),
    )
    assert result.event_timestamps == (
        T0 + timedelta(seconds=2), T0 + timedelta(seconds=3)
    )


def test_unsorted_events_rejected():
    frame = events().iloc[::-1]
    with pytest.raises(ValueError, match="sorted"):
        build_future_label_window(
            frame, decision_timestamp=T0, session_id="S1",
            horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 2),
        )


def test_naive_decision_timestamp_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        build_future_label_window(
            events(), decision_timestamp=datetime(2026, 1, 5, 12),
            session_id="S1", horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 2),
        )


@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_invalid_horizon_rejected(value):
    with pytest.raises(ValueError):
        LabelHorizon(HorizonKind.TRADE_COUNT, value)


def test_trade_count_does_not_skip_intervening_session_events():
    frame = events()
    frame.loc[2, "session_id"] = "S2"
    result = build_future_label_window(
        frame, decision_timestamp=T0, session_id="S1",
        horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 3),
    )
    assert result.status is LabelWindowStatus.CENSORED_SESSION
    assert result.event_timestamps == (T0 + timedelta(seconds=1),)

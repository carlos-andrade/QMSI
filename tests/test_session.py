import pandas as pd
import pytest

from qmsi.session import assign_sessions


def test_assigns_bar_to_explicit_session():
    bars = pd.DataFrame(
        {"timestamp": pd.to_datetime(["2026-12-10T13:00:00Z", "2026-12-10T13:01:00Z"])}
    )
    calendar = pd.DataFrame(
        {
            "session_id": ["B3-2026-12-10"],
            "open_timestamp": pd.to_datetime(["2026-12-10T13:00:00Z"]),
            "close_timestamp": pd.to_datetime(["2026-12-10T21:00:00Z"]),
            "calendar_version": ["test-v1"],
        }
    )
    result = assign_sessions(bars, calendar)
    assert result["session_id"].tolist() == ["B3-2026-12-10"] * 2


def test_bar_outside_calendar_remains_unassigned():
    bars = pd.DataFrame(
        {"timestamp": pd.to_datetime(["2026-12-10T22:00:00Z"])}
    )
    calendar = pd.DataFrame(
        {
            "session_id": ["B3-2026-12-10"],
            "open_timestamp": pd.to_datetime(["2026-12-10T13:00:00Z"]),
            "close_timestamp": pd.to_datetime(["2026-12-10T21:00:00Z"]),
            "calendar_version": ["test-v1"],
        }
    )
    result = assign_sessions(bars, calendar)
    assert pd.isna(result.loc[0, "session_id"])


def test_overlapping_calendar_is_rejected():
    bars = pd.DataFrame(
        {"timestamp": pd.to_datetime(["2026-12-10T13:00:00Z"])}
    )
    calendar = pd.DataFrame(
        {
            "session_id": ["S1", "S2"],
            "open_timestamp": pd.to_datetime(
                ["2026-12-10T13:00:00Z", "2026-12-10T20:00:00Z"]
            ),
            "close_timestamp": pd.to_datetime(
                ["2026-12-10T21:00:00Z", "2026-12-10T22:00:00Z"]
            ),
            "calendar_version": ["v1", "v1"],
        }
    )
    with pytest.raises(ValueError, match="overlapping"):
        assign_sessions(bars, calendar)

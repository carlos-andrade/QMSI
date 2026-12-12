"""Explicit session assignment using a versioned calendar table."""
from __future__ import annotations

import pandas as pd


CALENDAR_COLUMNS = (
    "session_id",
    "open_timestamp",
    "close_timestamp",
    "calendar_version",
)


def assign_sessions(
    bars: pd.DataFrame,
    calendar: pd.DataFrame,
) -> pd.DataFrame:
    """Assign each bar to exactly one [open, close) calendar interval.

    Both timestamps and calendar boundaries must be timezone-aware. Overlapping
    calendar intervals are rejected. Bars outside all sessions remain unassigned
    and are returned with a null session_id for explicit quarantine/review.
    """
    missing_bars = {"timestamp"}.difference(bars.columns)
    missing_calendar = set(CALENDAR_COLUMNS).difference(calendar.columns)
    if missing_bars:
        raise ValueError(f"Bars missing columns: {sorted(missing_bars)}")
    if missing_calendar:
        raise ValueError(f"Calendar missing columns: {sorted(missing_calendar)}")

    result = bars.copy()
    cal = calendar.copy()

    result["timestamp"] = pd.to_datetime(result["timestamp"], errors="raise")
    cal["open_timestamp"] = pd.to_datetime(cal["open_timestamp"], errors="raise")
    cal["close_timestamp"] = pd.to_datetime(cal["close_timestamp"], errors="raise")

    if result["timestamp"].dt.tz is None:
        raise ValueError("bar timestamps must be timezone-aware")
    if cal["open_timestamp"].dt.tz is None or cal["close_timestamp"].dt.tz is None:
        raise ValueError("calendar boundaries must be timezone-aware")

    result["timestamp"] = result["timestamp"].dt.tz_convert("UTC")
    cal["open_timestamp"] = cal["open_timestamp"].dt.tz_convert("UTC")
    cal["close_timestamp"] = cal["close_timestamp"].dt.tz_convert("UTC")

    if (cal["close_timestamp"] <= cal["open_timestamp"]).any():
        raise ValueError("calendar close_timestamp must be after open_timestamp")

    cal = cal.sort_values("open_timestamp").reset_index(drop=True)
    if len(cal) > 1:
        overlaps = cal["open_timestamp"].iloc[1:].reset_index(drop=True) < (
            cal["close_timestamp"].iloc[:-1].reset_index(drop=True)
        )
        if overlaps.any():
            raise ValueError("calendar contains overlapping sessions")

    result["session_id"] = pd.NA
    result["calendar_version"] = pd.NA

    for row in cal.itertuples(index=False):
        mask = (
            (result["timestamp"] >= row.open_timestamp)
            & (result["timestamp"] < row.close_timestamp)
        )
        if result.loc[mask, "session_id"].notna().any():
            raise ValueError("a bar matched more than one session")
        result.loc[mask, "session_id"] = row.session_id
        result.loc[mask, "calendar_version"] = row.calendar_version

    return result


def assign_tick_sessions(
    events: pd.DataFrame,
    calendar: pd.DataFrame,
) -> pd.DataFrame:
    """Assign trade events to versioned sessions using [open, close) intervals.

    The canonical event timestamp is event_timestamp. The existing bar session
    engine is reused without changing its behavior or the input event fields.
    Events outside the calendar remain unassigned for explicit quarantine.
    """
    if "event_timestamp" not in events.columns:
        raise ValueError("Tick events missing columns: ['event_timestamp']")
    if "timestamp" in events.columns:
        raise ValueError(
            "Tick events must use event_timestamp; timestamp is reserved by the bar adapter"
        )

    renamed = events.rename(columns={"event_timestamp": "timestamp"})
    assigned = assign_sessions(renamed, calendar)
    return assigned.rename(columns={"timestamp": "event_timestamp"})

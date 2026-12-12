"""Explicit session assignment using a versioned calendar table.

Calendar attribution is derived metadata. It must not be written back into the
source payload or confused with exchange-provided event fields.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

import pandas as pd

from qmsi.tick_contract import TickEvent
from qmsi.market_calendar import CalendarStatus, TradingCalendar


CALENDAR_COLUMNS = (
    "session_id",
    "open_timestamp",
    "close_timestamp",
    "calendar_version",
)


@dataclass(frozen=True, slots=True)
class SessionScopedTickEvent:
    """A canonical tick paired with its independently derived calendar scope.

    A missing session_id/calendar_version means that the event did not match
    any supplied calendar interval. The raw TickEvent remains unchanged.
    """

    event: TickEvent
    session_id: str | None
    calendar_version: str | None
    session_open_timestamp: datetime | None = None
    session_close_timestamp: datetime | None = None
    segment_id: str | None = None
    segment_status: CalendarStatus | None = None
    segment_open_timestamp: datetime | None = None
    segment_close_timestamp: datetime | None = None


def _validated_calendar(calendar: pd.DataFrame) -> pd.DataFrame:
    missing = set(CALENDAR_COLUMNS).difference(calendar.columns)
    if missing:
        raise ValueError(f"Calendar missing columns: {sorted(missing)}")
    cal = calendar.copy()
    cal["open_timestamp"] = pd.to_datetime(cal["open_timestamp"], errors="raise")
    cal["close_timestamp"] = pd.to_datetime(cal["close_timestamp"], errors="raise")
    if cal["open_timestamp"].dt.tz is None or cal["close_timestamp"].dt.tz is None:
        raise ValueError("calendar boundaries must be timezone-aware")
    cal["open_timestamp"] = cal["open_timestamp"].dt.tz_convert("UTC")
    cal["close_timestamp"] = cal["close_timestamp"].dt.tz_convert("UTC")
    if cal["session_id"].isna().any() or cal["calendar_version"].isna().any():
        raise ValueError("session_id and calendar_version must be present")
    if (cal["close_timestamp"] <= cal["open_timestamp"]).any():
        raise ValueError("calendar close_timestamp must be after open_timestamp")
    cal = cal.sort_values("open_timestamp").reset_index(drop=True)
    if len(cal) > 1:
        overlaps = cal["open_timestamp"].iloc[1:].reset_index(drop=True) < (
            cal["close_timestamp"].iloc[:-1].reset_index(drop=True)
        )
        if overlaps.any():
            raise ValueError("calendar contains overlapping sessions")
    return cal


def scope_tick_events(
    events: Sequence[TickEvent],
    calendar: pd.DataFrame,
) -> tuple[SessionScopedTickEvent, ...]:
    """Attach versioned calendar attribution without modifying or sorting ticks.

    Intervals are half-open [open_timestamp, close_timestamp). Events outside
    all intervals are returned with null scope so callers can quarantine them.
    Input order is preserved; no sequence numbers are fabricated.
    """
    cal = _validated_calendar(calendar)
    scoped: list[SessionScopedTickEvent] = []
    for event in events:
        if not isinstance(event, TickEvent):
            raise TypeError("events must contain TickEvent instances")
        matches = cal[
            (cal["open_timestamp"] <= event.event_timestamp)
            & (event.event_timestamp < cal["close_timestamp"])
        ]
        if len(matches) == 0:
            scoped.append(SessionScopedTickEvent(event, None, None, None, None))
        elif len(matches) == 1:
            row = matches.iloc[0]
            scoped.append(
                SessionScopedTickEvent(
                    event,
                    str(row["session_id"]),
                    str(row["calendar_version"]),
                    row["open_timestamp"].to_pydatetime(),
                    row["close_timestamp"].to_pydatetime(),
                )
            )
        else:
            raise ValueError("an event matched more than one session")
    return tuple(scoped)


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
    if missing_bars:
        raise ValueError(f"Bars missing columns: {sorted(missing_bars)}")
    cal = _validated_calendar(calendar)
    result = bars.copy()
    result["timestamp"] = pd.to_datetime(result["timestamp"], errors="raise")
    if result["timestamp"].dt.tz is None:
        raise ValueError("bar timestamps must be timezone-aware")
    result["timestamp"] = result["timestamp"].dt.tz_convert("UTC")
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
    """Assign DataFrame tick events to versioned [open, close) intervals."""
    if "event_timestamp" not in events.columns:
        raise ValueError("Tick events missing columns: ['event_timestamp']")
    if "timestamp" in events.columns:
        raise ValueError(
            "Tick events must use event_timestamp; timestamp is reserved by the bar adapter"
        )
    renamed = events.rename(columns={"event_timestamp": "timestamp"})
    assigned = assign_sessions(renamed, calendar)
    return assigned.rename(columns={"timestamp": "event_timestamp"})


def scope_tick_events_with_calendar(
    events: Sequence[TickEvent],
    calendar: TradingCalendar,
) -> tuple[SessionScopedTickEvent, ...]:
    """Attach session and intraday-segment classification from TradingCalendar.

    Source events are preserved in input order. Only CONTINUOUS events receive
    segment boundaries usable by continuous-trading windows. Auctions, breaks,
    OTHER and unclassified instants remain explicitly tagged.
    """
    if not isinstance(calendar, TradingCalendar):
        raise TypeError("calendar must be a TradingCalendar")
    scoped: list[SessionScopedTickEvent] = []
    for event in events:
        if not isinstance(event, TickEvent):
            raise TypeError("events must contain TickEvent instances")
        match = calendar.classify(event.event_timestamp)
        session = next(
            (item for item in calendar.sessions if item.session_id == match.session_id),
            None,
        )
        segment = None
        if session is not None and match.segment_id is not None:
            segment = next(
                item for item in session.segments if item.segment_id == match.segment_id
            )
        scoped.append(SessionScopedTickEvent(
            event=event,
            session_id=match.session_id,
            calendar_version=match.calendar_version,
            session_open_timestamp=session.open_timestamp if session else None,
            session_close_timestamp=session.close_timestamp if session else None,
            segment_id=match.segment_id,
            segment_status=match.status,
            segment_open_timestamp=segment.start_timestamp if segment else None,
            segment_close_timestamp=segment.end_timestamp if segment else None,
        ))
    return tuple(scoped)

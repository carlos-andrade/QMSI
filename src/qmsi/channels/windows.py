"""Causal event-window selection for QMSI price-channel research.

Selectors return scoped events and exposure metadata only. They do not compute
features, scores, amplitudes, or forecasts.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from typing import Sequence

from qmsi.session import SessionScopedTickEvent
from qmsi.market_calendar import CalendarStatus
from qmsi.tick_contract import EventAction


class WindowUnavailableError(ValueError):
    """A valid window specification cannot be evaluated at this event yet."""


@dataclass(frozen=True, slots=True)
class WindowSelection:
    """Selected events plus the exact exposure used by a window selector."""

    window_type: str
    events: tuple[SessionScopedTickEvent, ...]
    start_timestamp: datetime
    end_timestamp: datetime
    event_count: int
    observed_duration_seconds: float
    requested_trade_count: int | None = None
    requested_duration_seconds: float | None = None
    min_events: int = 2


def _validate_stream(
    events: Sequence[SessionScopedTickEvent],
) -> tuple[SessionScopedTickEvent, ...]:
    stream = tuple(events)
    if not stream:
        raise ValueError("events cannot be empty")
    if any(not isinstance(item, SessionScopedTickEvent) for item in stream):
        raise TypeError("events must contain SessionScopedTickEvent instances")

    source_id = stream[0].event.source_id
    previous = None
    for item in stream:
        current = item.event
        if current.source_id != source_id:
            raise ValueError("a channel window stream cannot mix data sources")
        if current.event_action is not EventAction.TRADE:
            raise ValueError(
                "price windows accept executed TRADE events only; corrections/cancellations require reconciliation"
            )
        if previous is not None:
            prior = previous.event
            if current.event_timestamp < prior.event_timestamp:
                raise ValueError("events must be ordered by event_timestamp")
            if current.event_timestamp == prior.event_timestamp:
                if prior.sequence_number is None or current.sequence_number is None:
                    raise ValueError(
                        "ambiguous equal-timestamp ordering: both sequence numbers are required"
                    )
                if current.sequence_number <= prior.sequence_number:
                    raise ValueError(
                        "sequence_number must increase for equal timestamps"
                    )
        previous = item
    return stream


def _trailing_scope(
    stream: tuple[SessionScopedTickEvent, ...],
) -> tuple[SessionScopedTickEvent, ...]:
    latest = stream[-1]
    if (
        latest.session_id is None
        or latest.calendar_version is None
        or latest.session_open_timestamp is None
        or latest.session_close_timestamp is None
    ):
        raise ValueError("latest event has no complete versioned session scope")

    if latest.segment_status is not None and latest.segment_status is not CalendarStatus.CONTINUOUS:
        raise ValueError("latest event is not in a CONTINUOUS trading segment")

    identity = (
        latest.session_id,
        latest.calendar_version,
        latest.segment_id,
        latest.segment_status,
        latest.event.symbol,
        latest.event.contract,
    )
    selected: list[SessionScopedTickEvent] = []
    for item in reversed(stream):
        item_identity = (
            item.session_id,
            item.calendar_version,
            item.segment_id,
            item.segment_status,
            item.event.symbol,
            item.event.contract,
        )
        if item_identity != identity:
            break
        if (
            item.session_open_timestamp != latest.session_open_timestamp
            or item.session_close_timestamp != latest.session_close_timestamp
            or item.segment_open_timestamp != latest.segment_open_timestamp
            or item.segment_close_timestamp != latest.segment_close_timestamp
        ):
            raise ValueError("inconsistent calendar boundaries within one session/segment")
        selected.append(item)
    selected.reverse()
    return tuple(selected)


def select_trade_count_window(
    events: Sequence[SessionScopedTickEvent],
    *,
    window_size: int,
) -> WindowSelection:
    """Select the last N trades in the latest contiguous session/contract."""
    if isinstance(window_size, bool) or not isinstance(window_size, int):
        raise TypeError("window_size must be an integer")
    if window_size < 2:
        raise ValueError("window_size must be at least 2 trades")

    stream = _validate_stream(events)
    scoped = _trailing_scope(stream)
    if len(scoped) < window_size:
        raise WindowUnavailableError("incomplete trade-count window; session warm-up required")

    selected = scoped[-window_size:]
    start = selected[0].event.event_timestamp
    end = selected[-1].event.event_timestamp
    return WindowSelection(
        window_type="TRADE_COUNT",
        events=selected,
        start_timestamp=start,
        end_timestamp=end,
        event_count=len(selected),
        observed_duration_seconds=(end - start).total_seconds(),
        requested_trade_count=window_size,
        min_events=window_size,
    )


def select_clock_time_window(
    events: Sequence[SessionScopedTickEvent],
    *,
    duration: timedelta,
    min_events: int,
) -> WindowSelection:
    """Select trades in (t-duration, t], requiring a complete session window."""
    if not isinstance(duration, timedelta):
        raise TypeError("duration must be datetime.timedelta")
    duration_seconds = duration.total_seconds()
    if not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise ValueError("duration must be finite and greater than zero")
    if isinstance(min_events, bool) or not isinstance(min_events, int):
        raise TypeError("min_events must be an integer")
    if min_events < 2:
        raise ValueError("min_events must be at least 2")

    stream = _validate_stream(events)
    scoped = _trailing_scope(stream)
    latest = scoped[-1]
    end = latest.event.event_timestamp
    cutoff = end - duration
    window_open = latest.segment_open_timestamp or latest.session_open_timestamp
    window_close = latest.segment_close_timestamp or latest.session_close_timestamp
    if cutoff < window_open:
        raise WindowUnavailableError("incomplete clock-time window; segment warm-up required")
    if end > window_close:
        raise ValueError("latest event exceeds its calendar segment close")

    selected = tuple(
        item for item in scoped
        if cutoff < item.event.event_timestamp <= end
    )
    if len(selected) < min_events:
        raise WindowUnavailableError("clock-time window has fewer than min_events")
    start = selected[0].event.event_timestamp
    return WindowSelection(
        window_type="CLOCK_TIME",
        events=selected,
        start_timestamp=start,
        end_timestamp=end,
        event_count=len(selected),
        observed_duration_seconds=(end - start).total_seconds(),
        requested_duration_seconds=duration_seconds,
        min_events=min_events,
    )

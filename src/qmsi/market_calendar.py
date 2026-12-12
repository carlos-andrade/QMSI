"""Versioned exchange calendar contract with explicit intraday segments.

This module models calendar facts. It contains no exchange schedule and does
not infer official B3 hours. All timestamps are normalized to UTC while the
source IANA timezone is retained as provenance metadata.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from enum import StrEnum
import json
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class SegmentType(StrEnum):
    CONTINUOUS = "CONTINUOUS"
    AUCTION = "AUCTION"
    BREAK = "BREAK"
    OTHER = "OTHER"


class SessionKind(StrEnum):
    REGULAR = "REGULAR"
    SPECIAL = "SPECIAL"


class CalendarStatus(StrEnum):
    CONTINUOUS = "CONTINUOUS"
    AUCTION = "AUCTION"
    BREAK = "BREAK"
    OTHER = "OTHER"
    OUTSIDE_SEGMENT = "OUTSIDE_SEGMENT"
    OUTSIDE_SESSION = "OUTSIDE_SESSION"


def _utc(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _nonempty(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class TradingSegment:
    """A classified half-open interval within one exchange session."""

    segment_id: str
    segment_type: SegmentType
    start_timestamp: datetime
    end_timestamp: datetime
    source_note: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.segment_id, "segment_id")
        if not isinstance(self.segment_type, SegmentType):
            raise TypeError("segment_type must be a SegmentType")
        start = _utc(self.start_timestamp, "start_timestamp")
        end = _utc(self.end_timestamp, "end_timestamp")
        if end <= start:
            raise ValueError("segment end_timestamp must be after start_timestamp")
        if self.source_note is not None:
            _nonempty(self.source_note, "source_note")
        object.__setattr__(self, "start_timestamp", start)
        object.__setattr__(self, "end_timestamp", end)


@dataclass(frozen=True, slots=True)
class CalendarSession:
    """One exchange session, containing explicitly classified segments."""

    session_id: str
    session_date: date
    open_timestamp: datetime
    close_timestamp: datetime
    segments: tuple[TradingSegment, ...]
    session_kind: SessionKind = SessionKind.REGULAR
    schedule_id: str | None = None
    source_reference: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.session_id, "session_id")
        if not isinstance(self.session_kind, SessionKind):
            raise TypeError("session_kind must be a SessionKind")
        if self.schedule_id is not None:
            _nonempty(self.schedule_id, "schedule_id")
        if self.source_reference is not None:
            _nonempty(self.source_reference, "source_reference")
        if self.session_kind is SessionKind.SPECIAL:
            if self.schedule_id is None or self.source_reference is None:
                raise ValueError(
                    "SPECIAL sessions require schedule_id and source_reference"
                )
        if not isinstance(self.session_date, date) or isinstance(self.session_date, datetime):
            raise TypeError("session_date must be a datetime.date")
        opened = _utc(self.open_timestamp, "open_timestamp")
        closed = _utc(self.close_timestamp, "close_timestamp")
        if closed <= opened:
            raise ValueError("session close_timestamp must be after open_timestamp")
        if not isinstance(self.segments, tuple) or not self.segments:
            raise ValueError("segments must be a non-empty tuple")
        if any(not isinstance(item, TradingSegment) for item in self.segments):
            raise TypeError("segments must contain TradingSegment instances")

        ordered = tuple(sorted(self.segments, key=lambda item: item.start_timestamp))
        if ordered != self.segments:
            raise ValueError("segments must be supplied in chronological order")
        ids = [item.segment_id for item in self.segments]
        if len(ids) != len(set(ids)):
            raise ValueError("segment_id values must be unique within a session")
        previous_end: datetime | None = None
        for segment in self.segments:
            if segment.start_timestamp < opened or segment.end_timestamp > closed:
                raise ValueError("all segments must be inside session boundaries")
            if previous_end is not None and segment.start_timestamp < previous_end:
                raise ValueError("segments must not overlap")
            previous_end = segment.end_timestamp
        if not any(item.segment_type is SegmentType.CONTINUOUS for item in self.segments):
            raise ValueError("each session must contain at least one CONTINUOUS segment")
        object.__setattr__(self, "open_timestamp", opened)
        object.__setattr__(self, "close_timestamp", closed)




@dataclass(frozen=True, slots=True)
class NonTradingDay:
    """A source-documented date with no trading session for this calendar."""

    session_date: date
    reason: str
    source_reference: str

    def __post_init__(self) -> None:
        if not isinstance(self.session_date, date) or isinstance(self.session_date, datetime):
            raise TypeError("session_date must be a datetime.date")
        _nonempty(self.reason, "reason")
        _nonempty(self.source_reference, "source_reference")


@dataclass(frozen=True, slots=True)
class CalendarMatch:
    """Classification of one timestamp against a calendar."""

    session_id: str | None
    calendar_version: str
    segment_id: str | None
    status: CalendarStatus
    non_trading_reason: str | None = None

    @property
    def is_continuous_trading(self) -> bool:
        return self.status is CalendarStatus.CONTINUOUS


@dataclass(frozen=True, slots=True)
class TradingCalendar:
    """Immutable, source-attributed calendar version."""

    market: str
    timezone_name: str
    calendar_version: str
    source: str
    source_reference: str
    sessions: tuple[CalendarSession, ...]
    non_trading_days: tuple[NonTradingDay, ...] = ()

    def __post_init__(self) -> None:
        for field_name in (
            "market", "timezone_name", "calendar_version", "source",
            "source_reference",
        ):
            _nonempty(getattr(self, field_name), field_name)
        try:
            ZoneInfo(self.timezone_name)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown IANA timezone: {self.timezone_name}") from exc
        if not isinstance(self.sessions, tuple) or not self.sessions:
            raise ValueError("sessions must be a non-empty tuple")
        if any(not isinstance(item, CalendarSession) for item in self.sessions):
            raise TypeError("sessions must contain CalendarSession instances")
        ordered = tuple(sorted(self.sessions, key=lambda item: item.open_timestamp))
        if ordered != self.sessions:
            raise ValueError("sessions must be supplied in chronological order")
        ids = [item.session_id for item in self.sessions]
        if len(ids) != len(set(ids)):
            raise ValueError("session_id values must be unique within a calendar")
        previous_close: datetime | None = None
        for session in self.sessions:
            if previous_close is not None and session.open_timestamp < previous_close:
                raise ValueError("calendar sessions must not overlap")
            previous_close = session.close_timestamp

        if not isinstance(self.non_trading_days, tuple):
            raise TypeError("non_trading_days must be a tuple")
        if any(not isinstance(item, NonTradingDay) for item in self.non_trading_days):
            raise TypeError("non_trading_days must contain NonTradingDay instances")
        exception_dates = [item.session_date for item in self.non_trading_days]
        if len(exception_dates) != len(set(exception_dates)):
            raise ValueError("non-trading dates must be unique within a calendar")
        session_dates = {item.session_date for item in self.sessions}
        if session_dates.intersection(exception_dates):
            raise ValueError("a date cannot contain both a session and a non-trading exception")
        if exception_dates != sorted(exception_dates):
            raise ValueError("non_trading_days must be supplied in chronological order")

    def classify(self, timestamp: datetime) -> CalendarMatch:
        """Classify an instant; intervals use [start, end) semantics."""
        instant = _utc(timestamp, "timestamp")
        for session in self.sessions:
            if session.open_timestamp <= instant < session.close_timestamp:
                for segment in session.segments:
                    if segment.start_timestamp <= instant < segment.end_timestamp:
                        return CalendarMatch(
                            session.session_id,
                            self.calendar_version,
                            segment.segment_id,
                            CalendarStatus(segment.segment_type.value),
                        )
                return CalendarMatch(
                    session.session_id,
                    self.calendar_version,
                    None,
                    CalendarStatus.OUTSIDE_SEGMENT,
                )
        local_date = instant.astimezone(ZoneInfo(self.timezone_name)).date()
        exception = next(
            (item for item in self.non_trading_days if item.session_date == local_date),
            None,
        )
        return CalendarMatch(
            None,
            self.calendar_version,
            None,
            CalendarStatus.OUTSIDE_SESSION,
            exception.reason if exception is not None else None,
        )

    def to_dict(self) -> dict[str, Any]:
        """Return deterministic JSON-compatible calendar representation."""
        return {
            "market": self.market,
            "timezone_name": self.timezone_name,
            "calendar_version": self.calendar_version,
            "source": self.source,
            "source_reference": self.source_reference,
            "non_trading_days": [
                {
                    "session_date": item.session_date.isoformat(),
                    "reason": item.reason,
                    "source_reference": item.source_reference,
                }
                for item in self.non_trading_days
            ],
            "sessions": [
                {
                    "session_id": session.session_id,
                    "session_date": session.session_date.isoformat(),
                    "open_timestamp": session.open_timestamp.isoformat(),
                    "close_timestamp": session.close_timestamp.isoformat(),
                    "session_kind": session.session_kind.value,
                    "schedule_id": session.schedule_id,
                    "source_reference": session.source_reference,
                    "segments": [
                        {
                            "segment_id": segment.segment_id,
                            "segment_type": segment.segment_type.value,
                            "start_timestamp": segment.start_timestamp.isoformat(),
                            "end_timestamp": segment.end_timestamp.isoformat(),
                            "source_note": segment.source_note,
                        }
                        for segment in session.segments
                    ],
                }
                for session in self.sessions
            ],
        }

    def to_json(self) -> str:
        """Serialize with stable key ordering for version control."""
        return json.dumps(
            self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2
        ) + "\n"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TradingCalendar":
        """Build a validated calendar from JSON-compatible primitives."""
        try:
            sessions = []
            for item in payload["sessions"]:
                segments = tuple(
                    TradingSegment(
                        segment_id=segment["segment_id"],
                        segment_type=SegmentType(segment["segment_type"]),
                        start_timestamp=datetime.fromisoformat(segment["start_timestamp"]),
                        end_timestamp=datetime.fromisoformat(segment["end_timestamp"]),
                        source_note=segment.get("source_note"),
                    )
                    for segment in item["segments"]
                )
                sessions.append(
                    CalendarSession(
                        session_id=item["session_id"],
                        session_date=date.fromisoformat(item["session_date"]),
                        open_timestamp=datetime.fromisoformat(item["open_timestamp"]),
                        close_timestamp=datetime.fromisoformat(item["close_timestamp"]),
                        segments=segments,
                        session_kind=SessionKind(item.get("session_kind", "REGULAR")),
                        schedule_id=item.get("schedule_id"),
                        source_reference=item.get("source_reference"),
                    )
                )
            return cls(
                market=payload["market"],
                timezone_name=payload["timezone_name"],
                calendar_version=payload["calendar_version"],
                source=payload["source"],
                source_reference=payload["source_reference"],
                sessions=tuple(sessions),
                non_trading_days=tuple(
                    NonTradingDay(
                        session_date=date.fromisoformat(item["session_date"]),
                        reason=item["reason"],
                        source_reference=item["source_reference"],
                    )
                    for item in payload.get("non_trading_days", [])
                ),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid calendar payload: {exc}") from exc

"""Bitemporal registry for immutable TradingCalendar artifacts."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
import json
from typing import Any

from qmsi.market_calendar import TradingCalendar


class CalendarArtifactUnavailableError(LookupError):
    """No calendar artifact is valid and known for the requested point in time."""


@dataclass(frozen=True, slots=True)
class CalendarArtifactVersion:
    """Immutable calendar payload with independent valid and transaction time."""

    artifact_id: str
    schedule_id: str
    calendar_version: str
    effective_from: date
    effective_until: date | None
    published_on: date
    recorded_from: date
    recorded_until: date | None
    source_reference: str
    calendar: TradingCalendar
    content_sha256: str = ""

    def __post_init__(self) -> None:
        for name in (
            "artifact_id", "schedule_id", "calendar_version", "source_reference"
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for name in ("effective_from", "published_on", "recorded_from"):
            value = getattr(self, name)
            if not isinstance(value, date) or isinstance(value, datetime):
                raise TypeError(f"{name} must be a date")
        for name in ("effective_until", "recorded_until"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, date) or isinstance(value, datetime)
            ):
                raise TypeError(f"{name} must be a date or None")
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("effective_until must not precede effective_from")
        if self.recorded_from < self.published_on:
            raise ValueError("recorded_from cannot precede publication")
        if self.recorded_until is not None and self.recorded_until <= self.recorded_from:
            raise ValueError("recorded_until must be later than recorded_from")
        if not isinstance(self.calendar, TradingCalendar):
            raise TypeError("calendar must be a TradingCalendar")
        if self.calendar.calendar_version != self.calendar_version:
            raise ValueError("calendar_version must match embedded calendar")
        if self.calendar.source_reference != self.source_reference:
            raise ValueError("source_reference must match embedded calendar")
        dates = [s.session_date for s in self.calendar.sessions]
        dates += [d.session_date for d in self.calendar.non_trading_days]
        if not dates:
            raise ValueError("calendar artifact must contain dated coverage")
        if min(dates) < self.effective_from:
            raise ValueError("calendar contains dates before effective_from")
        if self.effective_until is not None and max(dates) > self.effective_until:
            raise ValueError("calendar contains dates after effective_until")
        for session in self.calendar.sessions:
            if session.schedule_id != self.schedule_id:
                raise ValueError("all sessions must reference artifact schedule_id")
        for day in self.calendar.non_trading_days:
            if day.source_reference != self.source_reference:
                raise ValueError("non-trading declarations must match source_reference")

        digest = sha256(self.calendar.to_json().encode("utf-8")).hexdigest()
        if self.content_sha256 and self.content_sha256 != digest:
            raise ValueError("content_sha256 does not match immutable calendar payload")
        object.__setattr__(self, "content_sha256", digest)

    def valid_on(self, value: date) -> bool:
        return (
            value >= self.effective_from
            and (self.effective_until is None or value <= self.effective_until)
        )

    def known_on(self, value: date) -> bool:
        return self.recorded_from <= value and (
            self.recorded_until is None or value < self.recorded_until
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "schedule_id": self.schedule_id,
            "calendar_version": self.calendar_version,
            "effective_from": self.effective_from.isoformat(),
            "effective_until": self.effective_until.isoformat() if self.effective_until else None,
            "published_on": self.published_on.isoformat(),
            "recorded_from": self.recorded_from.isoformat(),
            "recorded_until": self.recorded_until.isoformat() if self.recorded_until else None,
            "source_reference": self.source_reference,
            "content_sha256": self.content_sha256,
            "calendar": self.calendar.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "CalendarArtifactVersion":
        try:
            return cls(
                artifact_id=payload["artifact_id"],
                schedule_id=payload["schedule_id"],
                calendar_version=payload["calendar_version"],
                effective_from=date.fromisoformat(payload["effective_from"]),
                effective_until=date.fromisoformat(payload["effective_until"]) if payload.get("effective_until") else None,
                published_on=date.fromisoformat(payload["published_on"]),
                recorded_from=date.fromisoformat(payload["recorded_from"]),
                recorded_until=date.fromisoformat(payload["recorded_until"]) if payload.get("recorded_until") else None,
                source_reference=payload["source_reference"],
                content_sha256=payload.get("content_sha256", ""),
                calendar=TradingCalendar.from_dict(payload["calendar"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid calendar artifact payload: {exc}") from exc


@dataclass(frozen=True, slots=True)
class CalendarArtifactRegistry:
    """Immutable registry resolving artifact revisions by valid and knowledge time."""

    artifacts: tuple[CalendarArtifactVersion, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.artifacts, tuple) or not self.artifacts:
            raise ValueError("artifacts must be a non-empty tuple")
        if any(not isinstance(item, CalendarArtifactVersion) for item in self.artifacts):
            raise TypeError("artifacts must contain CalendarArtifactVersion instances")
        ids = [item.artifact_id for item in self.artifacts]
        if len(ids) != len(set(ids)):
            raise ValueError("artifact_id values must be unique")
        for index, left in enumerate(self.artifacts):
            for right in self.artifacts[index + 1:]:
                if left.schedule_id != right.schedule_id:
                    continue
                valid_overlap = (
                    left.effective_until is None or right.effective_from <= left.effective_until
                ) and (
                    right.effective_until is None or left.effective_from <= right.effective_until
                )
                known_overlap = (
                    left.recorded_until is None or right.recorded_from < left.recorded_until
                ) and (
                    right.recorded_until is None or left.recorded_from < right.recorded_until
                )
                if valid_overlap and known_overlap:
                    raise ValueError(
                        "calendar artifacts overlap in both valid time and transaction time"
                    )

    def resolve(
        self, schedule_id: str, valid_date: date, known_as_of: date
    ) -> CalendarArtifactVersion:
        if not isinstance(valid_date, date) or isinstance(valid_date, datetime):
            raise TypeError("valid_date must be a date")
        if not isinstance(known_as_of, date) or isinstance(known_as_of, datetime):
            raise TypeError("known_as_of must be a date")
        matches = [
            item for item in self.artifacts
            if item.schedule_id == schedule_id
            and item.valid_on(valid_date)
            and item.known_on(known_as_of)
        ]
        if len(matches) != 1:
            raise CalendarArtifactUnavailableError(
                f"expected exactly one artifact for schedule_id={schedule_id!r}, "
                f"valid_date={valid_date.isoformat()}, known_as_of={known_as_of.isoformat()}; "
                f"found {len(matches)}"
            )
        return matches[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "artifacts": [item.to_dict() for item in self.artifacts],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "CalendarArtifactRegistry":
        if payload.get("schema_version") != "1.0":
            raise ValueError("unsupported calendar artifact registry schema_version")
        try:
            return cls(tuple(
                CalendarArtifactVersion.from_dict(item)
                for item in payload["artifacts"]
            ))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid calendar artifact registry: {exc}") from exc

"""Source-attributed, date-effective trading schedule registry.

This module stores published schedule facts; it does not infer calendar segments.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
import json
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class FactStatus(StrEnum):
    DOCUMENTED = "DOCUMENTED"
    DERIVED = "DERIVED"
    NOT_SCHEDULED = "NOT_SCHEDULED"
    NOT_SPECIFIED = "NOT_SPECIFIED"


@dataclass(frozen=True, slots=True)
class ScheduleFact:
    """One fact or explicit absence as represented by an exchange publication."""

    key: str
    status: FactStatus
    value: str | None
    meaning: str
    source_note: str

    def __post_init__(self) -> None:
        for name in ("key", "meaning", "source_note"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.status, FactStatus):
            raise TypeError("status must be a FactStatus")
        if self.status in (FactStatus.DOCUMENTED, FactStatus.DERIVED):
            if not isinstance(self.value, str) or not self.value.strip():
                raise ValueError(f"{self.status.value} facts require a value")
        elif self.value is not None:
            raise ValueError(f"{self.status.value} facts must not contain a value")


@dataclass(frozen=True, slots=True)
class ScheduleVersion:
    """A schedule's inclusive validity interval for one instrument."""

    schedule_id: str
    exchange: str
    instrument: str
    timezone_name: str
    effective_from: date
    effective_until: date | None
    published_on: date
    source_title: str
    source_reference: str
    facts: tuple[ScheduleFact, ...]

    def __post_init__(self) -> None:
        for name in (
            "schedule_id", "exchange", "instrument", "timezone_name",
            "source_title", "source_reference",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        try:
            ZoneInfo(self.timezone_name)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown IANA timezone: {self.timezone_name}") from exc
        if not isinstance(self.effective_from, date) or isinstance(self.effective_from, datetime):
            raise TypeError("effective_from must be a date")
        if self.effective_until is not None and (
            not isinstance(self.effective_until, date)
            or isinstance(self.effective_until, datetime)
        ):
            raise TypeError("effective_until must be a date or None")
        if not isinstance(self.published_on, date) or isinstance(self.published_on, datetime):
            raise TypeError("published_on must be a date")
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("effective_until must not precede effective_from")
        if self.published_on > self.effective_from:
            raise ValueError("schedule cannot take effect before it is published")
        if not isinstance(self.facts, tuple) or not self.facts:
            raise ValueError("facts must be a non-empty tuple")
        if any(not isinstance(item, ScheduleFact) for item in self.facts):
            raise TypeError("facts must contain ScheduleFact instances")
        keys = [item.key for item in self.facts]
        if len(keys) != len(set(keys)):
            raise ValueError("fact keys must be unique within a schedule")

    def fact(self, key: str) -> ScheduleFact:
        for item in self.facts:
            if item.key == key:
                return item
        raise KeyError(key)

    def applies_on(self, instrument: str, trading_date: date) -> bool:
        if instrument != self.instrument or trading_date < self.effective_from:
            return False
        return self.effective_until is None or trading_date <= self.effective_until


class ScheduleUnavailableError(LookupError):
    """No published schedule version covers the requested instrument/date."""


@dataclass(frozen=True, slots=True)
class ScheduleRegistry:
    """Immutable registry with overlap detection and deterministic resolution."""

    versions: tuple[ScheduleVersion, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.versions, tuple) or not self.versions:
            raise ValueError("versions must be a non-empty tuple")
        if any(not isinstance(item, ScheduleVersion) for item in self.versions):
            raise TypeError("versions must contain ScheduleVersion instances")
        ordered = tuple(sorted(
            self.versions,
            key=lambda item: (item.instrument, item.effective_from),
        ))
        if ordered != self.versions:
            raise ValueError("schedule versions must be ordered by instrument and effective_from")
        ids = [item.schedule_id for item in self.versions]
        if len(ids) != len(set(ids)):
            raise ValueError("schedule_id values must be unique")
        previous_by_instrument: dict[str, ScheduleVersion] = {}
        for item in self.versions:
            previous = previous_by_instrument.get(item.instrument)
            if previous is not None:
                if previous.effective_until is None or item.effective_from <= previous.effective_until:
                    raise ValueError("schedule validity intervals must not overlap")
            previous_by_instrument[item.instrument] = item

    def resolve(self, instrument: str, trading_date: date) -> ScheduleVersion:
        if not isinstance(trading_date, date) or isinstance(trading_date, datetime):
            raise TypeError("trading_date must be a date")
        matches = [
            item for item in self.versions
            if item.applies_on(instrument, trading_date)
        ]
        if len(matches) > 1:
            raise RuntimeError("registry invariant violated: multiple schedules matched")
        if not matches:
            raise ScheduleUnavailableError(
                f"no schedule for instrument={instrument!r} on {trading_date.isoformat()}"
            )
        return matches[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "versions": [
                {
                    "schedule_id": item.schedule_id,
                    "exchange": item.exchange,
                    "instrument": item.instrument,
                    "timezone_name": item.timezone_name,
                    "effective_from": item.effective_from.isoformat(),
                    "effective_until": (
                        item.effective_until.isoformat()
                        if item.effective_until is not None else None
                    ),
                    "published_on": item.published_on.isoformat(),
                    "source_title": item.source_title,
                    "source_reference": item.source_reference,
                    "facts": [
                        {
                            "key": fact.key,
                            "status": fact.status.value,
                            "value": fact.value,
                            "meaning": fact.meaning,
                            "source_note": fact.source_note,
                        }
                        for fact in item.facts
                    ],
                }
                for item in self.versions
            ]
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ScheduleRegistry":
        try:
            versions = tuple(
                ScheduleVersion(
                    schedule_id=item["schedule_id"],
                    exchange=item["exchange"],
                    instrument=item["instrument"],
                    timezone_name=item["timezone_name"],
                    effective_from=date.fromisoformat(item["effective_from"]),
                    effective_until=(
                        date.fromisoformat(item["effective_until"])
                        if item.get("effective_until") else None
                    ),
                    published_on=date.fromisoformat(item["published_on"]),
                    source_title=item["source_title"],
                    source_reference=item["source_reference"],
                    facts=tuple(
                        ScheduleFact(
                            key=fact["key"],
                            status=FactStatus(fact["status"]),
                            value=fact.get("value"),
                            meaning=fact["meaning"],
                            source_note=fact["source_note"],
                        )
                        for fact in item["facts"]
                    ),
                )
                for item in payload["versions"]
            )
            return cls(versions=versions)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid schedule registry payload: {exc}") from exc

"""Bitemporal, source-attributed trading schedule registry.

Valid time describes when a schedule applies to the market.
Transaction time describes when the schedule is known to the registry.
This module stores published facts; it does not infer calendar segments.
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
    """One source version with valid-time and transaction-time intervals.

    Validity dates are inclusive. Transaction-time dates use [recorded_from,
    recorded_until), where recorded_until is exclusive. A missing recorded_until
    means the record remains the latest known record.
    """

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
    recorded_from: date | None = None
    recorded_until: date | None = None
    supersedes_schedule_ids: tuple[str, ...] = ()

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

        for name in ("effective_from", "published_on"):
            value = getattr(self, name)
            if not isinstance(value, date) or isinstance(value, datetime):
                raise TypeError(f"{name} must be a date")
        for name in ("effective_until", "recorded_from", "recorded_until"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, date) or isinstance(value, datetime)
            ):
                raise TypeError(f"{name} must be a date or None")

        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("effective_until must not precede effective_from")
        if self.recorded_from is None:
            object.__setattr__(self, "recorded_from", self.published_on)
        if self.recorded_from < self.published_on:
            raise ValueError("recorded_from cannot precede publication date")
        if self.recorded_until is not None and self.recorded_until <= self.recorded_from:
            raise ValueError("recorded_until must be later than recorded_from (exclusive)")

        if not isinstance(self.facts, tuple) or not self.facts:
            raise ValueError("facts must be a non-empty tuple")
        if any(not isinstance(item, ScheduleFact) for item in self.facts):
            raise TypeError("facts must contain ScheduleFact instances")
        keys = [item.key for item in self.facts]
        if len(keys) != len(set(keys)):
            raise ValueError("fact keys must be unique within a schedule")

        if not isinstance(self.supersedes_schedule_ids, tuple):
            raise TypeError("supersedes_schedule_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.supersedes_schedule_ids):
            raise ValueError("superseded schedule IDs must be non-empty strings")
        if len(self.supersedes_schedule_ids) != len(set(self.supersedes_schedule_ids)):
            raise ValueError("superseded schedule IDs must be unique")
        if self.schedule_id in self.supersedes_schedule_ids:
            raise ValueError("a schedule cannot supersede itself")

    def fact(self, key: str) -> ScheduleFact:
        for item in self.facts:
            if item.key == key:
                return item
        raise KeyError(key)

    def applies_on(self, instrument: str, trading_date: date) -> bool:
        if instrument != self.instrument or trading_date < self.effective_from:
            return False
        return self.effective_until is None or trading_date <= self.effective_until

    def known_on(self, knowledge_date: date) -> bool:
        assert self.recorded_from is not None
        return (
            self.recorded_from <= knowledge_date
            and (self.recorded_until is None or knowledge_date < self.recorded_until)
        )


class ScheduleUnavailableError(LookupError):
    """No schedule version is valid and known for the requested query."""


def _inclusive_validity_overlaps(left: ScheduleVersion, right: ScheduleVersion) -> bool:
    left_end = left.effective_until or date.max
    right_end = right.effective_until or date.max
    return left.effective_from <= right_end and right.effective_from <= left_end


def _exclusive_knowledge_overlaps(left: ScheduleVersion, right: ScheduleVersion) -> bool:
    assert left.recorded_from is not None and right.recorded_from is not None
    left_end = left.recorded_until or date.max
    right_end = right.recorded_until or date.max
    return left.recorded_from < right_end and right.recorded_from < left_end


@dataclass(frozen=True, slots=True)
class ScheduleRegistry:
    """Immutable bitemporal registry with explicit source supersession."""

    versions: tuple[ScheduleVersion, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.versions, tuple) or not self.versions:
            raise ValueError("versions must be a non-empty tuple")
        if any(not isinstance(item, ScheduleVersion) for item in self.versions):
            raise TypeError("versions must contain ScheduleVersion instances")

        ids = [item.schedule_id for item in self.versions]
        if len(ids) != len(set(ids)):
            raise ValueError("schedule_id values must be unique")
        by_id = {item.schedule_id: item for item in self.versions}

        for index, left in enumerate(self.versions):
            for right in self.versions[index + 1:]:
                if (
                    left.instrument == right.instrument
                    and _inclusive_validity_overlaps(left, right)
                    and _exclusive_knowledge_overlaps(left, right)
                ):
                    raise ValueError(
                        "schedule versions overlap in both valid time and transaction time"
                    )

        for item in self.versions:
            for superseded_id in item.supersedes_schedule_ids:
                if superseded_id not in by_id:
                    raise ValueError(f"unknown superseded schedule ID: {superseded_id}")
                superseded = by_id[superseded_id]
                if superseded.instrument != item.instrument:
                    raise ValueError("a schedule may supersede only the same instrument")

        # Detect cycles before checking edge chronology, so cyclic graphs receive
        # the precise structural error rather than an incidental date-order error.
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(schedule_id: str) -> None:
            if schedule_id in visiting:
                raise ValueError("supersession graph must be acyclic")
            if schedule_id in visited:
                return
            visiting.add(schedule_id)
            for parent_id in by_id[schedule_id].supersedes_schedule_ids:
                visit(parent_id)
            visiting.remove(schedule_id)
            visited.add(schedule_id)

        for schedule_id in ids:
            visit(schedule_id)

        for item in self.versions:
            for superseded_id in item.supersedes_schedule_ids:
                superseded = by_id[superseded_id]
                assert item.recorded_from is not None
                assert superseded.recorded_from is not None
                if item.recorded_from <= superseded.recorded_from:
                    raise ValueError("superseding schedule must be recorded later")

    def resolve(
        self,
        instrument: str,
        trading_date: date,
        known_as_of: date | None = None,
    ) -> ScheduleVersion:
        """Resolve by market date and optional knowledge cut-off.

        If known_as_of is omitted, the latest registry knowledge is used.
        This default preserves the V1 call shape while enabling point-in-time
        reconstruction when a cut-off date is supplied.
        """
        if not isinstance(trading_date, date) or isinstance(trading_date, datetime):
            raise TypeError("trading_date must be a date")
        if known_as_of is None:
            knowledge_date = date.max
        elif not isinstance(known_as_of, date) or isinstance(known_as_of, datetime):
            raise TypeError("known_as_of must be a date or None")
        else:
            knowledge_date = known_as_of

        matches = [
            item for item in self.versions
            if item.applies_on(instrument, trading_date) and item.known_on(knowledge_date)
        ]
        if len(matches) > 1:
            raise RuntimeError(
                "registry invariant violated: multiple schedules matched valid and knowledge time"
            )
        if not matches:
            raise ScheduleUnavailableError(
                f"no schedule for instrument={instrument!r} on {trading_date.isoformat()} "
                f"as known on {knowledge_date.isoformat()}"
            )
        return matches[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "2.0",
            "temporal_semantics": {
                "valid_time": "inclusive calendar dates",
                "transaction_time": "[recorded_from, recorded_until), exclusive end",
            },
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
                    "recorded_from": item.recorded_from.isoformat(),
                    "recorded_until": (
                        item.recorded_until.isoformat()
                        if item.recorded_until is not None else None
                    ),
                    "supersedes_schedule_ids": list(item.supersedes_schedule_ids),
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
                for item in sorted(
                    self.versions,
                    key=lambda version: (
                        version.instrument,
                        version.effective_from,
                        version.recorded_from,
                        version.schedule_id,
                    ),
                )
            ],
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
                    recorded_from=(
                        date.fromisoformat(item["recorded_from"])
                        if item.get("recorded_from") else None
                    ),
                    recorded_until=(
                        date.fromisoformat(item["recorded_until"])
                        if item.get("recorded_until") else None
                    ),
                    supersedes_schedule_ids=tuple(item.get("supersedes_schedule_ids", ())),
                )
                for item in payload["versions"]
            )
            return cls(versions=versions)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid schedule registry payload: {exc}") from exc

"""Point-in-time resolution of exchange calendars from the bitemporal schedule registry.

Schedule publication metadata has date precision, not intraday precision. To
avoid same-day look-ahead, a schedule is eligible only from the day before the
decision's exchange-local date. Valid time and knowledge time are independent:
late events can be classified against their own event date using what was
known at the later decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from qmsi.market_calendar import TradingCalendar
from qmsi.calendar_artifact_registry import (
    CalendarArtifactRegistry,
    CalendarArtifactVersion,
)
from typing import Mapping
from qmsi.schedule_registry import ScheduleRegistry, ScheduleVersion


class CalendarResolutionError(LookupError):
    """The schedule/calendar pair cannot be resolved without temporal leakage."""


@dataclass(frozen=True, slots=True)
class ResolvedTradingCalendar:
    """Calendar selected for a valid-time instant under a knowledge-time cutoff."""

    decision_timestamp: datetime
    trading_date: date
    knowledge_cutoff: date
    schedule: ScheduleVersion
    calendar: TradingCalendar
    valid_timestamp: datetime | None = None
    artifact: CalendarArtifactVersion | None = None

    def __post_init__(self) -> None:
        for name in ("decision_timestamp", "valid_timestamp"):
            value = getattr(self, name)
            if value is not None and (
                value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{name} must be timezone-aware")
        if not isinstance(self.schedule, ScheduleVersion):
            raise TypeError("schedule must be a ScheduleVersion")
        if not isinstance(self.calendar, TradingCalendar):
            raise TypeError("calendar must be a TradingCalendar")
        if self.artifact is not None:
            if not isinstance(self.artifact, CalendarArtifactVersion):
                raise TypeError("artifact must be a CalendarArtifactVersion")
            if self.artifact.calendar != self.calendar:
                raise ValueError("resolved calendar must equal the selected immutable artifact")
            if self.artifact.schedule_id != self.schedule.schedule_id:
                raise ValueError("calendar artifact schedule_id does not match schedule")
            if not self.artifact.valid_on(self.trading_date):
                raise ValueError("calendar artifact is not valid for trading_date")
            if not self.artifact.known_on(self.knowledge_cutoff):
                raise ValueError("calendar artifact was not known at knowledge_cutoff")
        valid_instant = self.valid_timestamp or self.decision_timestamp
        zone = ZoneInfo(self.schedule.timezone_name)
        valid_date = valid_instant.astimezone(zone).date()
        knowledge_date = self.decision_timestamp.astimezone(zone).date()
        if self.trading_date != valid_date:
            raise ValueError("trading_date must match the exchange-local valid-time date")
        if self.knowledge_cutoff != knowledge_date - timedelta(days=1):
            raise ValueError("knowledge_cutoff must be the conservative prior decision-local date")
        if not self.schedule.applies_on(self.schedule.instrument, self.trading_date):
            raise ValueError("resolved schedule is not valid for trading_date")
        if not self.schedule.known_on(self.knowledge_cutoff):
            raise ValueError("resolved schedule was not known at knowledge_cutoff")
        if self.calendar.timezone_name != self.schedule.timezone_name:
            raise ValueError("calendar and schedule timezones do not match")
        sessions = [
            item for item in self.calendar.sessions
            if item.session_date == self.trading_date
        ]
        non_trading = [
            item for item in self.calendar.non_trading_days
            if item.session_date == self.trading_date
        ]
        if len(sessions) + len(non_trading) != 1:
            raise ValueError(
                "calendar must contain exactly one session or non-trading declaration "
                "for trading_date"
            )
        if sessions:
            if (
                sessions[0].schedule_id != self.schedule.schedule_id
                or sessions[0].source_reference != self.schedule.source_reference
            ):
                raise ValueError("calendar session provenance does not match schedule")
        elif non_trading[0].source_reference != self.schedule.source_reference:
            raise ValueError("non-trading provenance does not match schedule")


def resolve_calendar_for_timestamp(
    registry: ScheduleRegistry,
    calendars_by_schedule_id: Mapping[str, TradingCalendar] | CalendarArtifactRegistry,
    *,
    instrument: str,
    valid_timestamp: datetime,
    knowledge_as_of_timestamp: datetime,
) -> ResolvedTradingCalendar:
    """Resolve the calendar for one valid-time instant using a later knowledge time.

    Both timestamps must be timezone-aware. Because publication and registry
    transaction timestamps are date-only, the cutoff is the exchange-local
    calendar date immediately preceding knowledge_as_of_timestamp. This is
    intentionally conservative for decisions made on the publication date.
    """
    if not isinstance(registry, ScheduleRegistry):
        raise TypeError("registry must be a ScheduleRegistry")
    if not isinstance(calendars_by_schedule_id, (dict, CalendarArtifactRegistry)):
        raise TypeError("calendars_by_schedule_id must be a mapping or CalendarArtifactRegistry")
    if not isinstance(instrument, str) or not instrument.strip():
        raise ValueError("instrument must be a non-empty string")
    for name, value in (
        ("valid_timestamp", valid_timestamp),
        ("knowledge_as_of_timestamp", knowledge_as_of_timestamp),
    ):
        if not isinstance(value, datetime):
            raise TypeError(f"{name} must be a datetime")
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f"{name} must be timezone-aware")

    candidate_versions = [
        item for item in registry.versions if item.instrument == instrument
    ]
    if not candidate_versions:
        raise CalendarResolutionError(
            f"no schedule versions registered for instrument={instrument!r}"
        )
    timezone_names = {item.timezone_name for item in candidate_versions}
    if len(timezone_names) != 1:
        raise CalendarResolutionError(
            "instrument schedule versions disagree on exchange timezone"
        )
    timezone_name = next(iter(timezone_names))
    exchange_zone = ZoneInfo(timezone_name)
    trading_date = valid_timestamp.astimezone(exchange_zone).date()
    knowledge_date = knowledge_as_of_timestamp.astimezone(exchange_zone).date()
    knowledge_cutoff = knowledge_date - timedelta(days=1)

    try:
        schedule = registry.resolve(
            instrument, trading_date, known_as_of=knowledge_cutoff
        )
    except LookupError as exc:
        raise CalendarResolutionError(
            f"no schedule for valid date {trading_date.isoformat()} was certainly "
            f"known by {knowledge_cutoff.isoformat()}"
        ) from exc

    artifact = None
    if isinstance(calendars_by_schedule_id, CalendarArtifactRegistry):
        try:
            artifact = calendars_by_schedule_id.resolve(
                schedule.schedule_id, trading_date, knowledge_cutoff
            )
        except LookupError as exc:
            raise CalendarResolutionError(
                f"no calendar artifact for schedule_id={schedule.schedule_id!r}, "
                f"valid_date={trading_date.isoformat()}, "
                f"known_as_of={knowledge_cutoff.isoformat()}"
            ) from exc
        calendar = artifact.calendar
    else:
        calendar = calendars_by_schedule_id.get(schedule.schedule_id)
        if calendar is None:
            raise CalendarResolutionError(
                f"no TradingCalendar supplied for schedule_id={schedule.schedule_id!r}"
            )
        if not isinstance(calendar, TradingCalendar):
            raise TypeError("calendar mapping values must be TradingCalendar instances")
    if calendar.timezone_name != schedule.timezone_name:
        raise CalendarResolutionError("calendar timezone does not match schedule timezone")

    sessions = [
        session for session in calendar.sessions
        if session.session_date == trading_date
    ]
    non_trading = [
        item for item in calendar.non_trading_days
        if item.session_date == trading_date
    ]
    if len(sessions) + len(non_trading) != 1:
        raise CalendarResolutionError(
            "calendar must contain exactly one session or non-trading declaration "
            f"for valid date {trading_date.isoformat()}"
        )
    if sessions:
        session = sessions[0]
        if session.schedule_id != schedule.schedule_id:
            raise CalendarResolutionError(
                "session schedule_id does not match point-in-time registry resolution"
            )
        if session.source_reference != schedule.source_reference:
            raise CalendarResolutionError(
                "session source_reference does not match resolved schedule publication"
            )
    elif non_trading[0].source_reference != schedule.source_reference:
        raise CalendarResolutionError(
            "non-trading source_reference does not match resolved schedule publication"
        )

    return ResolvedTradingCalendar(
        decision_timestamp=knowledge_as_of_timestamp,
        trading_date=trading_date,
        knowledge_cutoff=knowledge_cutoff,
        schedule=schedule,
        calendar=calendar,
        valid_timestamp=valid_timestamp,
        artifact=artifact,
    )


def resolve_calendar_for_decision(
    registry: ScheduleRegistry,
    calendars_by_schedule_id: dict[str, TradingCalendar],
    *,
    instrument: str,
    decision_timestamp: datetime,
) -> ResolvedTradingCalendar:
    """Resolve the calendar valid at a decision using only prior-day knowledge."""
    return resolve_calendar_for_timestamp(
        registry,
        calendars_by_schedule_id,
        instrument=instrument,
        valid_timestamp=decision_timestamp,
        knowledge_as_of_timestamp=decision_timestamp,
    )

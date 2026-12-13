"""Point-in-time resolution of exchange calendars from the bitemporal schedule registry.

Schedule publication metadata has date precision, not intraday precision. To
avoid same-day look-ahead, a schedule is eligible only from the next exchange
local calendar day after its recorded date.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from qmsi.market_calendar import TradingCalendar
from qmsi.schedule_registry import ScheduleRegistry, ScheduleVersion


class CalendarResolutionError(LookupError):
    """The schedule/calendar pair cannot be resolved without temporal leakage."""


@dataclass(frozen=True, slots=True)
class ResolvedTradingCalendar:
    """Calendar selected using only schedule knowledge available at a decision."""

    decision_timestamp: datetime
    trading_date: date
    knowledge_cutoff: date
    schedule: ScheduleVersion
    calendar: TradingCalendar

    def __post_init__(self) -> None:
        if self.decision_timestamp.tzinfo is None or self.decision_timestamp.utcoffset() is None:
            raise ValueError("decision_timestamp must be timezone-aware")
        if not isinstance(self.schedule, ScheduleVersion):
            raise TypeError("schedule must be a ScheduleVersion")
        if not isinstance(self.calendar, TradingCalendar):
            raise TypeError("calendar must be a TradingCalendar")
        local_date = self.decision_timestamp.astimezone(
            ZoneInfo(self.schedule.timezone_name)
        ).date()
        if self.trading_date != local_date:
            raise ValueError("trading_date must match the exchange-local decision date")
        if self.knowledge_cutoff != local_date - timedelta(days=1):
            raise ValueError("knowledge_cutoff must be the conservative prior local date")
        if not self.schedule.applies_on(self.schedule.instrument, self.trading_date):
            raise ValueError("resolved schedule is not valid for trading_date")
        if not self.schedule.known_on(self.knowledge_cutoff):
            raise ValueError("resolved schedule was not known at knowledge_cutoff")
        if self.calendar.timezone_name != self.schedule.timezone_name:
            raise ValueError("calendar and schedule timezones do not match")


def resolve_calendar_for_decision(
    registry: ScheduleRegistry,
    calendars_by_schedule_id: dict[str, TradingCalendar],
    *,
    instrument: str,
    decision_timestamp: datetime,
) -> ResolvedTradingCalendar:
    """Resolve the schedule and matching calendar for one point-in-time decision.

    published_on and recorded_from are dates. Since their intraday publication
    and ingestion times are unknown, the resolver uses the previous exchange-
    local date as the knowledge cutoff. A schedule recorded on the decision's
    local date is not assumed to have been available yet.

    The registry supplies schedule identity and valid/known intervals. The
    supplied TradingCalendar supplies explicit session/segment boundaries;
    this function does not infer those boundaries from schedule facts.
    """
    if not isinstance(registry, ScheduleRegistry):
        raise TypeError("registry must be a ScheduleRegistry")
    if not isinstance(calendars_by_schedule_id, dict):
        raise TypeError("calendars_by_schedule_id must be a dict")
    if not isinstance(instrument, str) or not instrument.strip():
        raise ValueError("instrument must be a non-empty string")
    if not isinstance(decision_timestamp, datetime):
        raise TypeError("decision_timestamp must be a datetime")
    if decision_timestamp.tzinfo is None or decision_timestamp.utcoffset() is None:
        raise ValueError("decision_timestamp must be timezone-aware")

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
    trading_date = decision_timestamp.astimezone(ZoneInfo(timezone_name)).date()
    knowledge_cutoff = trading_date - timedelta(days=1)

    try:
        schedule = registry.resolve(
            instrument, trading_date, known_as_of=knowledge_cutoff
        )
    except LookupError as exc:
        raise CalendarResolutionError(
            "no schedule was both valid for the trading date and certainly "
            f"known by {knowledge_cutoff.isoformat()}"
        ) from exc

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
            "for the decision's exchange-local date"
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
        decision_timestamp=decision_timestamp,
        trading_date=trading_date,
        knowledge_cutoff=knowledge_cutoff,
        schedule=schedule,
        calendar=calendar,
    )

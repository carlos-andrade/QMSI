"""Pre-calculation integrity checks for scoped QMSI trade-event streams.

The validator detects observable inconsistencies. It does not infer missing
exchange sequence numbers, reconcile corrections, or prove feed completeness.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Sequence

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import EventAction


class IntegritySeverity(StrEnum):
    ERROR = "ERROR"
    WARNING = "WARNING"


@dataclass(frozen=True, slots=True)
class IntegrityIssue:
    code: str
    severity: IntegritySeverity
    message: str
    event_index: int | None = None


@dataclass(frozen=True, slots=True)
class EventIntegrityReport:
    """Auditable summary of checks applied to one ordered event stream."""

    accepted: bool
    event_count: int
    trade_count: int
    correction_count: int
    cancellation_count: int
    missing_trade_id_count: int
    duplicate_trade_ids: tuple[str, ...]
    receive_timestamp_count: int
    latest_receive_timestamp: datetime | None
    first_event_timestamp: datetime
    last_event_timestamp: datetime
    issues: tuple[IntegrityIssue, ...]

    @property
    def receive_time_coverage(self) -> float:
        """Fraction of input events carrying receive_timestamp."""
        return self.receive_timestamp_count / self.event_count


def validate_scoped_tick_stream(
    events: Sequence[SessionScopedTickEvent],
    *,
    decision_timestamp: datetime | None = None,
    require_receive_timestamps: bool = False,
    allow_auctions: bool = True,
    require_single_continuous_segment: bool = False,
) -> EventIntegrityReport:
    """Check identity, order, IDs, event actions, calendar scope and causality.

    Sequence-number gaps are intentionally not evaluated: contiguity semantics
    must be established for each source before a gap can be called a loss.
    """
    stream = tuple(events)
    if not stream:
        raise ValueError("events cannot be empty")
    if any(not isinstance(item, SessionScopedTickEvent) for item in stream):
        raise TypeError("events must contain SessionScopedTickEvent instances")
    if not isinstance(require_receive_timestamps, bool):
        raise TypeError("require_receive_timestamps must be bool")
    if not isinstance(allow_auctions, bool):
        raise TypeError("allow_auctions must be bool")
    if not isinstance(require_single_continuous_segment, bool):
        raise TypeError("require_single_continuous_segment must be bool")
    if decision_timestamp is not None:
        if not isinstance(decision_timestamp, datetime):
            raise TypeError("decision_timestamp must be datetime")
        if decision_timestamp.tzinfo is None or decision_timestamp.utcoffset() is None:
            raise ValueError("decision_timestamp must be timezone-aware")
        if decision_timestamp.utcoffset().total_seconds() != 0:
            raise ValueError("decision_timestamp must be normalized to UTC")

    issues: list[IntegrityIssue] = []
    first = stream[0]
    identity = (
        first.event.source_id, first.event.symbol, first.event.contract,
        first.session_id, first.calendar_version,
    )
    trade_ids: set[str] = set()
    duplicates: set[str] = set()
    missing_trade_id_count = 0
    receive_count = 0
    receive_times: list[datetime] = []
    trade_count = correction_count = cancellation_count = 0
    continuous_segments: set[str] = set()

    for index, item in enumerate(stream):
        event = item.event
        current_identity = (
            event.source_id, event.symbol, event.contract,
            item.session_id, item.calendar_version,
        )
        if current_identity != identity:
            issues.append(IntegrityIssue(
                "MIXED_STREAM_IDENTITY", IntegritySeverity.ERROR,
                "source, symbol, contract, session and calendar must remain constant",
                index,
            ))
        if item.session_id is None or item.calendar_version is None:
            issues.append(IntegrityIssue(
                "MISSING_SESSION_SCOPE", IntegritySeverity.ERROR,
                "event has no versioned session attribution", index,
            ))
        if item.session_open_timestamp is None or item.session_close_timestamp is None:
            issues.append(IntegrityIssue(
                "MISSING_SESSION_BOUNDARIES", IntegritySeverity.ERROR,
                "event has no session boundary metadata", index,
            ))
        elif not (
            item.session_open_timestamp <= event.event_timestamp
            < item.session_close_timestamp
        ):
            issues.append(IntegrityIssue(
                "OUTSIDE_SESSION", IntegritySeverity.ERROR,
                "event timestamp is outside declared session boundaries", index,
            ))

        if item.segment_status is CalendarStatus.CONTINUOUS:
            if not item.segment_id or item.segment_open_timestamp is None or item.segment_close_timestamp is None:
                issues.append(IntegrityIssue(
                    "INCOMPLETE_CONTINUOUS_SEGMENT", IntegritySeverity.ERROR,
                    "CONTINUOUS event requires segment ID and boundaries", index,
                ))
            else:
                continuous_segments.add(item.segment_id)
                if not (
                    item.segment_open_timestamp <= event.event_timestamp
                    < item.segment_close_timestamp
                ):
                    issues.append(IntegrityIssue(
                        "OUTSIDE_SEGMENT", IntegritySeverity.ERROR,
                        "event timestamp is outside declared segment boundaries", index,
                    ))
        elif item.segment_status is CalendarStatus.AUCTION and allow_auctions:
            pass
        else:
            issues.append(IntegrityIssue(
                "NON_ALLOWED_SEGMENT", IntegritySeverity.ERROR,
                "event is not in an allowed CONTINUOUS/AUCTION segment", index,
            ))

        if index:
            previous = stream[index - 1].event
            if event.event_timestamp < previous.event_timestamp:
                issues.append(IntegrityIssue(
                    "EVENT_TIME_REGRESSION", IntegritySeverity.ERROR,
                    "event timestamps must be nondecreasing", index,
                ))
            elif event.event_timestamp == previous.event_timestamp:
                prior_seq = previous.sequence_number
                current_seq = event.sequence_number
                if prior_seq is None or current_seq is None or current_seq <= prior_seq:
                    issues.append(IntegrityIssue(
                        "AMBIGUOUS_EQUAL_TIMESTAMP_ORDER", IntegritySeverity.ERROR,
                        "equal timestamps require increasing sequence numbers", index,
                    ))

        if event.event_action is EventAction.TRADE:
            trade_count += 1
            if event.trade_id is None:
                missing_trade_id_count += 1
            elif event.trade_id in trade_ids:
                duplicates.add(event.trade_id)
                issues.append(IntegrityIssue(
                    "DUPLICATE_TRADE_ID", IntegritySeverity.ERROR,
                    f"trade_id {event.trade_id!r} appears more than once", index,
                ))
            else:
                trade_ids.add(event.trade_id)
        elif event.event_action is EventAction.CORRECTION:
            correction_count += 1
            issues.append(IntegrityIssue(
                "UNRECONCILED_CORRECTION", IntegritySeverity.ERROR,
                "correction event requires reconciliation before channel calculation", index,
            ))
        elif event.event_action is EventAction.CANCEL:
            cancellation_count += 1
            issues.append(IntegrityIssue(
                "UNRECONCILED_CANCELLATION", IntegritySeverity.ERROR,
                "cancellation event requires reconciliation before channel calculation", index,
            ))

        if decision_timestamp is not None:
            if event.event_timestamp > decision_timestamp:
                issues.append(IntegrityIssue(
                    "EVENT_AFTER_DECISION", IntegritySeverity.ERROR,
                    "event timestamp exceeds decision timestamp", index,
                ))
        if event.receive_timestamp is None:
            if require_receive_timestamps:
                issues.append(IntegrityIssue(
                    "MISSING_RECEIVE_TIMESTAMP", IntegritySeverity.ERROR,
                    "receive timestamp is required by the selected validation policy", index,
                ))
        else:
            receive_count += 1
            receive_times.append(event.receive_timestamp)
            if decision_timestamp is not None and event.receive_timestamp > decision_timestamp:
                issues.append(IntegrityIssue(
                    "RECEIVE_AFTER_DECISION", IntegritySeverity.ERROR,
                    "receive timestamp exceeds decision timestamp", index,
                ))

    if require_single_continuous_segment and (
        len(continuous_segments) != 1
        or any(item.segment_status is not CalendarStatus.CONTINUOUS for item in stream)
    ):
        issues.append(IntegrityIssue(
            "NOT_SINGLE_CONTINUOUS_SEGMENT", IntegritySeverity.ERROR,
            "policy requires exactly one CONTINUOUS segment and no other segment types",
        ))

    return EventIntegrityReport(
        accepted=not any(issue.severity is IntegritySeverity.ERROR for issue in issues),
        event_count=len(stream),
        trade_count=trade_count,
        correction_count=correction_count,
        cancellation_count=cancellation_count,
        missing_trade_id_count=missing_trade_id_count,
        duplicate_trade_ids=tuple(sorted(duplicates)),
        receive_timestamp_count=receive_count,
        latest_receive_timestamp=max(receive_times) if receive_times else None,
        first_event_timestamp=stream[0].event.event_timestamp,
        last_event_timestamp=stream[-1].event.event_timestamp,
        issues=tuple(issues),
    )

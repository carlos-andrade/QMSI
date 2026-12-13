from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.market_calendar import (
    CalendarSession,
    SegmentType,
    TradingCalendar,
    TradingSegment,
)
from qmsi.tick_contract import TickEvent
from qmsi.validation.revision_session_bridge import (
    ReconciledSessionFrame,
    scope_reconciled_trade_views,
)
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotParameters,
)
from qmsi.validation.revision_snapshot_bridge import (
    build_snapshots_from_reconciled_session_views,
)


UTC = timezone.utc
OPEN = datetime(2026, 12, 10, 13, 0, tzinfo=UTC)
DECISION = OPEN + timedelta(minutes=3)


def _calendar():
    return TradingCalendar(
        market="B3",
        timezone_name="America/Sao_Paulo",
        calendar_version="test-calendar-v1",
        source="synthetic-test",
        source_reference="fixture",
        sessions=(
            CalendarSession(
                session_id="B3-2026-12-10",
                session_date=date(2026, 12, 10),
                open_timestamp=OPEN,
                close_timestamp=OPEN + timedelta(hours=8),
                segments=(
                    TradingSegment(
                        segment_id="continuous-1",
                        segment_type=SegmentType.CONTINUOUS,
                        start_timestamp=OPEN,
                        end_timestamp=OPEN + timedelta(hours=8),
                    ),
                ),
            ),
        ),
    )


def _events():
    return tuple(
        TickEvent(
            event_timestamp=OPEN + timedelta(minutes=minute),
            receive_timestamp=OPEN + timedelta(minutes=minute, seconds=1),
            symbol="WIN",
            contract="WINZ26",
            price=Decimal(price),
            quantity=Decimal("1"),
            source_id="feed-a",
            trade_id=f"trade-{minute}",
        )
        for minute, price in ((1, "100000"), (2, "100005"))
    )


def _attestation():
    return SessionCompletenessAttestation(
        source_id="feed-a",
        symbol="WIN",
        contract="WINZ26",
        session_id="B3-2026-12-10",
        calendar_version="test-calendar-v1",
        session_open_timestamp=OPEN,
        verified_through_timestamp=DECISION,
        evidence_ref="synthetic-attestation",
    )


def test_builds_snapshot_from_each_full_reconciled_view_without_arrival_carry():
    calendar = _calendar()
    events = _events()
    frame = ReconciledSessionFrame(
        decision_timestamp=DECISION,
        active_scoped_events=tuple(
            __import__("qmsi.session", fromlist=["scope_tick_events_with_calendar"])
            .scope_tick_events_with_calendar(events, calendar)
        ),
        inactive_trade_ids=("cancelled-9",),
        applied_revision_ids=("revision-3",),
        quarantined_event_count=0,
    )

    result = build_snapshots_from_reconciled_session_views(
        (frame,),
        calendar,
        SnapshotParameters(trade_window_size=2, risk_duration=timedelta(minutes=5)),
        completeness_attestations={"B3-2026-12-10": _attestation()},
    )[0]

    assert result.snapshot is not None
    assert result.snapshot.decision_timestamp == DECISION
    assert result.inactive_trade_ids == ("cancelled-9",)
    assert result.applied_revision_ids == ("revision-3",)
    assert result.late_arrival_count is None


def test_rejects_reconciled_view_with_event_received_after_decision():
    calendar = _calendar()
    event = TickEvent(
        event_timestamp=OPEN + timedelta(minutes=1),
        receive_timestamp=DECISION + timedelta(seconds=1),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("100000"),
        quantity=Decimal("1"),
        source_id="feed-a",
        trade_id="late",
    )
    frame = scope_reconciled_trade_views(
        (type("Frame", (), {
            "decision_timestamp": DECISION,
            "active_events": (event,),
            "inactive_trade_ids": (),
            "applied_revision_ids": (),
        })(),),
        calendar,
    )
    # The session bridge itself must reject the late event before snapshotting.
    assert frame == ()

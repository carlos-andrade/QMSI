"""Synthetic integration tests for the five-channel snapshot orchestrator."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from qmsi.market_calendar import (
    CalendarSession, SegmentType, TradingCalendar, TradingSegment,
)
from qmsi.tick_contract import AggressorSide, TickEvent
from qmsi.validation.replay import ReplayClock, replay_at_decisions
from qmsi.validation.replay_calendar import scope_operational_replay
from qmsi.validation.snapshot import ChannelId, ObservationStatus
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotParameters,
    build_snapshots_from_replay,
)


UTC = timezone.utc
T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def make_calendar():
    session = CalendarSession(
        session_id="S-1",
        session_date=date(2026, 12, 14),
        open_timestamp=T0,
        close_timestamp=T0 + timedelta(hours=4),
        segments=(
            TradingSegment("C-1", SegmentType.CONTINUOUS,
                           T0, T0 + timedelta(hours=2)),
            TradingSegment("A-1", SegmentType.AUCTION,
                           T0 + timedelta(hours=2),
                           T0 + timedelta(hours=2, minutes=5)),
            TradingSegment("C-2", SegmentType.CONTINUOUS,
                           T0 + timedelta(hours=2, minutes=5),
                           T0 + timedelta(hours=4)),
        ),
    )
    return TradingCalendar(
        market="B3_DERIVATIVES",
        timezone_name="America/Sao_Paulo",
        calendar_version="SYNTH-CAL-1",
        source="synthetic",
        source_reference="synthetic-test",
        sessions=(session,),
    )


def make_events():
    values = (100, 101, 100, 102, 103, 104, 103, 105)
    events = []
    for i, price in enumerate(values):
        ts = T0 + timedelta(seconds=i * 10)
        events.append(TickEvent(
            event_timestamp=ts,
            receive_timestamp=ts + timedelta(seconds=1),
            symbol="WIN",
            contract="WINZ26",
            price=Decimal(str(price)),
            quantity=Decimal(i + 1),
            source_id="synthetic-feed",
            trade_id=f"T{i}",
            sequence_number=i + 1,
            aggressor_side=AggressorSide.BUY if i % 2 == 0 else AggressorSide.SELL,
            aggressor_method="SYNTHETIC-FEED-LABEL",
        ))
    return tuple(events)


def build_frames(events, calendar, decisions):
    replay = replay_at_decisions(
        events, decisions, clock=ReplayClock.RECEIVE_TIME
    )
    return scope_operational_replay(replay, calendar)


def attestation(calendar):
    session = calendar.sessions[0]
    return SessionCompletenessAttestation(
        source_id="synthetic-feed",
        symbol="WIN",
        contract="WINZ26",
        session_id=session.session_id,
        calendar_version=calendar.calendar_version,
        session_open_timestamp=session.open_timestamp,
        verified_through_timestamp=session.close_timestamp,
        evidence_ref="synthetic-reconciliation-evidence",
    )


def test_builds_synchronized_five_channel_snapshot_from_synthetic_ticks():
    calendar = make_calendar()
    decisions = (T0 + timedelta(seconds=71),)
    result = build_snapshots_from_replay(
        build_frames(make_events(), calendar, decisions),
        calendar,
        SnapshotParameters(4, timedelta(seconds=30), 3),
        completeness_attestations={"S-1": attestation(calendar)},
    )[0]
    assert result.snapshot is not None
    assert result.snapshot.decision_timestamp == decisions[0]
    assert set(result.snapshot.observations) == set(ChannelId)
    assert all(
        item.status is ObservationStatus.AVAILABLE
        for item in result.snapshot.observations.values()
    )


def test_missing_l_attestation_keeps_other_channels_and_marks_l_unavailable():
    calendar = make_calendar()
    decisions = (T0 + timedelta(seconds=71),)
    result = build_snapshots_from_replay(
        build_frames(make_events(), calendar, decisions),
        calendar,
        SnapshotParameters(4, timedelta(seconds=30), 3),
    )[0]
    assert result.snapshot is not None
    assert result.snapshot.observations[ChannelId.L].status is ObservationStatus.UNAVAILABLE
    assert result.snapshot.observations[ChannelId.P].status is ObservationStatus.AVAILABLE


def test_incomplete_r_warmup_is_unavailable_without_invalidating_other_channels():
    calendar = make_calendar()
    decisions = (T0 + timedelta(seconds=31),)
    result = build_snapshots_from_replay(
        build_frames(make_events()[:4], calendar, decisions),
        calendar,
        SnapshotParameters(3, timedelta(seconds=30), 4),
    )[0]
    assert result.snapshot is not None
    assert result.snapshot.observations[ChannelId.R].status is ObservationStatus.UNAVAILABLE
    assert result.snapshot.observations[ChannelId.P].status is ObservationStatus.AVAILABLE


def test_decision_during_auction_does_not_emit_continuous_snapshot():
    calendar = make_calendar()
    decisions = (T0 + timedelta(hours=2, seconds=30),)
    result = build_snapshots_from_replay(
        build_frames((), calendar, decisions),
        calendar,
        SnapshotParameters(4, timedelta(seconds=30), 3),
    )[0]
    assert result.snapshot is None
    assert "CONTINUOUS" in result.unavailable_reason


def test_late_arrival_is_sorted_only_in_the_visible_calculation_view():
    calendar = make_calendar()
    base = make_events()
    late = TickEvent(
        event_timestamp=T0 + timedelta(seconds=5),
        receive_timestamp=T0 + timedelta(seconds=25),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("99"),
        quantity=Decimal("2"),
        source_id="synthetic-feed",
        trade_id="LATE",
        sequence_number=99,
        aggressor_side=AggressorSide.BUY,
        aggressor_method="SYNTHETIC-FEED-LABEL",
    )
    events = (base[0], base[1], base[2], late, *base[3:])
    decisions = (T0 + timedelta(seconds=5), T0 + timedelta(seconds=25),
                 T0 + timedelta(seconds=71))
    frames = build_frames(events, calendar, decisions)
    results = build_snapshots_from_replay(
        frames, calendar, SnapshotParameters(3, timedelta(seconds=30), 3)
    )
    assert results[1].late_arrival_count == 1
    assert frames[0].newly_scoped_events[0].event.trade_id == "T0"
    assert [item.event.trade_id for item in frames[1].newly_scoped_events] == [
        "T1", "T2", "LATE"
    ]


def test_session_attestation_must_match_source_identity():
    calendar = make_calendar()
    bad = SessionCompletenessAttestation(
        source_id="other-feed",
        symbol="WIN",
        contract="WINZ26",
        session_id="S-1",
        calendar_version=calendar.calendar_version,
        session_open_timestamp=T0,
        verified_through_timestamp=T0 + timedelta(hours=4),
        evidence_ref="wrong-source",
    )
    result = build_snapshots_from_replay(
        build_frames(make_events(), calendar, (T0 + timedelta(seconds=71),)),
        calendar,
        SnapshotParameters(4, timedelta(seconds=30), 3),
        completeness_attestations={"S-1": bad},
    )[0]
    assert result.snapshot is not None
    assert result.snapshot.observations[ChannelId.L].status is ObservationStatus.UNAVAILABLE



def test_auction_events_are_excluded_from_quarantine_count():
    calendar = make_calendar()
    auction_time = T0 + timedelta(hours=2, minutes=1)
    auction_event = TickEvent(
        event_timestamp=auction_time,
        receive_timestamp=auction_time + timedelta(seconds=1),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("101"),
        quantity=Decimal("1"),
        source_id="synthetic-feed",
        trade_id="AUCTION-1",
        sequence_number=1,
        aggressor_side=AggressorSide.UNKNOWN,
    )
    decision = T0 + timedelta(hours=2, minutes=6)
    result = build_snapshots_from_replay(
        build_frames((auction_event,), calendar, (decision,)),
        calendar,
        SnapshotParameters(3, timedelta(seconds=30), 3),
    )[0]
    assert result.snapshot is None
    assert result.quarantined_event_count == 0

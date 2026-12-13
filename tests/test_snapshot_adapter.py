"""Synthetic tests for the channel-result to snapshot adapter."""
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, TickEvent
from qmsi.validation.snapshot import ChannelId
from qmsi.validation.snapshot_adapter import adapt_channel_observation


T0 = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class SyntheticFeatures:
    symbol: str
    contract: str
    source_id: str
    session_id: str
    calendar_version: str
    start_timestamp: datetime
    first_observed_timestamp: datetime
    end_timestamp: datetime
    event_count: int
    trade_count: int
    continuous_trade_count: int
    excluded_auction_event_count: int
    metric: Decimal
    aggressor_methods: tuple[str, ...] = ()


def scoped_event(seconds, *, status=CalendarStatus.CONTINUOUS, receive=True):
    event = TickEvent(
        event_timestamp=T0 + timedelta(seconds=seconds),
        symbol="WIN",
        contract="WINZ26",
        price=Decimal("100") + Decimal(seconds),
        quantity=Decimal("1"),
        source_id="synthetic-feed",
        sequence_number=seconds,
        aggressor_side=AggressorSide.UNKNOWN,
        receive_timestamp=(T0 + timedelta(seconds=seconds + 1)) if receive else None,
    )
    return SessionScopedTickEvent(
        event=event,
        session_id="S-20261212",
        calendar_version="synthetic-calendar-v1",
        session_open_timestamp=T0,
        session_close_timestamp=T0 + timedelta(hours=8),
        segment_id=("continuous-1" if status is CalendarStatus.CONTINUOUS else "auction-1"),
        segment_status=status,
        segment_open_timestamp=T0,
        segment_close_timestamp=T0 + timedelta(hours=8),
    )


def features(channel, events):
    continuous = [item for item in events if item.segment_status is CalendarStatus.CONTINUOUS]
    latest = events[-1]
    return SyntheticFeatures(
        symbol="WIN",
        contract="WINZ26",
        source_id="synthetic-feed",
        session_id="S-20261212",
        calendar_version="synthetic-calendar-v1",
        start_timestamp=continuous[0].event.event_timestamp,
        first_observed_timestamp=continuous[0].event.event_timestamp,
        end_timestamp=latest.event.event_timestamp,
        event_count=len(events),
        trade_count=len(events),
        continuous_trade_count=len(continuous),
        excluded_auction_event_count=len(events) - len(continuous),
        metric=Decimal("1.5"),
        aggressor_methods=("synthetic-method",) if channel is ChannelId.F else (),
    )


@pytest.mark.parametrize("channel", [ChannelId.P, ChannelId.F, ChannelId.V, ChannelId.R])
def test_adapts_single_continuous_segment_channel(channel):
    events = (scoped_event(1), scoped_event(2))
    result = adapt_channel_observation(
        channel,
        features(channel, events),
        events,
        parameters={"window": 2},
        feature_version="synthetic-v1",
    )
    assert result.event_count == 2
    assert result.window_start_timestamp == T0 + timedelta(seconds=1)
    assert result.latest_receive_timestamp == T0 + timedelta(seconds=3)
    assert result.features["metric"] == Decimal("1.5")
    assert result.window_type == ("CLOCK_TIME" if channel is ChannelId.R else "TRADE_COUNT")


def test_adapts_session_cumulative_l_with_auction_exclusion():
    events = (
        scoped_event(1),
        scoped_event(2, status=CalendarStatus.AUCTION),
        scoped_event(3),
    )
    result = adapt_channel_observation(
        ChannelId.L,
        features(ChannelId.L, events),
        events,
        parameters={"scope": "session"},
        feature_version="synthetic-v1",
        completeness_evidence_ref="synthetic-reconciliation-ref",
    )
    assert result.window_type == "SESSION_CUMULATIVE"
    assert result.event_count == 3
    assert {item.segment_id for item in result.segments} == {"continuous-1"}


def test_adapter_rejects_mismatched_event_count():
    events = (scoped_event(1), scoped_event(2))
    wrong = features(ChannelId.P, events)
    wrong = SyntheticFeatures(**{**wrong.__dict__, "event_count": 3})
    with pytest.raises(ValueError, match="event count"):
        adapt_channel_observation(
            ChannelId.P, wrong, events,
            parameters={}, feature_version="synthetic-v1",
        )


def test_adapter_rejects_missing_l_completeness_reference():
    events = (scoped_event(1), scoped_event(2))
    with pytest.raises(ValueError, match="completeness_evidence_ref"):
        adapt_channel_observation(
            ChannelId.L, features(ChannelId.L, events), events,
            parameters={}, feature_version="synthetic-v1",
        )


def test_adapter_preserves_event_time_only_status_metadata():
    events = (scoped_event(1, receive=False), scoped_event(2, receive=True))
    result = adapt_channel_observation(
        ChannelId.P, features(ChannelId.P, events), events,
        parameters={}, feature_version="synthetic-v1",
    )
    assert result.receive_timestamp_count == 1
    assert result.latest_receive_timestamp == T0 + timedelta(seconds=3)


def test_adapter_runs_integrity_gate_and_rejects_duplicate_trade_ids():
    events = (scoped_event(1), scoped_event(2))
    events = (
        replace(events[0], event=replace(events[0].event, trade_id="DUPLICATE")),
        replace(events[1], event=replace(events[1].event, trade_id="DUPLICATE")),
    )
    with pytest.raises(ValueError, match="event integrity gate rejected"):
        adapt_channel_observation(
            ChannelId.P, features(ChannelId.P, events), events,
            parameters={}, feature_version="synthetic-v1",
        )



def test_adapter_fingerprints_trade_id_membership_when_unique():
    events = (scoped_event(1), scoped_event(2))
    events = (
        replace(events[0], event=replace(events[0].event, trade_id="TRADE-1")),
        replace(events[1], event=replace(events[1].event, trade_id="TRADE-2")),
    )
    result = adapt_channel_observation(
        ChannelId.P, features(ChannelId.P, events), events,
        parameters={"window": 2}, feature_version="synthetic-v1",
    )
    assert result.event_identity_basis == "TRADE_ID"
    assert result.event_membership_sha256 is not None
    assert len(result.event_membership_sha256) == 64


def test_adapter_marks_sequence_fingerprint_scope_unverified():
    events = (scoped_event(1), scoped_event(2))
    result = adapt_channel_observation(
        ChannelId.P, features(ChannelId.P, events), events,
        parameters={"window": 2}, feature_version="synthetic-v1",
    )
    assert result.event_identity_basis == "SEQUENCE_NUMBER_UNVERIFIED_SCOPE"
    assert result.event_membership_sha256 is not None


def test_adapter_does_not_fabricate_membership_fingerprint_without_ids():
    events = tuple(
        replace(item, event=replace(item.event, sequence_number=None))
        for item in (scoped_event(1), scoped_event(2))
    )
    result = adapt_channel_observation(
        ChannelId.P, features(ChannelId.P, events), events,
        parameters={"window": 2}, feature_version="synthetic-v1",
    )
    assert result.event_identity_basis is None
    assert result.event_membership_sha256 is None

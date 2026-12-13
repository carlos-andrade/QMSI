"""Synthetic tests for the QMSI synchronized snapshot contract."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from qmsi.validation.snapshot import (
    AvailabilityBasis,
    ChannelId,
    ChannelObservation,
    ObservationStatus,
    SegmentReference,
    build_channel_snapshot,
)


T0 = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
SEG = SegmentReference("continuous-1", "CONTINUOUS")


def observation(channel, *, receive=True):
    window = {
        ChannelId.P: "TRADE_COUNT",
        ChannelId.F: "TRADE_COUNT",
        ChannelId.V: "TRADE_COUNT",
        ChannelId.L: "SESSION_CUMULATIVE",
        ChannelId.R: "CLOCK_TIME",
    }[channel]
    return ChannelObservation(
        channel_id=channel,
        status=ObservationStatus.AVAILABLE,
        source_id="synthetic-feed",
        symbol="WIN",
        contract="WINZ26",
        session_id="S-20261212",
        calendar_version="synthetic-calendar-v1",
        window_type=window,
        event_count=2,
        window_start_timestamp=T0,
        window_end_timestamp=T0 + timedelta(seconds=2),
        last_event_timestamp=T0 + timedelta(seconds=2),
        latest_receive_timestamp=(T0 + timedelta(seconds=3)) if receive else None,
        receive_timestamp_count=2 if receive else 0,
        segments=(SEG,),
        features={"feature": 1.25},
        parameters={"window_size": 2},
        feature_version="test-v1",
        aggressor_methods=("SYNTHETIC_CLASSIFIER",) if channel is ChannelId.F else (),
        completeness_evidence_ref="synthetic-reconciliation-001" if channel is ChannelId.L else None,
    )


def snapshot_items(**overrides):
    items = {channel: observation(channel) for channel in ChannelId}
    items.update(overrides)
    return items


def test_builds_receive_time_verified_snapshot_from_synthetic_data():
    result = build_channel_snapshot(T0 + timedelta(seconds=4), snapshot_items())
    assert result.availability_basis is AvailabilityBasis.RECEIVE_TIME_VERIFIED
    assert result.symbol == "WIN"
    assert set(result.observations) == set(ChannelId)


def test_missing_receive_timestamp_yields_event_time_only():
    items = snapshot_items()
    items[ChannelId.V] = observation(ChannelId.V, receive=False)
    result = build_channel_snapshot(T0 + timedelta(seconds=4), items)
    assert result.availability_basis is AvailabilityBasis.EVENT_TIME_ONLY


def test_receive_timestamp_after_decision_is_rejected():
    with pytest.raises(ValueError, match="receive timestamp exceeds"):
        build_channel_snapshot(T0 + timedelta(seconds=2), snapshot_items())


def test_event_timestamp_after_decision_is_rejected():
    items = snapshot_items()
    items[ChannelId.P] = replace(
        items[ChannelId.P],
        window_end_timestamp=T0 + timedelta(seconds=5),
        last_event_timestamp=T0 + timedelta(seconds=5),
    )
    with pytest.raises(ValueError, match="event timestamp exceeds"):
        build_channel_snapshot(T0 + timedelta(seconds=4), items)


def test_mixed_contracts_are_rejected():
    items = snapshot_items()
    items[ChannelId.F] = replace(items[ChannelId.F], contract="WING27")
    with pytest.raises(ValueError, match="cannot mix"):
        build_channel_snapshot(T0 + timedelta(seconds=4), items)


def test_unavailable_channel_is_preserved_and_global_basis_is_unavailable():
    items = snapshot_items()
    items[ChannelId.R] = ChannelObservation(
        channel_id=ChannelId.R,
        status=ObservationStatus.UNAVAILABLE,
        source_id="synthetic-feed",
        symbol="WIN",
        contract="WINZ26",
        session_id="S-20261212",
        calendar_version="synthetic-calendar-v1",
        window_type="CLOCK_TIME",
        event_count=0,
        window_start_timestamp=None,
        window_end_timestamp=None,
        last_event_timestamp=None,
        latest_receive_timestamp=None,
        receive_timestamp_count=0,
        segments=(),
        features={},
        parameters={},
        feature_version="test-v1",
        unavailable_reason="synthetic insufficient warm-up",
    )
    result = build_channel_snapshot(T0 + timedelta(seconds=4), items)
    assert result.availability_basis is AvailabilityBasis.UNAVAILABLE
    assert result.observations[ChannelId.R].features == {}


def test_l_requires_external_completeness_evidence_reference():
    items = snapshot_items()
    with pytest.raises(ValueError, match="completeness_evidence_ref"):
        items[ChannelId.L] = replace(
            items[ChannelId.L], completeness_evidence_ref=None
        )


def test_l_can_reference_multiple_continuous_segments():
    items = snapshot_items()
    items[ChannelId.L] = replace(
        items[ChannelId.L],
        segments=(SEG, SegmentReference("continuous-2", "CONTINUOUS")),
    )
    result = build_channel_snapshot(T0 + timedelta(seconds=4), items)
    assert len(result.observations[ChannelId.L].segments) == 2


def test_non_finite_feature_is_rejected():
    items = snapshot_items()
    with pytest.raises(ValueError, match="non-finite"):
        items[ChannelId.P] = replace(
            items[ChannelId.P], features={"bad": float("inf")}
        )


def test_f_rejects_mixed_aggressor_methods():
    items = snapshot_items()
    with pytest.raises(ValueError, match="multiple aggressor"):
        replace(items[ChannelId.F], aggressor_methods=("method-a", "method-b"))


def test_all_five_channels_are_required():
    items = snapshot_items()
    del items[ChannelId.R]
    with pytest.raises(ValueError, match="exactly P, F, V, L and R"):
        build_channel_snapshot(T0 + timedelta(seconds=4), items)


def test_non_utc_timestamp_is_rejected_even_when_timezone_aware():
    non_utc = datetime(2026, 12, 12, 15, 0, tzinfo=timezone(timedelta(hours=2)))
    with pytest.raises(ValueError, match="normalized to UTC"):
        build_channel_snapshot(non_utc, snapshot_items())


def test_snapshot_model_rejects_identity_mutation_after_build():
    from dataclasses import replace

    result = build_channel_snapshot(T0 + timedelta(seconds=4), snapshot_items())
    with pytest.raises(ValueError, match="identity must match"):
        replace(result, contract="WING27")


def test_snapshot_persists_valid_bitemporal_calendar_provenance():
    provenance = {
        "instrument": "FUT WIN",
        "exchange": "B3",
        "schedule_id": "SYNTH-SCHEDULE-1",
        "schedule_source_title": "Synthetic schedule",
        "schedule_source_reference": "https://example.test/schedule",
        "schedule_published_on": "2026-12-01",
        "schedule_recorded_from": "2026-12-01",
        "schedule_recorded_until": None,
        "schedule_effective_from": "2026-12-01",
        "schedule_effective_until": "2026-12-31",
        "calendar_version": "synthetic-calendar-v1",
        "calendar_source": "B3",
        "calendar_source_reference": "https://example.test/calendar",
        "timezone_name": "America/Sao_Paulo",
        "trading_date": "2026-12-12",
        "knowledge_cutoff": "2026-12-11",
        "decision_timestamp": (T0 + timedelta(seconds=4)).isoformat(),
    }
    result = build_channel_snapshot(
        T0 + timedelta(seconds=4),
        snapshot_items(),
        calendar_provenance=provenance,
    )
    assert result.calendar_provenance["schedule_id"] == "SYNTH-SCHEDULE-1"


def test_snapshot_rejects_nonconservative_calendar_knowledge_cutoff():
    provenance = {
        "instrument": "FUT WIN",
        "exchange": "B3",
        "schedule_id": "SYNTH-SCHEDULE-1",
        "schedule_source_reference": "https://example.test/schedule",
        "schedule_published_on": "2026-12-01",
        "schedule_recorded_from": "2026-12-01",
        "schedule_recorded_until": None,
        "schedule_effective_from": "2026-12-01",
        "schedule_effective_until": "2026-12-31",
        "calendar_version": "synthetic-calendar-v1",
        "calendar_source": "B3",
        "calendar_source_reference": "https://example.test/calendar",
        "timezone_name": "America/Sao_Paulo",
        "trading_date": "2026-12-12",
        "knowledge_cutoff": "2026-12-12",
        "decision_timestamp": (T0 + timedelta(seconds=4)).isoformat(),
    }
    with pytest.raises(ValueError, match="knowledge cutoff is not conservative"):
        build_channel_snapshot(
            T0 + timedelta(seconds=4),
            snapshot_items(),
            calendar_provenance=provenance,
        )

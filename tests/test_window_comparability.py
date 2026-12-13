from datetime import datetime, timezone, timedelta

from qmsi.validation.snapshot import (
    AvailabilityBasis,
    ChannelId,
    ChannelObservation,
    ObservationStatus,
    SegmentReference,
    build_channel_snapshot,
)
from qmsi.validation.window_comparability import compare_snapshot_windows


UTC = timezone.utc
T0 = datetime(2026, 1, 2, 10, 0, tzinfo=UTC)


def observation(channel, start, end, count, window, parameters, fingerprint=None, basis=None):
    return ChannelObservation(
        channel_id=channel,
        status=ObservationStatus.AVAILABLE,
        source_id="feed-a",
        symbol="WIN",
        contract="WINF26",
        session_id="session-1",
        calendar_version="calendar-v1",
        window_type=window,
        event_count=count,
        window_start_timestamp=start,
        window_end_timestamp=end,
        last_event_timestamp=end,
        latest_receive_timestamp=end,
        receive_timestamp_count=count,
        segments=(SegmentReference("continuous-1", "CONTINUOUS"),),
        features={"x": 1.0},
        parameters=parameters,
        feature_version="features-v1",
        completeness_evidence_ref=("attestation-1" if channel is ChannelId.L else None),
        event_membership_sha256=fingerprint,
        event_identity_basis=basis,
    )


def make_snapshot(p, f, v, r, l):
    observations = {
        ChannelId.P: p,
        ChannelId.F: f,
        ChannelId.V: v,
        ChannelId.R: r,
        ChannelId.L: l,
    }
    return build_channel_snapshot(T0 + timedelta(minutes=5), observations)


def test_identical_boundaries_do_not_claim_identical_event_sets():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    f = observation(ChannelId.F, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    v = observation(ChannelId.V, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    assert pf.event_time_span_relation == "IDENTICAL_BOUNDARIES"
    assert pf.same_event_count
    assert pf.same_parameters
    assert pf.event_set_equivalence == "NOT_PROVABLE"


def test_overlapping_and_disjoint_spans_are_distinguished():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    f = observation(ChannelId.F, T0 + timedelta(seconds=30),
                    T0 + timedelta(minutes=2), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    v = observation(ChannelId.V, T0 + timedelta(minutes=3),
                    T0 + timedelta(minutes=4), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    pv = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "V"})
    assert pf.event_time_span_relation == "OVERLAPPING_SPANS"
    assert pv.event_time_span_relation == "DISJOINT_SPANS"


def test_same_window_type_does_not_imply_same_parameters():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    f = observation(ChannelId.F, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 120})
    v = observation(ChannelId.V, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    assert pf.same_window_type
    assert not pf.same_parameters


def test_rejects_non_snapshot_input():
    import pytest
    with pytest.raises(TypeError):
        compare_snapshot_windows({})


def test_matching_event_fingerprints_prove_same_ordered_membership():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60}, "a" * 64, "TRADE_ID")
    f = observation(ChannelId.F, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60}, "a" * 64, "TRADE_ID")
    v = observation(ChannelId.V, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    assert pf.event_set_equivalence == "MATCH"
    assert pf.event_identity_basis == "TRADE_ID"


def test_different_event_fingerprints_prove_membership_difference():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60}, "a" * 64, "TRADE_ID")
    f = observation(ChannelId.F, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60}, "b" * 64, "TRADE_ID")
    v = observation(ChannelId.V, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    assert pf.event_set_equivalence == "MISMATCH"



def test_unverified_sequence_scope_does_not_claim_exact_membership():
    p = observation(ChannelId.P, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60},
                    "a" * 64, "SEQUENCE_NUMBER_UNVERIFIED_SCOPE")
    f = observation(ChannelId.F, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60},
                    "a" * 64, "SEQUENCE_NUMBER_UNVERIFIED_SCOPE")
    v = observation(ChannelId.V, T0, T0 + timedelta(minutes=1), 60,
                    "TRADE_COUNT", {"trade_window_size": 60})
    r = observation(ChannelId.R, T0, T0 + timedelta(minutes=2), 90,
                    "CLOCK_TIME", {"risk_duration_seconds": 120})
    l = observation(ChannelId.L, T0 - timedelta(hours=1), T0 + timedelta(minutes=1), 500,
                    "SESSION_CUMULATIVE", {"scope": "complete_session_from_open"})
    pairs = compare_snapshot_windows(make_snapshot(p, f, v, r, l))
    pf = next(x for x in pairs if {x.channel_a, x.channel_b} == {"P", "F"})
    assert pf.event_set_equivalence == "NOT_PROVABLE"
    assert pf.event_identity_basis is None

"""End-to-end synthetic integration of the five QMSI channel calculators."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from qmsi.channels.channel_f import calculate_scoped_flow_features
from qmsi.channels.channel_l import calculate_scoped_location_features
from qmsi.channels.channel_p import calculate_scoped_price_features
from qmsi.channels.channel_r import calculate_scoped_risk_features
from qmsi.channels.channel_v import calculate_scoped_volume_features
from qmsi.market_calendar import CalendarStatus
from qmsi.session import SessionScopedTickEvent
from qmsi.tick_contract import AggressorSide, TickEvent
from qmsi.validation.snapshot import AvailabilityBasis, ChannelId, build_channel_snapshot
from qmsi.validation.snapshot_adapter import adapt_channel_observation


T0 = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)


def synthetic_session_events():
    """Create deterministic synthetic trades; these are not B3 market data."""
    result = []
    for second in range(1, 11):
        event_time = T0 + timedelta(seconds=second)
        event = TickEvent(
            event_timestamp=event_time,
            receive_timestamp=event_time + timedelta(milliseconds=100),
            symbol="WIN",
            contract="WINZ26",
            price=Decimal(100 + second),
            quantity=Decimal(second),
            source_id="synthetic-integration-feed",
            trade_id=f"SYN-{second}",
            sequence_number=second,
            aggressor_side=(
                AggressorSide.BUY if second % 2 == 0 else AggressorSide.SELL
            ),
            aggressor_method="SYNTHETIC_LABEL",
        )
        result.append(SessionScopedTickEvent(
            event=event,
            session_id="SYNTHETIC-SESSION",
            calendar_version="synthetic-calendar-v1",
            session_open_timestamp=T0,
            session_close_timestamp=T0 + timedelta(hours=8),
            segment_id="synthetic-continuous-1",
            segment_status=CalendarStatus.CONTINUOUS,
            segment_open_timestamp=T0,
            segment_close_timestamp=T0 + timedelta(hours=8),
        ))
    return tuple(result)


def test_real_channel_calculators_adapt_into_one_causal_snapshot():
    events = synthetic_session_events()
    window_size = 3

    p = calculate_scoped_price_features(events, window_size=window_size)
    f = calculate_scoped_flow_features(events, window_size=window_size)
    v = calculate_scoped_volume_features(events, window_size=window_size)
    l = calculate_scoped_location_features(events, session_stream_complete=True)
    r = calculate_scoped_risk_features(
        events, duration=timedelta(seconds=5), min_events=2
    )

    observations = {
        ChannelId.P: adapt_channel_observation(
            ChannelId.P, p, events[-window_size:],
            parameters={"window_size": window_size}, feature_version="P-v1",
        ),
        ChannelId.F: adapt_channel_observation(
            ChannelId.F, f, events[-window_size:],
            parameters={"window_size": window_size}, feature_version="F-v1",
        ),
        ChannelId.V: adapt_channel_observation(
            ChannelId.V, v, events[-window_size:],
            parameters={"window_size": window_size}, feature_version="V-v1",
        ),
        ChannelId.L: adapt_channel_observation(
            ChannelId.L, l, events,
            parameters={"scope": "session-cumulative"},
            feature_version="L-v1",
            completeness_evidence_ref="synthetic-fixture-only",
        ),
        ChannelId.R: adapt_channel_observation(
            ChannelId.R, r, events[-5:],
            parameters={"duration_seconds": 5, "min_events": 2},
            feature_version="R-v1",
        ),
    }

    snapshot = build_channel_snapshot(
        T0 + timedelta(seconds=12), observations
    )

    assert snapshot.availability_basis is AvailabilityBasis.RECEIVE_TIME_VERIFIED
    assert snapshot.symbol == "WIN"
    assert snapshot.contract == "WINZ26"
    assert snapshot.observations[ChannelId.P].event_count == 3
    assert snapshot.observations[ChannelId.F].event_count == 3
    assert snapshot.observations[ChannelId.V].event_count == 3
    assert snapshot.observations[ChannelId.L].event_count == 10
    assert snapshot.observations[ChannelId.R].event_count == 5
    assert snapshot.observations[ChannelId.L].window_type == "SESSION_CUMULATIVE"
    assert snapshot.observations[ChannelId.R].window_type == "CLOCK_TIME"

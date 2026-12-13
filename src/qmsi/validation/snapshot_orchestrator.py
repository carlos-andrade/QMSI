"""Decision-time orchestration of the five QMSI channels.

This module consumes receive-time replay frames already attributed by the
versioned calendar adapter. It maintains an arrival ledger, constructs a
chronological event-time view only from events received by each decision, and
builds a synchronized snapshot when at least one channel is available.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Mapping, Sequence

from qmsi.channels.channel_f import calculate_scoped_flow_features
from qmsi.channels.channel_l import calculate_scoped_location_features
from qmsi.channels.channel_p import calculate_scoped_price_features
from qmsi.channels.channel_r import calculate_scoped_risk_features
from qmsi.channels.channel_v import calculate_scoped_volume_features
from qmsi.channels.windows import select_clock_time_window, select_trade_count_window
from qmsi.market_calendar import CalendarStatus, TradingCalendar
from qmsi.session import SessionScopedTickEvent, scope_tick_events_with_calendar
from qmsi.validation.replay import ReplayClock
from qmsi.validation.replay_calendar import ReplayCalendarFrame
from qmsi.validation.snapshot import (
    ChannelId,
    ChannelObservation,
    ChannelSnapshot,
    ObservationStatus,
)
from qmsi.validation.snapshot_adapter import adapt_channel_observation
from qmsi.validation.snapshot import build_channel_snapshot


@dataclass(frozen=True, slots=True)
class SnapshotParameters:
    """Explicit, versionable channel-window parameters for one orchestrator run."""

    trade_window_size: int
    risk_duration: timedelta
    risk_min_events: int = 2
    feature_version: str = "qmsi-features-v1"

    def __post_init__(self) -> None:
        if isinstance(self.trade_window_size, bool) or not isinstance(
            self.trade_window_size, int
        ):
            raise TypeError("trade_window_size must be an integer")
        if self.trade_window_size < 2:
            raise ValueError("trade_window_size must be at least 2")
        if not isinstance(self.risk_duration, timedelta):
            raise TypeError("risk_duration must be a timedelta")
        if self.risk_duration.total_seconds() <= 0:
            raise ValueError("risk_duration must be positive")
        if isinstance(self.risk_min_events, bool) or not isinstance(
            self.risk_min_events, int
        ):
            raise TypeError("risk_min_events must be an integer")
        if self.risk_min_events < 2:
            raise ValueError("risk_min_events must be at least 2")
        if not isinstance(self.feature_version, str) or not self.feature_version.strip():
            raise ValueError("feature_version must be non-empty")


@dataclass(frozen=True, slots=True)
class SessionCompletenessAttestation:
    """Caller-supplied evidence assertion for a complete session stream.

    The orchestrator validates identity and coverage fields but cannot inspect
    the referenced reconciliation artifact or prove the attestation truthful.
    """

    source_id: str
    symbol: str
    contract: str
    session_id: str
    calendar_version: str
    session_open_timestamp: datetime
    verified_through_timestamp: datetime
    evidence_ref: str

    def __post_init__(self) -> None:
        for name in (
            "source_id", "symbol", "contract", "session_id",
            "calendar_version", "evidence_ref",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for name in ("session_open_timestamp", "verified_through_timestamp"):
            value = getattr(self, name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
            if value.utcoffset().total_seconds() != 0:
                raise ValueError(f"{name} must be normalized to UTC")
        if self.verified_through_timestamp < self.session_open_timestamp:
            raise ValueError("verified_through_timestamp precedes session open")


@dataclass(frozen=True, slots=True)
class SnapshotBuildResult:
    """One decision result; None snapshot means the decision was not buildable."""

    decision_timestamp: datetime
    snapshot: ChannelSnapshot | None
    unavailable_reason: str | None
    quarantined_event_count: int
    late_arrival_count: int


def _unavailable_observation(
    channel: ChannelId,
    *,
    source_id: str,
    symbol: str,
    contract: str,
    session_id: str,
    calendar_version: str,
    parameters: Mapping[str, object],
    feature_version: str,
    reason: str,
) -> ChannelObservation:
    window_type = {
        ChannelId.P: "TRADE_COUNT",
        ChannelId.F: "TRADE_COUNT",
        ChannelId.V: "TRADE_COUNT",
        ChannelId.L: "SESSION_CUMULATIVE",
        ChannelId.R: "CLOCK_TIME",
    }[channel]
    return ChannelObservation(
        channel_id=channel,
        status=ObservationStatus.UNAVAILABLE,
        source_id=source_id,
        symbol=symbol,
        contract=contract,
        session_id=session_id,
        calendar_version=calendar_version,
        window_type=window_type,
        event_count=0,
        window_start_timestamp=None,
        window_end_timestamp=None,
        last_event_timestamp=None,
        latest_receive_timestamp=None,
        receive_timestamp_count=0,
        segments=(),
        features={},
        parameters=dict(parameters),
        feature_version=feature_version,
        unavailable_reason=reason,
    )


def _is_quarantined(item: SessionScopedTickEvent) -> bool:
    """Auctions are valid L inputs; other non-continuous scopes are quarantined."""
    return (
        item.session_id is None
        or item.segment_status not in {
            CalendarStatus.CONTINUOUS,
            CalendarStatus.AUCTION,
        }
    )


def _chronological_view(
    events: Sequence[SessionScopedTickEvent],
) -> tuple[SessionScopedTickEvent, ...]:
    """Sort only the already-received point-in-time set by event-time.

    The receive-order ledger remains untouched. Sorting this bounded visible
    set is required by the existing channel contracts, which consume
    chronological event-time windows. Equal event timestamps require source
    sequence numbers and are ordered by those numbers.
    """
    ordered = sorted(
        events,
        key=lambda item: (
            item.event.event_timestamp,
            item.event.sequence_number if item.event.sequence_number is not None else -1,
        ),
    )
    for previous, current in zip(ordered, ordered[1:]):
        if current.event.event_timestamp == previous.event.event_timestamp:
            if (
                previous.event.sequence_number is None
                or current.event.sequence_number is None
                or current.event.sequence_number <= previous.event.sequence_number
            ):
                raise ValueError(
                    "equal event timestamps require strictly increasing sequence_number"
                )
    return tuple(ordered)


def build_snapshots_from_replay(
    frames: Sequence[ReplayCalendarFrame],
    calendar: TradingCalendar,
    parameters: SnapshotParameters,
    *,
    completeness_attestations: Mapping[str, SessionCompletenessAttestation] | None = None,
) -> tuple[SnapshotBuildResult, ...]:
    """Build one synchronized P/F/V/L/R snapshot for each eligible decision.

    Replay frames must be receive-time frames already classified by the same
    calendar version. Events are accumulated in receive order. At each decision,
    only the accumulated set is visible; a chronological event-time view is
    derived from that set for the existing channel calculators.

    L is available only when a matching caller attestation states that the
    stream is complete from session open through the decision timestamp.
    """
    if not isinstance(calendar, TradingCalendar):
        raise TypeError("calendar must be a TradingCalendar")
    if not isinstance(parameters, SnapshotParameters):
        raise TypeError("parameters must be SnapshotParameters")
    attestations = completeness_attestations or {}
    if not isinstance(attestations, Mapping):
        raise TypeError("completeness_attestations must be a mapping")

    arrival_ledger: list[SessionScopedTickEvent] = []
    results: list[SnapshotBuildResult] = []
    previous_decision: datetime | None = None
    previous_available_count = 0

    for replay_frame in frames:
        if replay_frame.replay_frame.clock is not ReplayClock.RECEIVE_TIME:
            raise ValueError("snapshot orchestration requires RECEIVE_TIME replay")
        decision = replay_frame.decision_timestamp
        if previous_decision is not None and decision < previous_decision:
            raise ValueError("decision timestamps must be nondecreasing")
        if replay_frame.replay_frame.available_event_count < previous_available_count:
            raise ValueError("cumulative replay event count cannot decrease")
        previous_decision = decision
        expected_available_count = (
            previous_available_count + len(replay_frame.newly_scoped_events)
        )
        if replay_frame.replay_frame.available_event_count != expected_available_count:
            raise ValueError(
                "cumulative replay count does not match incremental event frames"
            )
        previous_available_count = replay_frame.replay_frame.available_event_count

        for scoped_event in replay_frame.newly_scoped_events:
            event = scoped_event.event
            if event.receive_timestamp is None or event.receive_timestamp > decision:
                raise ValueError("replay frame contains an event not yet received at decision")
            if event.event_timestamp > decision:
                raise ValueError("replay frame contains a future-dated event")
            expected_scope = scope_tick_events_with_calendar((event,), calendar)[0]
            if scoped_event != expected_scope:
                raise ValueError("replay event calendar attribution does not match supplied calendar")
        arrival_ledger.extend(replay_frame.newly_scoped_events)
        if len(arrival_ledger) != previous_available_count:
            raise ValueError("arrival ledger length does not match replay cumulative count")

        match = calendar.classify(decision)
        if (
            match.session_id is None
            or match.status is not CalendarStatus.CONTINUOUS
            or match.segment_id is None
        ):
            results.append(SnapshotBuildResult(
                decision_timestamp=decision,
                snapshot=None,
                unavailable_reason=(
                    "decision timestamp is not inside a classified CONTINUOUS session segment"
                ),
                quarantined_event_count=sum(_is_quarantined(item) for item in arrival_ledger),
                late_arrival_count=replay_frame.replay_frame.late_arrival_count,
            ))
            continue

        session = next(
            item for item in calendar.sessions if item.session_id == match.session_id
        )
        current_session = [
            item for item in arrival_ledger
            if item.session_id == match.session_id
            and item.calendar_version == calendar.calendar_version
        ]
        current_session = list(_chronological_view(current_session))
        current_segment = [
            item for item in current_session
            if item.segment_status is CalendarStatus.CONTINUOUS
            and item.segment_id == match.segment_id
        ]

        identity_events = current_session
        if not identity_events:
            results.append(SnapshotBuildResult(
                decision_timestamp=decision,
                snapshot=None,
                unavailable_reason="no received events are available for the active session",
                quarantined_event_count=sum(
                    item.session_id is None
                    or item.segment_status is not CalendarStatus.CONTINUOUS
                    for item in arrival_ledger
                ),
                late_arrival_count=replay_frame.replay_frame.late_arrival_count,
            ))
            continue

        reference = identity_events[-1]
        source_id = reference.event.source_id
        symbol = reference.event.symbol
        contract = reference.event.contract
        session_id = match.session_id
        calendar_version = calendar.calendar_version

        observations: dict[ChannelId, ChannelObservation] = {}
        common_parameters = {
            "trade_window_size": parameters.trade_window_size,
            "risk_duration_seconds": parameters.risk_duration.total_seconds(),
            "risk_min_events": parameters.risk_min_events,
        }

        for channel in (ChannelId.P, ChannelId.F, ChannelId.V, ChannelId.R):
            try:
                if channel is ChannelId.P:
                    exact_window = tuple(
                        current_segment[-parameters.trade_window_size:]
                    )
                    features = calculate_scoped_price_features(
                        exact_window, window_size=parameters.trade_window_size
                    )
                elif channel is ChannelId.F:
                    exact_window = select_trade_count_window(
                        current_segment, window_size=parameters.trade_window_size
                    ).events
                    features = calculate_scoped_flow_features(
                        current_segment, window_size=parameters.trade_window_size
                    )
                elif channel is ChannelId.V:
                    exact_window = select_trade_count_window(
                        current_segment, window_size=parameters.trade_window_size
                    ).events
                    features = calculate_scoped_volume_features(
                        current_segment, window_size=parameters.trade_window_size
                    )
                else:
                    exact_window = select_clock_time_window(
                        current_segment,
                        duration=parameters.risk_duration,
                        min_events=parameters.risk_min_events,
                    ).events
                    features = calculate_scoped_risk_features(
                        current_segment,
                        duration=parameters.risk_duration,
                        min_events=parameters.risk_min_events,
                    )

                observations[channel] = adapt_channel_observation(
                    channel,
                    features,
                    exact_window,
                    parameters=common_parameters,
                    feature_version=parameters.feature_version,
                )
            except ValueError as exc:
                observations[channel] = _unavailable_observation(
                    channel,
                    source_id=source_id,
                    symbol=symbol,
                    contract=contract,
                    session_id=session_id,
                    calendar_version=calendar_version,
                    parameters=common_parameters,
                    feature_version=parameters.feature_version,
                    reason=str(exc),
                )

        l_parameters = {
            **common_parameters,
            "scope": "complete_session_from_open",
        }
        attestation = attestations.get(session_id)
        l_reason: str | None = None
        if attestation is None:
            l_reason = "missing complete-from-open session evidence attestation"
        elif (
            attestation.source_id != source_id
            or attestation.symbol != symbol
            or attestation.contract != contract
            or attestation.session_id != session_id
            or attestation.calendar_version != calendar_version
            or attestation.session_open_timestamp != session.open_timestamp
        ):
            l_reason = "session completeness attestation identity does not match"
        elif attestation.verified_through_timestamp < decision:
            l_reason = "session completeness attestation does not cover decision timestamp"

        if l_reason is not None:
            observations[ChannelId.L] = _unavailable_observation(
                ChannelId.L,
                source_id=source_id,
                symbol=symbol,
                contract=contract,
                session_id=session_id,
                calendar_version=calendar_version,
                parameters=l_parameters,
                feature_version=parameters.feature_version,
                reason=l_reason,
            )
        else:
            try:
                l_features = calculate_scoped_location_features(
                    current_session, session_stream_complete=True
                )
                observations[ChannelId.L] = adapt_channel_observation(
                    ChannelId.L,
                    l_features,
                    current_session,
                    parameters=l_parameters,
                    feature_version=parameters.feature_version,
                    completeness_evidence_ref=attestation.evidence_ref,
                )
            except ValueError as exc:
                observations[ChannelId.L] = _unavailable_observation(
                    ChannelId.L,
                    source_id=source_id,
                    symbol=symbol,
                    contract=contract,
                    session_id=session_id,
                    calendar_version=calendar_version,
                    parameters=l_parameters,
                    feature_version=parameters.feature_version,
                    reason=str(exc),
                )

        try:
            snapshot = build_channel_snapshot(decision, observations)
            reason = None
        except ValueError as exc:
            snapshot = None
            reason = f"no synchronized channel snapshot: {exc}"

        results.append(SnapshotBuildResult(
            decision_timestamp=decision,
            snapshot=snapshot,
            unavailable_reason=reason,
            quarantined_event_count=sum(_is_quarantined(item) for item in arrival_ledger),
            late_arrival_count=replay_frame.replay_frame.late_arrival_count,
        ))

    return tuple(results)

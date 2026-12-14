"""Validation utilities for QMSI research."""

from qmsi.validation.experiment_config import ExperimentConfig, ExperimentParameter
from qmsi.validation.state_label_contract import (
    CriterionEvidence,
    CriterionStatus,
    MarketState,
    MultiLabelStateResult,
    StateLabelDecision,
    StateLabelStatus,
    evaluate_state_criteria,
)

from qmsi.validation.label_windows import (
    FutureLabelWindow,
    HorizonKind,
    LabelHorizon,
    LabelWindowStatus,
    build_future_label_window,
)

from qmsi.validation.calendar_resolution import (
    CalendarResolutionError,
    ResolvedTradingCalendar,
    resolve_calendar_for_decision,
    resolve_calendar_for_timestamp,
)
from qmsi.validation.channel_dependence import (
    PairwiseDependence,
    calculate_pairwise_dependence,
)
from qmsi.validation.snapshot import (
    AvailabilityBasis,
    ChannelId,
    ChannelObservation,
    ChannelSnapshot,
    ObservationStatus,
    SegmentReference,
    build_channel_snapshot,
)
from qmsi.validation.snapshot_adapter import adapt_channel_observation
from qmsi.validation.point_in_time_pipeline import (
    PointInTimeReplayCalendarFrame,
    build_snapshots_from_point_in_time_replay,
    scope_point_in_time_replay,
)
from qmsi.validation.replay import ReplayClock, ReplayFrame, replay_at_decisions
from qmsi.validation.replay_calendar import (
    ReplayCalendarFrame,
    scope_operational_replay,
)
from qmsi.validation.snapshot_orchestrator import (
    SessionCompletenessAttestation,
    SnapshotBuildResult,
    SnapshotParameters,
    build_snapshots_from_replay,
)
from qmsi.validation.event_integrity import (
    EventIntegrityReport,
    IntegrityIssue,
    IntegritySeverity,
    validate_scoped_tick_stream,
)

__all__ = [
    "ExperimentConfig",
    "ExperimentParameter",
    "CriterionEvidence",
    "CriterionStatus",
    "MarketState",
    "MultiLabelStateResult",
    "StateLabelDecision",
    "StateLabelStatus",
    "evaluate_state_criteria",
    "FutureLabelWindow",
    "HorizonKind",
    "LabelHorizon",
    "LabelWindowStatus",
    "build_future_label_window",
    "CalendarResolutionError",
    "ResolvedTradingCalendar",
    "resolve_calendar_for_decision",
    "resolve_calendar_for_timestamp",
    "PairwiseDependence",
    "calculate_pairwise_dependence",
    "AvailabilityBasis",
    "ChannelId",
    "ChannelObservation",
    "ChannelSnapshot",
    "ObservationStatus",
    "SegmentReference",
    "build_channel_snapshot",
    "adapt_channel_observation",
    "EventIntegrityReport",
    "IntegrityIssue",
    "IntegritySeverity",
    "validate_scoped_tick_stream",
    "PointInTimeReplayCalendarFrame",
    "scope_point_in_time_replay",
    "build_snapshots_from_point_in_time_replay",
    "ReplayClock",
    "ReplayFrame",
    "replay_at_decisions",
    "ReplayCalendarFrame",
    "scope_operational_replay",
    "SessionCompletenessAttestation",
    "SnapshotBuildResult",
    "SnapshotParameters",
    "build_snapshots_from_replay",
]

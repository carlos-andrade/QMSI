"""Multi-label state decision contract; criterion aggregation only.

This module does not calculate market observables or choose thresholds. It
aggregates precomputed, auditable criterion evidence for the six QMSI states.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import math


class MarketState(StrEnum):
    CONTINUITY = "CONTINUITY"
    DECELERATION = "DECELERATION"
    ABSORPTION = "ABSORPTION"
    EXHAUSTION = "EXHAUSTION"
    TRANSITION = "TRANSITION"
    REVERSAL = "REVERSAL"


class CriterionStatus(StrEnum):
    SATISFIED = "SATISFIED"
    NOT_SATISFIED = "NOT_SATISFIED"
    UNAVAILABLE = "UNAVAILABLE"
    AMBIGUOUS = "AMBIGUOUS"


class StateLabelStatus(StrEnum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNAVAILABLE = "UNAVAILABLE"
    AMBIGUOUS = "AMBIGUOUS"


@dataclass(frozen=True, slots=True)
class CriterionEvidence:
    """One auditable criterion result; values are evidence, not thresholds."""

    criterion_id: str
    status: CriterionStatus
    reason_code: str
    observed_value: float | str | bool | None = None
    threshold_ref: str | None = None
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in ("criterion_id", "reason_code"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if not isinstance(self.status, CriterionStatus):
            raise TypeError("status must be CriterionStatus")
        if self.threshold_ref is not None and (
            not isinstance(self.threshold_ref, str) or not self.threshold_ref.strip()
        ):
            raise ValueError("threshold_ref must be a non-empty string or None")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs
        ):
            raise ValueError("evidence_refs must be a tuple of non-empty strings")
        if self.observed_value is not None and type(self.observed_value) not in (str, int, float, bool):
            raise TypeError("observed_value must be a JSON scalar or None")
        if isinstance(self.observed_value, float) and not math.isfinite(self.observed_value):
            raise ValueError("observed_value must be finite")


@dataclass(frozen=True, slots=True)
class StateLabelDecision:
    """Independent decision for one state; states are not mutually exclusive."""

    state: MarketState
    status: StateLabelStatus
    criteria: tuple[CriterionEvidence, ...]
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.state, MarketState):
            raise TypeError("state must be MarketState")
        if not isinstance(self.status, StateLabelStatus):
            raise TypeError("status must be StateLabelStatus")
        if not isinstance(self.criteria, tuple) or not self.criteria:
            raise ValueError("a state decision requires a non-empty criteria tuple")
        if any(not isinstance(item, CriterionEvidence) for item in self.criteria):
            raise TypeError("criteria must contain CriterionEvidence")
        if not isinstance(self.reason_codes, tuple) or not self.reason_codes or any(
            not isinstance(code, str) or not code.strip() for code in self.reason_codes
        ):
            raise ValueError("reason_codes must be a non-empty tuple of non-empty strings")
        if len({item.criterion_id for item in self.criteria}) != len(self.criteria):
            raise ValueError("criterion_id values must be unique within a state")
        if not isinstance(self.reason_codes, tuple) or not self.reason_codes:
            raise ValueError("reason_codes must be a non-empty tuple")


@dataclass(frozen=True, slots=True)
class MultiLabelStateResult:
    """Versioned multi-label result for one decision and one future horizon."""

    decision_timestamp: datetime
    horizon_kind: str
    horizon_value: int
    session_id: str
    contract_id: str
    dataset_version: str
    dataset_sha256: str
    experiment_config_sha256: str
    criteria_version: str
    decisions: tuple[StateLabelDecision, ...]

    def __post_init__(self) -> None:
        timestamp = self.decision_timestamp
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ValueError("decision_timestamp must be timezone-aware UTC")
        if timestamp.utcoffset() != timedelta(0):
            raise ValueError("decision_timestamp must be UTC")
        required = (
            "horizon_kind", "session_id", "contract_id", "dataset_version",
            "dataset_sha256", "experiment_config_sha256", "criteria_version",
        )
        for field in required:
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if isinstance(self.horizon_value, bool) or not isinstance(self.horizon_value, int) or self.horizon_value <= 0:
            raise ValueError("horizon_value must be a positive integer")
        for field in ("dataset_sha256", "experiment_config_sha256"):
            value = getattr(self, field)
            if len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
                raise ValueError(f"{field} must be a lowercase SHA-256 digest")
        if not isinstance(self.decisions, tuple):
            raise TypeError("decisions must be a tuple")
        if any(not isinstance(item, StateLabelDecision) for item in self.decisions):
            raise TypeError("decisions must contain StateLabelDecision")
        states = [item.state for item in self.decisions]
        if len(states) != len(set(states)):
            raise ValueError("each market state may appear only once")
        if set(states) != set(MarketState):
            raise ValueError("result must contain exactly the six QMSI states")


def evaluate_state_criteria(
    state: MarketState,
    criteria: tuple[CriterionEvidence, ...],
) -> StateLabelDecision:
    """Aggregate required criteria as a conjunction without cross-state priority.

    A known failed required criterion makes the conjunction FALSE. Otherwise,
    ambiguity takes precedence over unavailable evidence; all satisfied means
    TRUE. This precedence is local to criteria within one state only.
    """
    if not isinstance(state, MarketState):
        raise TypeError("state must be MarketState")
    if not isinstance(criteria, tuple) or not criteria:
        raise ValueError("criteria must be a non-empty tuple")
    if any(not isinstance(item, CriterionEvidence) for item in criteria):
        raise TypeError("criteria must contain CriterionEvidence")
    if len({item.criterion_id for item in criteria}) != len(criteria):
        raise ValueError("criterion_id values must be unique within a state")

    statuses = {item.status for item in criteria}
    if CriterionStatus.NOT_SATISFIED in statuses:
        status = StateLabelStatus.FALSE
    elif CriterionStatus.AMBIGUOUS in statuses:
        status = StateLabelStatus.AMBIGUOUS
    elif CriterionStatus.UNAVAILABLE in statuses:
        status = StateLabelStatus.UNAVAILABLE
    else:
        status = StateLabelStatus.TRUE

    reasons = tuple(dict.fromkeys(item.reason_code for item in criteria))
    return StateLabelDecision(
        state=state,
        status=status,
        criteria=criteria,
        reason_codes=reasons,
    )

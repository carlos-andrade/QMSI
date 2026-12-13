"""Point-in-time replay views after bitemporal trade revision resolution.

This is an isolated bridge between the revision ledger and downstream
calculators. It does not construct session-scoped events or channel snapshots;
calendar attribution remains the responsibility of the existing orchestrator.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from qmsi.tick_contract import TickEvent
from qmsi.validation.revision_ledger import (
    TradeRevision,
    resolve_trades_as_of,
)


@dataclass(frozen=True, slots=True)
class ReconciledReplayFrame:
    """Full active trade view that was knowable at one decision timestamp."""

    decision_timestamp: datetime
    active_events: tuple[TickEvent, ...]
    inactive_trade_ids: tuple[str, ...]
    applied_revision_ids: tuple[str, ...]


def _event_time_order(events: Sequence[TickEvent]) -> tuple[TickEvent, ...]:
    """Order effective events for downstream event-time window calculations."""
    ordered = tuple(sorted(
        events,
        key=lambda item: (
            item.event_timestamp,
            item.sequence_number if item.sequence_number is not None else -1,
        ),
    ))
    for previous, current in zip(ordered, ordered[1:]):
        if current.event_timestamp == previous.event_timestamp:
            if (
                previous.sequence_number is None
                or current.sequence_number is None
                or current.sequence_number <= previous.sequence_number
            ):
                raise ValueError(
                    "equal effective event timestamps require strictly increasing "
                    "sequence_number values"
                )
    return ordered


def replay_reconciled_trade_views(
    original_trades: Sequence[TickEvent],
    revisions: Sequence[TradeRevision],
    decision_timestamps: Sequence[datetime],
) -> tuple[ReconciledReplayFrame, ...]:
    """Build full, point-in-time effective trade views for ordered decisions.

    Each frame is independently resolved from immutable originals and revision
    history. No prior frame is mutated. This avoids applying a late correction
    to earlier decisions. Inputs are source-neutral and must already have been
    mapped to the QMSI canonical revision contract by a validated source adapter.
    """
    decisions = tuple(decision_timestamps)
    for previous, current in zip(decisions, decisions[1:]):
        if current < previous:
            raise ValueError("decision_timestamps must be nondecreasing")
    frames: list[ReconciledReplayFrame] = []
    for decision in decisions:
        result = resolve_trades_as_of(original_trades, revisions, decision)
        active = _event_time_order(result.active_trades)
        inactive = tuple(item.trade_id for item in result.trades if not item.active)
        applied = tuple(
            revision_id
            for item in result.trades
            for revision_id in item.applied_revision_ids
        )
        frames.append(ReconciledReplayFrame(
            decision_timestamp=decision,
            active_events=active,
            inactive_trade_ids=inactive,
            applied_revision_ids=applied,
        ))
    return tuple(frames)

"""Bitemporal, point-in-time reconciliation of trade revisions.

This source-neutral ledger models corrections as full replacement versions and
cancellations as tombstones. A source adapter may use it only when the source
contract documents those semantics. Knowledge time is explicit and must be
mapped from a trustworthy receive/availability timestamp.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Sequence

from qmsi.tick_contract import EventAction, TickEvent


class RevisionAction(StrEnum):
    REPLACE = "REPLACE"
    CANCEL = "CANCEL"


@dataclass(frozen=True, slots=True)
class TradeRevision:
    """One immutable revision known to the capture process at knowledge_time."""

    revision_id: str
    target_trade_id: str
    knowledge_time: datetime
    action: RevisionAction
    replacement: TickEvent | None = None

    def __post_init__(self) -> None:
        for name in ("revision_id", "target_trade_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        _require_utc(self.knowledge_time, "knowledge_time")
        if not isinstance(self.action, RevisionAction):
            raise TypeError("action must be a RevisionAction")
        if self.action is RevisionAction.REPLACE:
            if not isinstance(self.replacement, TickEvent):
                raise ValueError("REPLACE requires a complete replacement TickEvent")
            if self.replacement.event_action is not EventAction.TRADE:
                raise ValueError("replacement must be a canonical TRADE event")
            if self.replacement.trade_id != self.target_trade_id:
                raise ValueError("replacement trade_id must equal target_trade_id")
        elif self.replacement is not None:
            raise ValueError("CANCEL cannot carry a replacement trade")


@dataclass(frozen=True, slots=True)
class ResolvedTrade:
    """Effective trade state at one decision timestamp."""

    trade_id: str
    event: TickEvent
    active: bool
    applied_revision_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    decision_timestamp: datetime
    trades: tuple[ResolvedTrade, ...]

    @property
    def active_trades(self) -> tuple[TickEvent, ...]:
        """Only trades effective and not cancelled at the decision instant."""
        return tuple(item.event for item in self.trades if item.active)


def _require_utc(value: datetime, field: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field} must be datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    if value.utcoffset().total_seconds() != 0:
        raise ValueError(f"{field} must be normalized to UTC")


def resolve_trades_as_of(
    original_trades: Sequence[TickEvent],
    revisions: Sequence[TradeRevision],
    decision_timestamp: datetime,
) -> ReconciliationResult:
    """Resolve the effective trade ledger using only revisions known by decision.

    Policy: every correction is a complete replacement of the original trade;
    cancellation removes the trade from the active view. Revisions are ordered
    by knowledge_time, not event time. Multiple replacements are permitted.
    A revision after cancellation, same-time competing revisions, orphan
    references, mixed identities and duplicate IDs fail closed.

    The caller/source adapter is responsible for proving that the upstream
    correction semantics really are full replacements and that knowledge_time
    is an authentic receive/availability timestamp. This function cannot prove
    feed completeness or source semantics.
    """
    _require_utc(decision_timestamp, "decision_timestamp")
    bases = tuple(original_trades)
    changes = tuple(revisions)
    if any(not isinstance(item, TickEvent) for item in bases):
        raise TypeError("original_trades must contain TickEvent instances")
    if any(not isinstance(item, TradeRevision) for item in changes):
        raise TypeError("revisions must contain TradeRevision instances")
    if not bases:
        if changes:
            raise ValueError("revisions cannot exist without original trades")
        return ReconciliationResult(decision_timestamp, ())

    base_by_id: dict[str, TickEvent] = {}
    identity = None
    for event in bases:
        if event.event_action is not EventAction.TRADE:
            raise ValueError("original_trades may contain only TRADE events")
        if event.trade_id is None:
            raise ValueError("every original trade requires trade_id")
        if event.trade_id in base_by_id:
            raise ValueError(f"duplicate original trade_id: {event.trade_id}")
        current_identity = (event.source_id, event.symbol, event.contract)
        if identity is None:
            identity = current_identity
        elif current_identity != identity:
            raise ValueError("original trades cannot mix source, symbol or contract")
        if event.receive_timestamp is None:
            raise ValueError("original trades require receive_timestamp")
        base_by_id[event.trade_id] = event

    revision_ids: set[str] = set()
    grouped: dict[str, list[TradeRevision]] = {key: [] for key in base_by_id}
    for revision in changes:
        if revision.revision_id in revision_ids:
            raise ValueError(f"duplicate revision_id: {revision.revision_id}")
        revision_ids.add(revision.revision_id)
        if revision.target_trade_id not in base_by_id:
            raise ValueError(f"orphan revision target: {revision.target_trade_id}")
        if revision.knowledge_time < base_by_id[revision.target_trade_id].receive_timestamp:
            raise ValueError("revision knowledge_time precedes original trade receipt")
        if revision.replacement is not None:
            replacement_identity = (
                revision.replacement.source_id,
                revision.replacement.symbol,
                revision.replacement.contract,
            )
            if replacement_identity != identity:
                raise ValueError("replacement identity differs from original trade stream")
        grouped[revision.target_trade_id].append(revision)

    resolved: list[ResolvedTrade] = []
    for trade_id, original in base_by_id.items():
        # A trade not yet received is not part of the point-in-time market view.
        if original.receive_timestamp > decision_timestamp:
            continue
        if original.event_timestamp > decision_timestamp:
            raise ValueError(f"received original trade is future-dated at decision: {trade_id}")
        visible = sorted(
            (item for item in grouped[trade_id] if item.knowledge_time <= decision_timestamp),
            key=lambda item: item.knowledge_time,
        )
        if any(
            left.knowledge_time == right.knowledge_time
            for left, right in zip(visible, visible[1:])
        ):
            raise ValueError(f"competing revisions share knowledge_time for {trade_id}")
        effective = original
        active = True
        applied: list[str] = []
        for revision in visible:
            if not active:
                raise ValueError(f"revision follows cancellation for {trade_id}")
            applied.append(revision.revision_id)
            if revision.action is RevisionAction.REPLACE:
                if revision.replacement is None:  # guarded by TradeRevision validation
                    raise ValueError("REPLACE revision is missing replacement payload")
                if revision.replacement.receive_timestamp is None:
                    raise ValueError("replacement requires receive_timestamp")
                if revision.replacement.receive_timestamp != revision.knowledge_time:
                    raise ValueError("replacement receive_timestamp must equal knowledge_time")
                if revision.replacement.event_timestamp > decision_timestamp:
                    raise ValueError(f"replacement is future-dated at decision: {trade_id}")
                effective = revision.replacement
            else:
                active = False
        resolved.append(ResolvedTrade(
            trade_id=trade_id,
            event=effective,
            active=active,
            applied_revision_ids=tuple(applied),
        ))

    return ReconciliationResult(decision_timestamp, tuple(resolved))

"""Canonical trade-by-trade event contract for QMSI.

This contract is source-neutral. It does not claim that the current B3 public
WIN datasets provide every field, nor does it implement a source adapter.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum


class AggressorSide(StrEnum):
    """Aggressor classification supplied and documented by the source."""

    BUY = "BUY"
    SELL = "SELL"
    UNKNOWN = "UNKNOWN"


class EventAction(StrEnum):
    """Canonical event action; source-specific mapping remains an adapter duty."""

    TRADE = "TRADE"
    CORRECTION = "CORRECTION"
    CANCEL = "CANCEL"


def _require_aware(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _require_positive_decimal(value: Decimal, field_name: str) -> None:
    if not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be Decimal; convert using Decimal(str(value))")
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{field_name} must be finite and greater than zero")


@dataclass(frozen=True, slots=True)
class TickEvent:
    """One canonical executed-trade event.

    Timestamps are normalized to UTC. The raw source payload must remain
    separately preserved so that normalization is reversible and auditable.
    """

    event_timestamp: datetime
    symbol: str
    contract: str
    price: Decimal
    quantity: Decimal
    source_id: str
    trade_id: str | None = None
    sequence_number: int | None = None
    aggressor_side: AggressorSide = AggressorSide.UNKNOWN
    aggressor_method: str | None = None
    receive_timestamp: datetime | None = None
    event_action: EventAction = EventAction.TRADE
    reference_trade_id: str | None = None
    raw_payload_reference: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "event_timestamp",
            _require_aware(self.event_timestamp, "event_timestamp"),
        )
        if self.receive_timestamp is not None:
            object.__setattr__(
                self,
                "receive_timestamp",
                _require_aware(self.receive_timestamp, "receive_timestamp"),
            )

        for field_name in ("symbol", "contract", "source_id"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        _require_positive_decimal(self.price, "price")
        _require_positive_decimal(self.quantity, "quantity")

        if self.sequence_number is not None:
            if isinstance(self.sequence_number, bool) or not isinstance(
                self.sequence_number, int
            ):
                raise TypeError("sequence_number must be an integer")
            if self.sequence_number < 0:
                raise ValueError("sequence_number must be non-negative")

        if not isinstance(self.aggressor_side, AggressorSide):
            raise TypeError("aggressor_side must be an AggressorSide value")
        if self.aggressor_side in (AggressorSide.BUY, AggressorSide.SELL):
            if not self.aggressor_method or not self.aggressor_method.strip():
                raise ValueError(
                    "aggressor_method is required when aggressor_side is BUY or SELL"
                )

        if not isinstance(self.event_action, EventAction):
            raise TypeError("event_action must be an EventAction value")
        if self.event_action is not EventAction.TRADE:
            if not self.reference_trade_id or not self.reference_trade_id.strip():
                raise ValueError(
                    "reference_trade_id is required for CORRECTION and CANCEL events"
                )

        if self.trade_id is not None and not self.trade_id.strip():
            raise ValueError("trade_id must be non-empty when supplied")
        if self.aggressor_method is not None and not self.aggressor_method.strip():
            raise ValueError("aggressor_method must be non-empty when supplied")
        if (
            self.reference_trade_id is not None
            and not self.reference_trade_id.strip()
        ):
            raise ValueError("reference_trade_id must be non-empty when supplied")
        if (
            self.raw_payload_reference is not None
            and not self.raw_payload_reference.strip()
        ):
            raise ValueError("raw_payload_reference must be non-empty when supplied")

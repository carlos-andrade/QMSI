"""Bitemporal identity registry for individual B3 futures contracts.

This module records sourced contract identity and validity. It does not infer
expiry dates, multipliers, tick sizes, or continuous-contract roll rules.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
import json


class ContractIdentityUnavailableError(LookupError):
    """No unique contract identity is valid and known for the requested instant."""


@dataclass(frozen=True, slots=True)
class FuturesContractVersion:
    contract_id: str
    exchange: str
    product_code: str
    symbol: str
    underlying: str
    expiry_date: date
    first_trading_date: date
    last_trading_date: date
    published_on: date
    recorded_from: date
    recorded_until: date | None
    source_reference: str
    tick_size: str | None = None
    contract_multiplier: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "contract_id", "exchange", "product_code", "symbol",
            "underlying", "source_reference",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        for name in (
            "expiry_date", "first_trading_date", "last_trading_date",
            "published_on", "recorded_from",
        ):
            value = getattr(self, name)
            if not isinstance(value, date) or isinstance(value, datetime):
                raise TypeError(f"{name} must be a date")
        if self.last_trading_date < self.first_trading_date:
            raise ValueError("last_trading_date must not precede first_trading_date")
        if not self.first_trading_date <= self.expiry_date:
            raise ValueError("expiry_date must not precede first_trading_date")
        if self.recorded_from < self.published_on:
            raise ValueError("recorded_from cannot precede publication")
        if self.recorded_until is not None:
            if not isinstance(self.recorded_until, date) or isinstance(self.recorded_until, datetime):
                raise TypeError("recorded_until must be a date or None")
            if self.recorded_until <= self.recorded_from:
                raise ValueError("recorded_until must be later than recorded_from")
        for name in ("tick_size", "contract_multiplier"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be a non-empty decimal string or None")

    def valid_on(self, day: date) -> bool:
        return self.first_trading_date <= day <= self.last_trading_date

    def known_on(self, day: date) -> bool:
        return self.recorded_from <= day and (
            self.recorded_until is None or day < self.recorded_until
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "exchange": self.exchange,
            "product_code": self.product_code,
            "symbol": self.symbol,
            "underlying": self.underlying,
            "expiry_date": self.expiry_date.isoformat(),
            "first_trading_date": self.first_trading_date.isoformat(),
            "last_trading_date": self.last_trading_date.isoformat(),
            "published_on": self.published_on.isoformat(),
            "recorded_from": self.recorded_from.isoformat(),
            "recorded_until": self.recorded_until.isoformat() if self.recorded_until else None,
            "source_reference": self.source_reference,
            "tick_size": self.tick_size,
            "contract_multiplier": self.contract_multiplier,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "FuturesContractVersion":
        try:
            return cls(
                contract_id=payload["contract_id"],
                exchange=payload["exchange"],
                product_code=payload["product_code"],
                symbol=payload["symbol"],
                underlying=payload["underlying"],
                expiry_date=date.fromisoformat(payload["expiry_date"]),
                first_trading_date=date.fromisoformat(payload["first_trading_date"]),
                last_trading_date=date.fromisoformat(payload["last_trading_date"]),
                published_on=date.fromisoformat(payload["published_on"]),
                recorded_from=date.fromisoformat(payload["recorded_from"]),
                recorded_until=date.fromisoformat(payload["recorded_until"]) if payload.get("recorded_until") else None,
                source_reference=payload["source_reference"],
                tick_size=payload.get("tick_size"),
                contract_multiplier=payload.get("contract_multiplier"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid futures contract payload: {exc}") from exc


@dataclass(frozen=True, slots=True)
class FuturesContractRegistry:
    versions: tuple[FuturesContractVersion, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.versions, tuple) or not self.versions:
            raise ValueError("versions must be a non-empty tuple")
        if any(not isinstance(item, FuturesContractVersion) for item in self.versions):
            raise TypeError("versions must contain FuturesContractVersion instances")
        ids = [item.contract_id for item in self.versions]
        if len(ids) != len(set(ids)):
            raise ValueError("contract_id values must be unique")
        for i, left in enumerate(self.versions):
            for right in self.versions[i + 1:]:
                if left.symbol != right.symbol:
                    continue
                valid_overlap = (
                    left.last_trading_date >= right.first_trading_date
                    and right.last_trading_date >= left.first_trading_date
                )
                known_overlap = (
                    left.recorded_until is None or right.recorded_from < left.recorded_until
                ) and (
                    right.recorded_until is None or left.recorded_from < right.recorded_until
                )
                if valid_overlap and known_overlap:
                    raise ValueError(
                        "contract identity versions overlap in valid and transaction time"
                    )

    def resolve(self, symbol: str, valid_date: date, known_as_of: date) -> FuturesContractVersion:
        if not isinstance(valid_date, date) or isinstance(valid_date, datetime):
            raise TypeError("valid_date must be a date")
        if not isinstance(known_as_of, date) or isinstance(known_as_of, datetime):
            raise TypeError("known_as_of must be a date")
        matches = [
            item for item in self.versions
            if item.symbol == symbol and item.valid_on(valid_date) and item.known_on(known_as_of)
        ]
        if len(matches) != 1:
            raise ContractIdentityUnavailableError(
                f"expected exactly one contract for symbol={symbol!r}, "
                f"valid_date={valid_date.isoformat()}, known_as_of={known_as_of.isoformat()}; "
                f"found {len(matches)}"
            )
        return matches[0]

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "1.0", "versions": [item.to_dict() for item in self.versions]}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "FuturesContractRegistry":
        if payload.get("schema_version") != "1.0":
            raise ValueError("unsupported futures contract registry schema_version")
        try:
            return cls(tuple(FuturesContractVersion.from_dict(item) for item in payload["versions"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid futures contract registry: {exc}") from exc

"""Canonical QMSI market-data contract and deterministic validation.

The module deliberately does not infer aggressor flow from OHLCV. It validates
records supplied by an upstream adapter and reports rejected rows explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd

REQUIRED_COLUMNS = (
    "timestamp",
    "symbol",
    "contract",
    "open",
    "high",
    "low",
    "close",
    "volume",
)

NUMERIC_PRICE_COLUMNS = ("open", "high", "low", "close")


@dataclass(frozen=True)
class ValidationReport:
    accepted: pd.DataFrame
    rejected: pd.DataFrame
    warnings: tuple[str, ...]

    @property
    def accepted_count(self) -> int:
        return len(self.accepted)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected)


def validate_bars(frame: pd.DataFrame) -> ValidationReport:
    """Validate canonical OHLCV bars without silently repairing input.

    The timestamp must be timezone-aware. The caller must attach session_id
    using a versioned exchange calendar in a separate, auditable step.
    """
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas.DataFrame")

    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    data = frame.copy()
    data["_source_index"] = data.index
    data["_reject_reason"] = ""

    def reject(mask: pd.Series, reason: str) -> None:
        current = data["_reject_reason"].eq("")
        data.loc[mask & current, "_reject_reason"] = reason

    timestamps = pd.to_datetime(data["timestamp"], errors="coerce")
    reject(timestamps.isna(), "invalid_timestamp")

    # A mixed/naive timestamp column is not accepted as canonical.
    try:
        if timestamps.dt.tz is None:
            reject(timestamps.notna(), "timezone_missing")
        else:
            data["timestamp"] = timestamps.dt.tz_convert("UTC")
    except (AttributeError, TypeError):
        reject(timestamps.notna(), "mixed_or_invalid_timezone")

    for column in NUMERIC_PRICE_COLUMNS:
        values = pd.to_numeric(data[column], errors="coerce")
        reject(values.isna(), f"invalid_{column}")
        reject(~values.map(lambda value: pd.notna(value) and abs(value) != float("inf")), f"nonfinite_{column}")
        data[column] = values

    volume = pd.to_numeric(data["volume"], errors="coerce")
    reject(volume.isna(), "invalid_volume")
    reject(volume.notna() & (volume < 0), "negative_volume")
    data["volume"] = volume

    for column in ("symbol", "contract"):
        invalid = data[column].isna() | data[column].astype(str).str.strip().eq("")
        reject(invalid, f"missing_{column}")

    high_invalid = (
        (data["high"] < data[["open", "close", "low"]].max(axis=1))
        | (data["low"] > data[["open", "close", "high"]].min(axis=1))
    )
    reject(high_invalid.fillna(False), "ohlc_relationship_invalid")

    duplicate_key = ["timestamp", "symbol", "contract"]
    duplicate = data.duplicated(duplicate_key, keep="first")
    reject(duplicate, "duplicate_bar_key")

    rejected_mask = data["_reject_reason"].ne("")
    rejected = data.loc[rejected_mask].copy()
    accepted = data.loc[~rejected_mask].copy()

    accepted = accepted.drop(columns=["_source_index", "_reject_reason"])
    rejected = rejected.rename(columns={"_source_index": "source_index"})
    rejected = rejected.drop(columns=[])

    warnings: list[str] = []
    optional_flow = {"buyer_aggressor_volume", "seller_aggressor_volume"}
    present_flow = optional_flow.intersection(frame.columns)
    if present_flow and present_flow != optional_flow:
        warnings.append("aggressor_volume_incomplete_pair")
    if optional_flow.issubset(frame.columns):
        warnings.append(
            "aggressor_fields_present: verify vendor classification methodology and units"
        )

    return ValidationReport(
        accepted=accepted.reset_index(drop=True),
        rejected=rejected.reset_index(drop=True),
        warnings=tuple(warnings),
    )


def require_session_id(frame: pd.DataFrame) -> None:
    """Fail if session assignment has not been performed."""
    if "session_id" not in frame.columns:
        raise ValueError("session_id missing: join a versioned market calendar first")
    if frame["session_id"].isna().any():
        raise ValueError("session_id contains null values")

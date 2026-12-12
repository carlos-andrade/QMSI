"""Immutable provenance manifest for QMSI raw data batches.

The manifest records claims supplied by the acquisition process; it does not
independently establish source authorization, data correctness, or completeness.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
import hashlib
import json
from pathlib import Path
import re
from typing import Any


class DataGranularity(StrEnum):
    TRADE = "TRADE"
    BAR = "BAR"
    DAILY_AGGREGATE = "DAILY_AGGREGATE"


class RightsStatus(StrEnum):
    UNKNOWN = "UNKNOWN"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    RESTRICTED = "RESTRICTED"


def _aware_utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field} must be datetime")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Return SHA-256 for a file without loading the entire file into memory."""
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class BatchManifest:
    """Provenance record for one immutable raw batch."""

    batch_id: str
    source_id: str
    source_name: str
    acquisition_method: str
    raw_file_reference: str
    instrument: str
    contract: str
    granularity: DataGranularity
    source_timezone: str
    period_start: datetime
    period_end: datetime
    acquired_at: datetime
    raw_sha256: str
    raw_size_bytes: int
    record_count: int
    schema_version: str
    code_version: str
    calendar_version: str | None
    rights_status: RightsStatus
    license_terms_reference: str | None = None
    allowed_operations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in (
            "batch_id", "source_id", "source_name", "acquisition_method",
            "raw_file_reference", "instrument", "contract", "source_timezone",
            "schema_version", "code_version",
        ):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")

        if not re.fullmatch(r"[0-9a-fA-F]{64}", self.raw_sha256):
            raise ValueError("raw_sha256 must contain exactly 64 hexadecimal characters")
        if isinstance(self.raw_size_bytes, bool) or not isinstance(self.raw_size_bytes, int):
            raise TypeError("raw_size_bytes must be an integer")
        if self.raw_size_bytes <= 0:
            raise ValueError("raw_size_bytes must be greater than zero")
        if isinstance(self.record_count, bool) or not isinstance(self.record_count, int):
            raise TypeError("record_count must be an integer")
        if self.record_count <= 0:
            raise ValueError("record_count must be greater than zero")

        if not isinstance(self.granularity, DataGranularity):
            raise TypeError("granularity must be a DataGranularity")
        if not isinstance(self.rights_status, RightsStatus):
            raise TypeError("rights_status must be a RightsStatus")

        start = _aware_utc(self.period_start, "period_start")
        end = _aware_utc(self.period_end, "period_end")
        acquired = _aware_utc(self.acquired_at, "acquired_at")
        if end < start:
            raise ValueError("period_end must not precede period_start")
        object.__setattr__(self, "period_start", start)
        object.__setattr__(self, "period_end", end)
        object.__setattr__(self, "acquired_at", acquired)

        if self.calendar_version is not None and not self.calendar_version.strip():
            raise ValueError("calendar_version must be non-empty when supplied")
        if self.license_terms_reference is not None and not self.license_terms_reference.strip():
            raise ValueError("license_terms_reference must be non-empty when supplied")
        if not isinstance(self.allowed_operations, tuple):
            raise TypeError("allowed_operations must be a tuple")
        if any(not isinstance(item, str) or not item.strip() for item in self.allowed_operations):
            raise ValueError("allowed_operations entries must be non-empty strings")
        if self.rights_status is RightsStatus.APPROVED and not self.license_terms_reference:
            raise ValueError("APPROVED rights require a license_terms_reference")

    def to_dict(self) -> dict[str, Any]:
        """Serialize to JSON-compatible primitives with stable enum/time formats."""
        payload = asdict(self)
        payload["granularity"] = self.granularity.value
        payload["rights_status"] = self.rights_status.value
        for field in ("period_start", "period_end", "acquired_at"):
            payload[field] = getattr(self, field).isoformat()
        payload["allowed_operations"] = list(self.allowed_operations)
        return payload

    def to_json(self) -> str:
        """Return deterministic JSON suitable for version control and hashing."""
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    def verify_raw_file(self, path: str | Path) -> None:
        """Raise ValueError if the referenced raw file size or SHA-256 differs."""
        raw_path = Path(path)
        actual_size = raw_path.stat().st_size
        if actual_size != self.raw_size_bytes:
            raise ValueError(
                f"raw file size mismatch: expected {self.raw_size_bytes}, got {actual_size}"
            )
        actual_hash = sha256_file(raw_path)
        if actual_hash.lower() != self.raw_sha256.lower():
            raise ValueError("raw file SHA-256 mismatch")

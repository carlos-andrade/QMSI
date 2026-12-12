from datetime import datetime, timezone
import hashlib
import json

import pytest

from qmsi.data_manifest import (
    BatchManifest,
    DataGranularity,
    RightsStatus,
    sha256_file,
)


def make_manifest(**overrides):
    values = {
        "batch_id": "pilot-2026-12-12-001",
        "source_id": "B3_ARCHIVE",
        "source_name": "B3 archive",
        "acquisition_method": "manual_download",
        "raw_file_reference": "raw/WIN_sample.dat",
        "instrument": "WIN",
        "contract": "WINZ26",
        "granularity": DataGranularity.TRADE,
        "source_timezone": "America/Sao_Paulo",
        "period_start": datetime(2026, 12, 12, 9, tzinfo=timezone.utc),
        "period_end": datetime(2026, 12, 12, 18, tzinfo=timezone.utc),
        "acquired_at": datetime(2026, 12, 12, 19, tzinfo=timezone.utc),
        "raw_sha256": "a" * 64,
        "raw_size_bytes": 100,
        "record_count": 10,
        "schema_version": "qmsi-tick-v1",
        "code_version": "git:abc123",
        "calendar_version": None,
        "rights_status": RightsStatus.REVIEW_REQUIRED,
        "license_terms_reference": None,
        "allowed_operations": (),
    }
    values.update(overrides)
    return BatchManifest(**values)


def test_manifest_serializes_deterministically():
    manifest = make_manifest()
    first = manifest.to_json()
    second = manifest.to_json()
    assert first == second
    payload = json.loads(first)
    assert payload["granularity"] == "TRADE"
    assert payload["rights_status"] == "REVIEW_REQUIRED"
    assert payload["period_start"].endswith("+00:00")


def test_manifest_normalizes_aware_timestamps_to_utc():
    manifest = make_manifest(
        period_start=datetime(2026, 12, 12, 6, tzinfo=timezone.utc).astimezone(
            timezone.utc
        )
    )
    assert manifest.period_start.tzinfo == timezone.utc


def test_manifest_rejects_naive_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        make_manifest(period_start=datetime(2026, 12, 12, 9))


def test_manifest_rejects_inverted_period():
    with pytest.raises(ValueError, match="must not precede"):
        make_manifest(
            period_start=datetime(2026, 12, 12, 18, tzinfo=timezone.utc),
            period_end=datetime(2026, 12, 12, 9, tzinfo=timezone.utc),
        )


def test_manifest_rejects_invalid_hash():
    with pytest.raises(ValueError, match="64 hexadecimal"):
        make_manifest(raw_sha256="not-a-hash")


def test_manifest_rejects_nonpositive_counts():
    with pytest.raises(ValueError, match="greater than zero"):
        make_manifest(record_count=0)


def test_approved_rights_require_reference():
    with pytest.raises(ValueError, match="license_terms_reference"):
        make_manifest(rights_status=RightsStatus.APPROVED)


def test_sha256_file_and_verification(tmp_path):
    raw = tmp_path / "sample.bin"
    raw.write_bytes(b"QMSI raw sample")
    manifest = make_manifest(
        raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),
        raw_size_bytes=raw.stat().st_size,
    )
    assert sha256_file(raw) == manifest.raw_sha256
    manifest.verify_raw_file(raw)


def test_verify_raw_file_rejects_changed_content(tmp_path):
    raw = tmp_path / "sample.bin"
    raw.write_bytes(b"original")
    manifest = make_manifest(
        raw_sha256=hashlib.sha256(b"original").hexdigest(),
        raw_size_bytes=len(b"original"),
    )
    raw.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        manifest.verify_raw_file(raw)


def test_manifest_rejects_invalid_granularity_type():
    with pytest.raises(TypeError, match="DataGranularity"):
        make_manifest(granularity="TRADE")

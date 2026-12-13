from dataclasses import replace
from datetime import date
import json
import pytest

from qmsi.contract_registry import (
    ContractIdentityUnavailableError,
    FuturesContractRegistry,
    FuturesContractVersion,
)


def version(
    contract_id="WINZ26-V1",
    recorded_from=date(2026, 1, 1),
    recorded_until=None,
    first=date(2026, 1, 1),
    last=date(2026, 12, 16),
):
    return FuturesContractVersion(
        contract_id=contract_id,
        exchange="B3",
        product_code="WIN",
        symbol="WINZ26",
        underlying="IBOVESPA",
        expiry_date=date(2026, 12, 16),
        first_trading_date=first,
        last_trading_date=last,
        published_on=date(2025, 12, 1),
        recorded_from=recorded_from,
        recorded_until=recorded_until,
        source_reference="synthetic-contract-fixture",
        tick_size=None,
        contract_multiplier=None,
    )


def test_resolves_contract_by_valid_and_knowledge_time():
    old = version(recorded_until=date(2026, 6, 1))
    corrected = version("WINZ26-V2", recorded_from=date(2026, 6, 1))
    registry = FuturesContractRegistry((old, corrected))
    assert registry.resolve("WINZ26", date(2026, 4, 1), date(2026, 5, 31)).contract_id == "WINZ26-V1"
    assert registry.resolve("WINZ26", date(2026, 4, 1), date(2026, 6, 1)).contract_id == "WINZ26-V2"


def test_rejects_simultaneous_bitemporal_overlap():
    with pytest.raises(ValueError, match="overlap"):
        FuturesContractRegistry((version(), version("WINZ26-V2")))


def test_does_not_infer_missing_contract_metadata():
    item = version()
    assert item.tick_size is None
    assert item.contract_multiplier is None


def test_missing_contract_resolution_is_explicit():
    registry = FuturesContractRegistry((version(),))
    with pytest.raises(ContractIdentityUnavailableError):
        registry.resolve("WINZ26", date(2027, 1, 1), date(2027, 1, 1))


def test_json_round_trip_is_deterministic():
    registry = FuturesContractRegistry((version(),))
    restored = FuturesContractRegistry.from_dict(json.loads(registry.to_json()))
    assert restored == registry
    assert restored.to_json() == registry.to_json()


def test_rejects_invalid_trading_interval():
    with pytest.raises(ValueError, match="last_trading_date"):
        replace(version(), last_trading_date=date(2025, 12, 31))

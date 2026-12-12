from dataclasses import replace
from datetime import date, datetime
import json
from pathlib import Path

import pytest

from qmsi.schedule_registry import (
    FactStatus,
    ScheduleFact,
    ScheduleRegistry,
    ScheduleUnavailableError,
    ScheduleVersion,
)


def make_version(
    schedule_id="S1",
    start=date(2025, 11, 3),
    end=date(2026, 3, 8),
    instrument="FUT WIN",
):
    return ScheduleVersion(
        schedule_id=schedule_id,
        exchange="B3",
        instrument=instrument,
        timezone_name="America/Sao_Paulo",
        effective_from=start,
        effective_until=end,
        published_on=date(2025, 10, 23),
        source_title="B3 Circular 043/2025-VNC",
        source_reference="https://www.b3.com.br/circular-043",
        facts=(
            ScheduleFact(
                "REGULAR_TRADING_OPEN",
                FactStatus.DOCUMENTED,
                "09:00",
                "Trading open",
                "Published in FUT WIN row",
            ),
            ScheduleFact(
                "PRE_OPEN_START",
                FactStatus.DERIVED,
                "08:55",
                "Pre-open start",
                "09:00 less five minutes under note (1)",
            ),
            ScheduleFact(
                "ELECTRONIC_CALL_END",
                FactStatus.NOT_SPECIFIED,
                None,
                "Electronic call end",
                "No end field in the source table",
            ),
            ScheduleFact(
                "EXTENDED_TRADING_D0_START",
                FactStatus.NOT_SCHEDULED,
                None,
                "Extended trading D0",
                "Dash in the FUT WIN table",
            ),
        ),
    )


def test_registry_resolves_inclusive_validity_boundaries():
    first = make_version()
    second = make_version(
        "S2", date(2026, 3, 9), date(2026, 11, 2)
    )
    registry = ScheduleRegistry((first, second))
    assert registry.resolve("FUT WIN", date(2025, 11, 3)).schedule_id == "S1"
    assert registry.resolve("FUT WIN", date(2026, 3, 8)).schedule_id == "S1"
    assert registry.resolve("FUT WIN", date(2026, 3, 9)).schedule_id == "S2"
    assert registry.resolve("FUT WIN", date(2026, 11, 2)).schedule_id == "S2"


def test_registry_rejects_overlapping_validity_intervals():
    first = make_version()
    second = make_version("S2", date(2026, 3, 8), None)
    with pytest.raises(ValueError, match="overlap in both valid time and transaction time"):
        ScheduleRegistry((first, second))


def test_registry_rejects_duplicate_schedule_ids():
    first = make_version()
    second = make_version("S1", date(2026, 3, 9), None)
    with pytest.raises(ValueError, match="unique"):
        ScheduleRegistry((first, second))


def test_registry_does_not_fill_coverage_gaps():
    first = make_version(end=date(2026, 3, 7))
    second = make_version("S2", date(2026, 3, 9), None)
    registry = ScheduleRegistry((first, second))
    with pytest.raises(ScheduleUnavailableError):
        registry.resolve("FUT WIN", date(2026, 3, 8))


def test_registry_requires_exact_instrument_match():
    registry = ScheduleRegistry((make_version(),))
    with pytest.raises(ScheduleUnavailableError):
        registry.resolve("WIN", date(2026, 1, 5))


def test_fact_statuses_distinguish_missing_from_not_scheduled():
    version = make_version()
    assert version.fact("ELECTRONIC_CALL_END").status is FactStatus.NOT_SPECIFIED
    assert version.fact("EXTENDED_TRADING_D0_START").status is FactStatus.NOT_SCHEDULED
    assert version.fact("PRE_OPEN_START").status is FactStatus.DERIVED


def test_documented_and_derived_facts_require_values():
    with pytest.raises(ValueError, match="require a value"):
        ScheduleFact(
            "BAD", FactStatus.DOCUMENTED, None, "Meaning", "Source"
        )
    with pytest.raises(ValueError, match="require a value"):
        ScheduleFact(
            "BAD", FactStatus.DERIVED, None, "Meaning", "Source"
        )


def test_absence_statuses_reject_values():
    with pytest.raises(ValueError, match="must not contain a value"):
        ScheduleFact(
            "BAD", FactStatus.NOT_SPECIFIED, "18:30", "Meaning", "Source"
        )


def test_schedule_allows_publication_that_declares_retroactive_validity():
    retroactive = ScheduleVersion(
        schedule_id="RETRO",
        exchange="B3",
        instrument="FUT WIN",
        timezone_name="America/Sao_Paulo",
        effective_from=date(2025, 3, 10),
        effective_until=None,
        published_on=date(2025, 3, 25),
        source_title="B3 Circular errata",
        source_reference="https://www.b3.com.br/source",
        facts=(ScheduleFact(
            "OPEN", FactStatus.DOCUMENTED, "09:00", "Open", "Source"
        ),),
        recorded_from=date(2025, 3, 25),
    )
    assert retroactive.effective_from == date(2025, 3, 10)
    assert retroactive.recorded_from == date(2025, 3, 25)


def test_schedule_rejects_recording_before_publication():
    with pytest.raises(ValueError, match="cannot precede publication"):
        ScheduleVersion(
            schedule_id="BAD",
            exchange="B3",
            instrument="FUT WIN",
            timezone_name="America/Sao_Paulo",
            effective_from=date(2025, 3, 10),
            effective_until=None,
            published_on=date(2025, 3, 25),
            recorded_from=date(2025, 3, 24),
            source_title="Source",
            source_reference="URL",
            facts=(ScheduleFact(
                "OPEN", FactStatus.DOCUMENTED, "09:00", "Open", "Source"
            ),),
        )


def test_bitemporal_resolution_reconstructs_what_was_known_at_cutoff():
    first = make_version("V1", date(2025, 3, 10), date(2025, 12, 31))
    first = replace(
        first, published_on=date(2025, 3, 10),
        recorded_from=date(2025, 3, 10), recorded_until=date(2025, 3, 25)
    )
    corrected = replace(
        first, schedule_id="V2", published_on=date(2025, 3, 25),
        recorded_from=date(2025, 3, 25), recorded_until=None,
        supersedes_schedule_ids=("V1",)
    )
    registry = ScheduleRegistry((first, corrected))

    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 3, 24)
    ).schedule_id == "V1"
    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 3, 25)
    ).schedule_id == "V2"
    assert registry.resolve("FUT WIN", date(2025, 4, 1)).schedule_id == "V2"


def test_bitemporal_registry_rejects_overlap_in_both_time_dimensions():
    first = make_version("V1", date(2025, 3, 10), date(2025, 12, 31))
    second = replace(first, schedule_id="V2")
    with pytest.raises(ValueError, match="both valid time and transaction time"):
        ScheduleRegistry((first, second))


def test_bitemporal_registry_allows_valid_time_overlap_when_knowledge_is_sequential():
    first = make_version("V1", date(2025, 3, 10), date(2025, 12, 31))
    first = replace(
        first, published_on=date(2025, 3, 10),
        recorded_from=date(2025, 3, 10), recorded_until=date(2025, 3, 25)
    )
    second = replace(
        first, schedule_id="V2", published_on=date(2025, 3, 25),
        recorded_from=date(2025, 3, 25), recorded_until=None,
        supersedes_schedule_ids=("V1",)
    )
    registry = ScheduleRegistry((first, second))
    assert registry.resolve("FUT WIN", date(2025, 4, 1), date(2025, 3, 24)).schedule_id == "V1"
    assert registry.resolve("FUT WIN", date(2025, 4, 1), date(2025, 3, 25)).schedule_id == "V2"


def test_bitemporal_registry_rejects_unknown_superseded_id():
    version = replace(
        make_version(), supersedes_schedule_ids=("MISSING",)
    )
    with pytest.raises(ValueError, match="unknown superseded"):
        ScheduleRegistry((version,))


def test_bitemporal_registry_rejects_supersession_cycle():
    first = replace(
        make_version("V1"), supersedes_schedule_ids=("V2",)
    )
    second = replace(
        make_version("V2", date(2026, 3, 9), None),
        published_on=date(2025, 10, 24),
        recorded_from=date(2025, 10, 24),
        supersedes_schedule_ids=("V1",)
    )
    with pytest.raises(ValueError, match="acyclic"):
        ScheduleRegistry((first, second))


def test_datetime_is_not_accepted_as_trading_date():
    registry = ScheduleRegistry((make_version(),))
    with pytest.raises(TypeError, match="must be a date"):
        registry.resolve("FUT WIN", datetime(2026, 1, 5))


def test_registry_json_round_trip_is_deterministic():
    registry = ScheduleRegistry((make_version(),))
    restored = ScheduleRegistry.from_dict(json.loads(registry.to_json()))
    assert restored == registry
    assert restored.to_json() == registry.to_json()


def test_official_win_schedule_config_loads_and_resolves_expected_periods():
    path = (
        Path(__file__).resolve().parents[1]
        / "config"
        / "calendars"
        / "b3_win_schedule_versions_2025_2026.json"
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    registry = ScheduleRegistry.from_dict(payload)
    assert registry.resolve("FUT WIN", date(2025, 11, 3)).schedule_id == (
        "B3-OC-043-2025-VNC-FUT-WIN"
    )
    assert registry.resolve("FUT WIN", date(2026, 3, 9)).schedule_id == (
        "B3-OC-005-2026-PRE-FUT-WIN"
    )
    assert registry.resolve("FUT WIN", date(2026, 11, 3)).schedule_id == (
        "B3-OC-050-2026-VNC-FUT-WIN"
    )
    current = registry.resolve("FUT WIN", date(2026, 12, 12))
    assert current.fact("REGULAR_TRADING_OPEN").value == "09:00"
    assert current.fact("PRE_OPEN_START").value == "08:55"
    assert current.fact("ELECTRONIC_CALL_END").status is FactStatus.NOT_SPECIFIED
    assert current.fact("EXTENDED_TRADING_D0_START").status is FactStatus.NOT_SCHEDULED

    february = registry.resolve("FUT WIN", date(2026, 8, 1))
    assert february.fact("SETTLEMENT_PRICE_WINDOW").status is FactStatus.NOT_SPECIFIED

    november_2025 = registry.resolve("FUT WIN", date(2025, 12, 1))
    assert november_2025.fact("SETTLEMENT_PRICE_WINDOW").value == "18:00-18:15"

    # Point-in-time queries must not expose a schedule before its publication.
    with pytest.raises(ScheduleUnavailableError):
        registry.resolve(
            "FUT WIN", date(2026, 3, 10), known_as_of=date(2026, 2, 23)
        )
    assert registry.resolve(
        "FUT WIN", date(2026, 3, 10), known_as_of=date(2026, 2, 24)
    ).schedule_id == "B3-OC-005-2026-PRE-FUT-WIN"
    with pytest.raises(ScheduleUnavailableError):
        registry.resolve(
            "FUT WIN", date(2026, 11, 3), known_as_of=date(2026, 10, 12)
        )
    assert registry.resolve(
        "FUT WIN", date(2026, 11, 3), known_as_of=date(2026, 10, 13)
    ).schedule_id == "B3-OC-050-2026-VNC-FUT-WIN"

    # Historical retroactive publications: same market-valid interval,
    # different knowledge intervals.
    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 3, 24)
    ).schedule_id == "B3-OC-014-2025-PRE-FUT-WIN"
    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 3, 25)
    ).schedule_id == "B3-OC-040-2025-PRE-FUT-WIN"
    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 6, 25)
    ).schedule_id == "B3-OC-040-2025-PRE-FUT-WIN"
    assert registry.resolve(
        "FUT WIN", date(2025, 4, 1), known_as_of=date(2025, 6, 26)
    ).schedule_id == "B3-OC-017-2025-VNC-FUT-WIN"

    # The October publication is for the November validity window; it does
    # not erase the then-current schedule for October trading dates.
    assert registry.resolve(
        "FUT WIN", date(2025, 10, 20), known_as_of=date(2025, 10, 15)
    ).schedule_id == "B3-OC-017-2025-VNC-FUT-WIN"
    assert registry.resolve(
        "FUT WIN", date(2025, 11, 5), known_as_of=date(2025, 10, 15)
    ).schedule_id == "B3-OC-040-2025-VNC-FUT-WIN"
    assert registry.resolve(
        "FUT WIN", date(2025, 11, 5), known_as_of=date(2025, 10, 23)
    ).schedule_id == "B3-OC-043-2025-VNC-FUT-WIN"

    early_2025 = registry.resolve("FUT WIN", date(2025, 4, 1))
    assert early_2025.fact("EXPIRING_CONTRACT_TRADING_CLOSE").value == "17:00"
    assert early_2025.fact("SETTLEMENT_PRICE_WINDOW").value == "17:00-17:15"
    late_2025 = registry.resolve("FUT WIN", date(2025, 11, 5))
    assert late_2025.fact("EXPIRING_CONTRACT_TRADING_CLOSE").value == "18:00"
    assert late_2025.fact("SETTLEMENT_PRICE_WINDOW").value == "18:00-18:15"



def test_schedule_rejects_unknown_iana_timezone():
    version = make_version()
    with pytest.raises(ValueError, match="unknown IANA timezone"):
        invalid = ScheduleVersion(
            schedule_id="BAD-TZ",
            exchange=version.exchange,
            instrument=version.instrument,
            timezone_name="Mars/Olympus",
            effective_from=version.effective_from,
            effective_until=version.effective_until,
            published_on=version.published_on,
            source_title=version.source_title,
            source_reference=version.source_reference,
            facts=version.facts,
        )
        ScheduleRegistry((invalid,))

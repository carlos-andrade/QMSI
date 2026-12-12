from datetime import date
import json
from pathlib import Path

from qmsi.market_calendar import NonTradingDay


CONFIG = (
    Path(__file__).resolve().parents[1]
    / "config"
    / "calendars"
    / "b3_win_2026_exceptions.json"
)


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def test_b3_win_2026_non_trading_dates_are_ordered_and_source_attributed():
    payload = load_config()
    records = payload["non_trading_days"]

    assert payload["market"] == "FUT WIN"
    assert payload["timezone_name"] == "America/Sao_Paulo"
    assert len(records) == 14
    dates = [date.fromisoformat(item["session_date"]) for item in records]
    assert dates == sorted(dates)
    assert len(dates) == len(set(dates))

    exceptions = tuple(
        NonTradingDay(
            session_date=date.fromisoformat(item["session_date"]),
            reason=item["reason"],
            source_reference=item["source_reference"],
        )
        for item in records
    )
    assert all(item.source_reference.startswith("https://www.b3.com.br/") for item in exceptions)


def test_ash_wednesday_special_session_is_facts_only_not_executable():
    special = load_config()["special_sessions"][0]

    assert special["session_date"] == "2026-02-18"
    assert special["session_kind"] == "SPECIAL"
    assert special["schedule_id"] == "B3-OC-003-2026-VNC-ASH-WEDNESDAY-DERIVATIVES"
    assert special["operational_status"] == "FACTS_ONLY_NOT_EXECUTABLE"

    facts = {item["key"]: item for item in special["facts"]}
    assert facts["PRE_OPEN_START"]["value"] == "12:55"
    assert facts["REGULAR_TRADING_OPEN"]["value"] == "13:00"
    assert facts["REGULAR_TRADING_CLOSE"]["status"] == "NOT_SPECIFIED"
    assert facts["REGULAR_TRADING_CLOSE"]["value"] is None
    assert facts["ELECTRONIC_CALL_END"]["status"] == "NOT_SPECIFIED"


def test_explicit_non_closures_are_not_added_to_non_trading_dates():
    payload = load_config()
    closed_dates = {item["session_date"] for item in payload["non_trading_days"]}
    explicit_non_closures = {item["date"] for item in payload["explicit_non_closures"]}

    assert "2026-07-09" in explicit_non_closures
    assert "2026-07-03" in explicit_non_closures
    assert closed_dates.isdisjoint(explicit_non_closures)


def test_holiday_dates_match_listed_segment_scope():
    payload = load_config()
    reasons = " ".join(item["reason"] for item in payload["non_trading_days"])
    assert "segmento Listado" in reasons

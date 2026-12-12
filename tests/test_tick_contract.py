from datetime import datetime, timezone
from decimal import Decimal

import pytest

from qmsi.tick_contract import (
    AggressorSide,
    EventAction,
    TickEvent,
)


def valid_event(**overrides):
    values = {
        "event_timestamp": datetime.fromisoformat("2026-12-10T10:00:00-03:00"),
        "symbol": "WIN",
        "contract": "WING27",
        "price": Decimal("158430"),
        "quantity": Decimal("2"),
        "source_id": "fixture-source",
        "trade_id": "trade-001",
        "sequence_number": 1,
    }
    values.update(overrides)
    return TickEvent(**values)


def test_event_timestamp_is_normalized_to_utc():
    event = valid_event()
    assert event.event_timestamp == datetime(
        2026, 12, 10, 13, 0, tzinfo=timezone.utc
    )


def test_naive_event_timestamp_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        valid_event(event_timestamp=datetime(2026, 12, 10, 13, 0))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("price", Decimal("0")),
        ("price", Decimal("NaN")),
        ("quantity", Decimal("-1")),
        ("quantity", Decimal("Infinity")),
    ],
)
def test_non_positive_or_non_finite_values_are_rejected(field, value):
    with pytest.raises(ValueError):
        valid_event(**{field: value})


def test_float_price_is_rejected_to_avoid_binary_float_semantics():
    with pytest.raises(TypeError, match="must be Decimal"):
        valid_event(price=158430.0)


def test_aggressor_side_requires_documented_method():
    with pytest.raises(ValueError, match="aggressor_method is required"):
        valid_event(aggressor_side=AggressorSide.BUY)

    event = valid_event(
        aggressor_side=AggressorSide.BUY,
        aggressor_method="source-classified",
    )
    assert event.aggressor_side is AggressorSide.BUY


def test_unknown_aggressor_is_valid_without_inventing_a_side():
    event = valid_event(aggressor_side=AggressorSide.UNKNOWN)
    assert event.aggressor_method is None


def test_correction_requires_reference_to_original_trade():
    with pytest.raises(ValueError, match="reference_trade_id is required"):
        valid_event(event_action=EventAction.CORRECTION)

    event = valid_event(
        event_action=EventAction.CORRECTION,
        reference_trade_id="trade-000",
    )
    assert event.reference_trade_id == "trade-000"


def test_sequence_number_must_be_non_negative_integer():
    with pytest.raises(ValueError, match="non-negative"):
        valid_event(sequence_number=-1)
    with pytest.raises(TypeError, match="integer"):
        valid_event(sequence_number=True)


def test_receive_timestamp_must_be_timezone_aware():
    with pytest.raises(ValueError, match="timezone-aware"):
        valid_event(receive_timestamp=datetime(2026, 12, 10, 13, 0))


def test_optional_metadata_must_be_nonempty_strings_when_supplied():
    with pytest.raises(TypeError, match="trade_id must be a string"):
        valid_event(trade_id=123)
    with pytest.raises(TypeError, match="aggressor_method must be a string"):
        valid_event(aggressor_method=123)
    with pytest.raises(ValueError, match="raw_payload_reference must be non-empty"):
        valid_event(raw_payload_reference=" ")
    with pytest.raises(TypeError, match="reference_trade_id must be a string"):
        valid_event(
            event_action=EventAction.CANCEL,
            reference_trade_id=123,
        )

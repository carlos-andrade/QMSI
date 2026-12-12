from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from qmsi.channels.channel_p import calculate_price_features
from qmsi.tick_contract import TickEvent


def build_events(prices, *, scale="1"):
    base = datetime(2026, 12, 12, 13, 0, tzinfo=timezone.utc)
    return [
        TickEvent(
            event_timestamp=base + timedelta(seconds=index),
            symbol="WIN",
            contract="WINZ26",
            price=Decimal(str(price)) * Decimal(scale),
            quantity=Decimal("1"),
            source_id="property-test",
        )
        for index, price in enumerate(prices)
    ]


@pytest.mark.parametrize(
    "prices",
    [
        [100, 101],
        [100, 102, 101, 104],
        [104, 102, 100],
        [100, 100, 100],
        [100, 103, 99, 102, 98, 105],
    ],
)
def test_efficiency_bounds_and_path_dominates_displacement(prices):
    result = calculate_price_features(
        build_events(prices),
        session_id="S1",
        window_size=len(prices),
    )
    assert -1.0 <= result.signed_efficiency <= 1.0
    assert 0.0 <= result.directional_efficiency <= 1.0
    assert result.path_length >= abs(result.net_displacement)


def test_efficiency_is_invariant_to_positive_price_scale():
    prices = [100, 103, 101, 106, 104]
    baseline = calculate_price_features(
        build_events(prices), session_id="S1", window_size=len(prices)
    )
    scaled = calculate_price_features(
        build_events(prices, scale="1000"),
        session_id="S1",
        window_size=len(prices),
    )
    assert scaled.signed_efficiency == pytest.approx(baseline.signed_efficiency)
    assert scaled.directional_efficiency == pytest.approx(
        baseline.directional_efficiency
    )


def test_realized_variation_is_finite_for_win_scale_prices():
    prices = [158000, 158005, 157995, 158010, 158000]
    result = calculate_price_features(
        build_events(prices), session_id="S1", window_size=len(prices)
    )
    assert result.realized_variation >= 0.0
    assert result.realized_variation < float("inf")
    assert result.log_return == pytest.approx(
        __import__("math").log(prices[-1] / prices[0])
    )

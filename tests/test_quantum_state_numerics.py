import math

import pytest

from qmsi.core.state import normalize_state


@pytest.mark.parametrize(
    "amplitudes",
    [
        (complex(1e308, 0), complex(1e308, 0)),
        (complex(1.79e308, 0), complex(1.79e308, 0)),
        (complex(1e-200, 0), complex(1e-200, 0)),
        (complex(3e-250, 4e-250), complex(0, 5e-250)),
    ],
)
def test_normalize_state_is_stable_for_extreme_finite_magnitudes(amplitudes):
    alpha, beta = normalize_state(amplitudes, zero_tolerance=0.0)
    norm_squared = abs(alpha) ** 2 + abs(beta) ** 2
    assert math.isclose(norm_squared, 1.0, rel_tol=0.0, abs_tol=1e-12)


def test_normalize_state_rejects_vector_below_absolute_zero_tolerance():
    with pytest.raises(ValueError, match="numerically null"):
        normalize_state((1e-200 + 0j, 1e-200 + 0j))


def test_normalize_state_rejects_zero_vector_when_tolerance_is_zero():
    with pytest.raises(ValueError, match="numerically null"):
        normalize_state((0j, 0j), zero_tolerance=0.0)

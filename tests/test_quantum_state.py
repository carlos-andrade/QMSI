import math

import pytest

from qmsi.core.state import (
    density_matrix_from_ensemble,
    normalize_state,
    pure_density_matrix,
    purity,
    shannon_entropy,
    validate_density_matrix,
    validate_state,
    von_neumann_entropy,
)


def test_normalize_complex_state():
    alpha, beta = normalize_state([3 + 0j, 4j])
    assert abs(abs(alpha) ** 2 + abs(beta) ** 2 - 1.0) < 1e-12


def test_normalize_rejects_wrong_dimension_and_zero_vector():
    with pytest.raises(ValueError):
        normalize_state([1, 2, 3])
    with pytest.raises(ValueError):
        normalize_state([0j, 0j])


def test_normalize_rejects_non_finite_values():
    with pytest.raises(ValueError):
        normalize_state([complex(float("nan"), 0), 1])


def test_validate_state_requires_normalization():
    with pytest.raises(ValueError, match="not normalized"):
        validate_state([1 + 0j, 1 + 0j])


def test_pure_density_matrix_is_valid_and_has_unit_purity():
    rho = pure_density_matrix(normalize_state([1, 1j]))
    validate_density_matrix(rho)
    assert purity(rho) == pytest.approx(1.0)
    assert von_neumann_entropy(rho) == pytest.approx(0.0, abs=1e-12)


def test_orthogonal_equal_mixture_has_half_purity_and_one_bit_entropy():
    rho = density_matrix_from_ensemble(
        [normalize_state([1, 0]), normalize_state([0, 1])],
        [0.5, 0.5],
    )
    assert purity(rho) == pytest.approx(0.5)
    assert von_neumann_entropy(rho) == pytest.approx(1.0)


def test_ensemble_rejects_invalid_weights():
    state = normalize_state([1, 0])
    with pytest.raises(ValueError):
        density_matrix_from_ensemble([state], [0.8])
    with pytest.raises(ValueError):
        density_matrix_from_ensemble([state], [-0.1])


def test_density_matrix_rejects_non_hermitian_matrix():
    with pytest.raises(ValueError, match="Hermitian"):
        validate_density_matrix([[0.5, 0.2j], [0.2j, 0.5]])


def test_density_matrix_rejects_non_unit_trace():
    with pytest.raises(ValueError, match="trace"):
        validate_density_matrix([[0.2, 0], [0, 0.2]])


def test_density_matrix_rejects_non_positive_matrix():
    with pytest.raises(ValueError, match="positive semidefinite"):
        validate_density_matrix([[0.5, 0.8], [0.8, 0.5]])


def test_shannon_entropy_binary_extremes():
    assert shannon_entropy([1.0, 0.0]) == pytest.approx(0.0)
    assert shannon_entropy([0.5, 0.5]) == pytest.approx(1.0)


def test_shannon_entropy_rejects_invalid_distribution():
    with pytest.raises(ValueError):
        shannon_entropy([0.2, 0.2])
    with pytest.raises(ValueError):
        shannon_entropy([1.1, -0.1])


def test_global_phase_does_not_change_density_matrix():
    state = normalize_state([1, 1j])
    phase = complex(math.cos(0.73), math.sin(0.73))
    rotated = tuple(phase * value for value in state)
    rho_a = pure_density_matrix(state)
    rho_b = pure_density_matrix(rotated)
    for row in range(2):
        for column in range(2):
            assert rho_a[row][column] == pytest.approx(rho_b[row][column])

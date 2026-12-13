"""Mathematical primitives for the QMSI two-dimensional state space.

This module deliberately does not assign market meaning to amplitudes and does
not estimate phases, channels, or future-event probabilities.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import TypeAlias

ComplexVector: TypeAlias = tuple[complex, complex]
DensityMatrix: TypeAlias = tuple[
    tuple[complex, complex],
    tuple[complex, complex],
]


def _finite_complex(value: complex, name: str) -> complex:
    try:
        number = complex(value)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be convertible to complex") from exc
    if not (math.isfinite(number.real) and math.isfinite(number.imag)):
        raise ValueError(f"{name} must be finite")
    return number


def normalize_state(
    amplitudes: Sequence[complex],
    *,
    zero_tolerance: float = 1e-15,
) -> ComplexVector:
    """Return a normalized two-component complex state vector."""
    if len(amplitudes) != 2:
        raise ValueError("a QMSI V1 state must contain exactly two amplitudes")
    if zero_tolerance < 0 or not math.isfinite(zero_tolerance):
        raise ValueError("zero_tolerance must be finite and non-negative")

    alpha = _finite_complex(amplitudes[0], "alpha")
    beta = _finite_complex(amplitudes[1], "beta")
    scale = max(abs(alpha), abs(beta))
    if scale == 0.0:
        raise ValueError("cannot normalize a zero or numerically null vector")

    # Scale before computing the norm: finite components can still overflow
    # when squared, and direct norm multiplication can overflow as well.
    scaled_alpha = alpha / scale
    scaled_beta = beta / scale
    scaled_norm = math.hypot(abs(scaled_alpha), abs(scaled_beta))
    # Compare scale * scaled_norm with zero_tolerance without multiplying.
    if scale <= zero_tolerance / scaled_norm:
        raise ValueError("cannot normalize a zero or numerically null vector")

    return (scaled_alpha / scaled_norm, scaled_beta / scaled_norm)


def validate_state(
    state: Sequence[complex],
    *,
    tolerance: float = 1e-10,
) -> ComplexVector:
    """Validate a normalized two-component state and return it as a tuple."""
    if len(state) != 2:
        raise ValueError("a QMSI V1 state must contain exactly two amplitudes")
    if tolerance < 0 or not math.isfinite(tolerance):
        raise ValueError("tolerance must be finite and non-negative")
    alpha = _finite_complex(state[0], "alpha")
    beta = _finite_complex(state[1], "beta")
    norm_squared = abs(alpha) ** 2 + abs(beta) ** 2
    if not math.isclose(norm_squared, 1.0, rel_tol=0.0, abs_tol=tolerance):
        raise ValueError("state vector is not normalized")
    return (alpha, beta)


def pure_density_matrix(state: Sequence[complex]) -> DensityMatrix:
    """Build rho = |psi><psi| from a normalized pure state."""
    alpha, beta = validate_state(state)
    return (
        (alpha * alpha.conjugate(), alpha * beta.conjugate()),
        (beta * alpha.conjugate(), beta * beta.conjugate()),
    )


def density_matrix_from_ensemble(
    states: Iterable[Sequence[complex]],
    weights: Iterable[float],
) -> DensityMatrix:
    """Build a statistical mixture sum_i w_i |psi_i><psi_i|.

    Weights must be finite, non-negative, and sum to one. No market-specific
    interpretation is assigned to the ensemble.
    """
    state_list = [validate_state(state) for state in states]
    weight_list = [float(weight) for weight in weights]
    if not state_list or len(state_list) != len(weight_list):
        raise ValueError("states and weights must have the same non-zero length")
    if any(not math.isfinite(w) or w < 0 for w in weight_list):
        raise ValueError("ensemble weights must be finite and non-negative")
    if not math.isclose(sum(weight_list), 1.0, rel_tol=0.0, abs_tol=1e-10):
        raise ValueError("ensemble weights must sum to one")

    entries = [[0j, 0j], [0j, 0j]]
    for state, weight in zip(state_list, weight_list, strict=True):
        rho = pure_density_matrix(state)
        for row in range(2):
            for column in range(2):
                entries[row][column] += weight * rho[row][column]
    return (
        (entries[0][0], entries[0][1]),
        (entries[1][0], entries[1][1]),
    )


def validate_density_matrix(
    matrix: Sequence[Sequence[complex]],
    *,
    tolerance: float = 1e-10,
) -> DensityMatrix:
    """Validate 2x2 density-matrix shape, finiteness, Hermiticity, trace and PSD."""
    if len(matrix) != 2 or any(len(row) != 2 for row in matrix):
        raise ValueError("density matrix must be 2x2")
    if tolerance < 0 or not math.isfinite(tolerance):
        raise ValueError("tolerance must be finite and non-negative")

    a = _finite_complex(matrix[0][0], "rho[0,0]")
    b = _finite_complex(matrix[0][1], "rho[0,1]")
    c = _finite_complex(matrix[1][0], "rho[1,0]")
    d = _finite_complex(matrix[1][1], "rho[1,1]")

    if abs(a.imag) > tolerance or abs(d.imag) > tolerance:
        raise ValueError("density matrix diagonal must be real")
    if abs(b - c.conjugate()) > tolerance:
        raise ValueError("density matrix must be Hermitian")
    if not math.isclose((a + d).real, 1.0, rel_tol=0.0, abs_tol=tolerance):
        raise ValueError("density matrix trace must equal one")

    a_real, d_real = a.real, d.real
    determinant = a_real * d_real - abs(b) ** 2
    if a_real < -tolerance or d_real < -tolerance or determinant < -tolerance:
        raise ValueError("density matrix must be positive semidefinite")

    return ((complex(a_real, 0.0), b), (c, complex(d_real, 0.0)))


def purity(matrix: Sequence[Sequence[complex]]) -> float:
    """Return Tr(rho^2) for a validated 2x2 density matrix."""
    rho = validate_density_matrix(matrix)
    a, b = rho[0]
    c, d = rho[1]
    value = (a * a + b * c + c * b + d * d).real
    # Remove tiny floating-point excursions outside the theoretical interval.
    return min(1.0, max(0.5, value))


def shannon_entropy(probabilities: Sequence[float]) -> float:
    """Return Shannon entropy in bits for a normalized probability vector."""
    if not probabilities:
        raise ValueError("probabilities must not be empty")
    values = [float(p) for p in probabilities]
    if any(not math.isfinite(p) or p < 0 for p in values):
        raise ValueError("probabilities must be finite and non-negative")
    if not math.isclose(sum(values), 1.0, rel_tol=0.0, abs_tol=1e-10):
        raise ValueError("probabilities must sum to one")
    return -sum(p * math.log2(p) for p in values if p > 0)


def von_neumann_entropy(matrix: Sequence[Sequence[complex]]) -> float:
    """Return -Tr(rho log2 rho) using the analytic eigenvalues for 2x2 rho."""
    rho = validate_density_matrix(matrix)
    a = rho[0][0].real
    b = rho[0][1]
    d = rho[1][1].real
    discriminant = math.sqrt(max(0.0, (a - d) ** 2 + 4.0 * abs(b) ** 2))
    eigenvalues = ((1.0 + discriminant) / 2.0, (1.0 - discriminant) / 2.0)
    return -sum(value * math.log2(value) for value in eigenvalues if value > 0)

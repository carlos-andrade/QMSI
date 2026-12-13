# QMSI — Mathematical Foundations V1

**Status:** implementation baseline for mathematical primitives; channel mapping, phase model and predictive interpretation remain unapproved.

## 1. Scope

This document records the first executable mathematical layer for the QMSI two-dimensional complex state space. It implements generic linear-algebra and information-theory invariants only. It does not infer market direction, assign channel weights, estimate phase, classify regimes or predict future returns.

## 2. State vector

The V1 state is a normalized vector in \(\mathbb{C}^2\):

\[
|\psi\rangle = \begin{bmatrix}\alpha\\\beta\end{bmatrix},
\qquad |\alpha|^2+|\beta|^2=1.
\]

The normalize_state function normalizes a finite, non-zero two-component vector. The validate_state function checks the invariant without silently modifying the input. The code does not attach market semantics to arbitrary user-supplied amplitudes.

## 3. Density matrix

For a pure state:

\[
\rho=|\psi\rangle\langle\psi|.
\]

The pure_density_matrix function constructs the outer product. The density_matrix_from_ensemble function constructs a classical statistical mixture \(\rho=\sum_i w_i |\psi_i\rangle\langle\psi_i|\), requiring non-negative normalized weights.

The validate_density_matrix function checks 2x2 shape, finite entries, Hermiticity, unit trace and positive semidefiniteness. These are mathematical validity conditions, not evidence that the representation is economically informative.

## 4. Scalar measures

- purity: \(\mathrm{Tr}(\rho^2)\), expected in [1/2, 1] for a valid 2D density matrix.
- shannon_entropy: Shannon entropy in bits for a separately supplied normalized probability distribution.
- von_neumann_entropy: \(-\mathrm{Tr}(\rho\log_2\rho)\), evaluated from the analytic eigenvalues of a 2x2 Hermitian density matrix.

Shannon entropy of directional internal intensities and von Neumann entropy are distinct quantities. Neither is a calibrated probability of a future market event.

## 5. Explicitly deferred

The following are not implemented or approved by this increment:

1. Mapping channels P, F, V, L and R into evidence variables.
2. Channel normalization, weights, windows and missing-data policy.
3. Phase estimation and interference. The specification requires a causal phase method and a comparison against the no-interference baseline before approval.
4. Market-state classification (continuity, deceleration, absorption, exhaustion, transition and reversal).
5. Future-event labels, horizons, probability calibration and trading performance claims.

## 6. Numerical and testing policy

The implementation uses Python standard complex arithmetic and analytic 2x2 eigenvalues; it introduces no numerical linear algebra dependency. Floating-point tolerances are explicit. Tests cover normalization, global-phase invariance of the pure-state density matrix, Hermiticity, trace, positivity, purity and both entropy definitions.

Passing synthetic unit tests verifies code invariants only. It does not validate tick data, market hypotheses or predictive performance.

## 7. Numerical stability correction — 2026-12-13

The normalization routine was changed to scale the two amplitudes by the largest absolute component before calculating the Euclidean norm. This avoids overflow from squaring large but finite components and avoids underflow for very small representable components.

The zero-vector and absolute `zero_tolerance` checks are preserved without forming a potentially overflowing product. The normalized result is mathematically equivalent to the original formula within floating-point precision.

Regression coverage was added in `tests/test_quantum_state_numerics.py` for:
- components near the upper finite range of binary64;
- large finite components whose squared magnitudes overflow;
- very small finite components when zero tolerance is explicitly disabled;
- rejection of the zero vector;
- preservation of the configured absolute zero tolerance.

A local isolated run of this new test module passed **6 tests**. This is not a full-suite or GitHub Actions result. The correction does not change the state-space definition, channel mapping, phase model, or predictive interpretation.

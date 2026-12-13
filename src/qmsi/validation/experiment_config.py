"""Immutable, hashable preregistration metadata for QMSI experiments.

This module records an experiment design. It does not choose market thresholds,
classify states, or claim that a configuration is empirically valid.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import TypeAlias

from qmsi.validation.label_windows import HorizonKind, LabelHorizon

ParameterValue: TypeAlias = str | int | float | bool


@dataclass(frozen=True, slots=True)
class ExperimentParameter:
    """One explicit, unit-bearing experiment parameter."""

    parameter_id: str
    value: ParameterValue
    unit: str
    rationale: str

    def __post_init__(self) -> None:
        for field in ("parameter_id", "unit", "rationale"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if isinstance(self.value, float) and not math.isfinite(self.value):
            raise ValueError("parameter value must be finite")
        if not isinstance(self.value, (str, int, float, bool)):
            raise TypeError("parameter value must be a JSON scalar")


@dataclass(frozen=True, slots=True)
class ExperimentConfig:
    """Frozen preregistration envelope for one target-label experiment.

    Parameters are stored as an ordered tuple rather than a mutable mapping.
    The fingerprint is deterministic for the same configuration content.
    """

    experiment_id: str
    config_version: str
    protocol_version: str
    code_version: str
    instrument: str
    contract: str
    dataset_version: str
    dataset_sha256: str
    horizon: LabelHorizon
    reference_direction_method: str
    scale_method: str
    price_basis: str
    revision_policy: str
    session_policy: str
    parameters: tuple[ExperimentParameter, ...]
    random_seed: int | None = None

    def __post_init__(self) -> None:
        required_strings = (
            "experiment_id", "config_version", "protocol_version", "code_version",
            "instrument", "contract", "dataset_version", "reference_direction_method",
            "scale_method", "price_basis", "revision_policy", "session_policy",
        )
        for field in required_strings:
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if not isinstance(self.horizon, LabelHorizon):
            raise TypeError("horizon must be LabelHorizon")
        if not isinstance(self.dataset_sha256, str) or len(self.dataset_sha256) != 64:
            raise ValueError("dataset_sha256 must be a 64-character SHA-256 digest")
        if any(char not in "0123456789abcdef" for char in self.dataset_sha256):
            raise ValueError("dataset_sha256 must be lowercase hexadecimal")
        if not isinstance(self.parameters, tuple) or any(
            not isinstance(item, ExperimentParameter) for item in self.parameters
        ):
            raise TypeError("parameters must be a tuple of ExperimentParameter")
        parameter_ids = [item.parameter_id for item in self.parameters]
        if len(parameter_ids) != len(set(parameter_ids)):
            raise ValueError("parameter_id values must be unique")
        if self.random_seed is not None and (
            isinstance(self.random_seed, bool)
            or not isinstance(self.random_seed, int)
            or self.random_seed < 0
        ):
            raise ValueError("random_seed must be a non-negative integer or None")

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-compatible representation with stable field ordering."""
        return {
            "experiment_id": self.experiment_id,
            "config_version": self.config_version,
            "protocol_version": self.protocol_version,
            "code_version": self.code_version,
            "instrument": self.instrument,
            "contract": self.contract,
            "dataset_version": self.dataset_version,
            "dataset_sha256": self.dataset_sha256,
            "horizon": {"kind": self.horizon.kind.value, "value": self.horizon.value},
            "reference_direction_method": self.reference_direction_method,
            "scale_method": self.scale_method,
            "price_basis": self.price_basis,
            "revision_policy": self.revision_policy,
            "session_policy": self.session_policy,
            "parameters": [
                {
                    "parameter_id": item.parameter_id,
                    "value": item.value,
                    "unit": item.unit,
                    "rationale": item.rationale,
                }
                for item in self.parameters
            ],
            "random_seed": self.random_seed,
        }

    @property
    def sha256(self) -> str:
        """Hash canonical JSON; the hash identifies content, not validity."""
        payload = json.dumps(
            self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

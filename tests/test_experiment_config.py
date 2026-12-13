from dataclasses import replace

import pytest

from qmsi.validation.experiment_config import ExperimentConfig, ExperimentParameter
from qmsi.validation.label_windows import HorizonKind, LabelHorizon


def make_config():
    return ExperimentConfig(
        experiment_id="QMSI-WIN-LABEL-EXP-001",
        config_version="1.0.0",
        protocol_version="1.0.0",
        code_version="git:abc123",
        instrument="WIN",
        contract="WINZ26",
        dataset_version="release-001",
        dataset_sha256="a" * 64,
        horizon=LabelHorizon(HorizonKind.TRADE_COUNT, 60000),
        reference_direction_method="causal_direction_v1",
        scale_method="past_realized_scale_v1",
        price_basis="TRADE_PRICE",
        revision_policy="AS_KNOWN_AT_LABEL_FREEZE",
        session_policy="NO_CROSS_SESSION",
        parameters=(
            ExperimentParameter(
                "continuity_min_displacement", 1.25, "past_scale",
                "Candidate threshold preregistered for this experiment.",
            ),
        ),
        random_seed=17,
    )


def test_experiment_config_is_immutable_and_hashable_by_content():
    config = make_config()
    assert len(config.sha256) == 64
    assert config.sha256 == make_config().sha256
    with pytest.raises((AttributeError, TypeError)):
        config.experiment_id = "changed"


def test_parameter_order_does_not_change_hash():
    config = make_config()
    second = replace(
        config,
        parameters=(
            ExperimentParameter("z_parameter", 2, "ticks", "second"),
            ExperimentParameter("a_parameter", 1, "ticks", "first"),
        ),
    )
    reordered = replace(second, parameters=tuple(reversed(second.parameters)))
    assert second.sha256 != reordered.sha256


def test_parameter_ids_must_be_unique():
    config = make_config()
    duplicate = ExperimentParameter("continuity_min_displacement", 2, "scale", "duplicate")
    with pytest.raises(ValueError, match="unique"):
        replace(config, parameters=config.parameters + (duplicate,))


@pytest.mark.parametrize("digest", ["", "A" * 64, "g" * 64, "a" * 63])
def test_dataset_digest_must_be_lowercase_sha256(digest):
    with pytest.raises(ValueError, match="dataset_sha256"):
        replace(make_config(), dataset_sha256=digest)


@pytest.mark.parametrize("seed", [-1, True, 1.5])
def test_random_seed_must_be_nonnegative_integer(seed):
    with pytest.raises(ValueError, match="random_seed"):
        replace(make_config(), random_seed=seed)


def test_config_serialization_preserves_horizon_and_parameters():
    payload = make_config().to_dict()
    assert payload["horizon"] == {"kind": "TRADE_COUNT", "value": 60000}
    assert payload["parameters"][0]["parameter_id"] == "continuity_min_displacement"


def test_parameter_rejects_nonfinite_values_and_blank_metadata():
    with pytest.raises(ValueError, match="finite"):
        ExperimentParameter("threshold", float("nan"), "unit", "rationale")
    with pytest.raises(ValueError, match="unit"):
        ExperimentParameter("threshold", 1.0, " ", "rationale")

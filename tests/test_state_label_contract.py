from datetime import datetime, timezone

import pytest

from qmsi.validation.state_label_contract import (
    CriterionEvidence,
    CriterionStatus,
    MarketState,
    StateLabelStatus,
    evaluate_state_criteria,
)


def criterion(name, status, reason="fixture"):
    return CriterionEvidence(name, status, reason)


def test_each_state_is_evaluated_independently_and_can_overlap():
    continuity = evaluate_state_criteria(
        MarketState.CONTINUITY, (criterion("displacement", CriterionStatus.SATISFIED),)
    )
    absorption = evaluate_state_criteria(
        MarketState.ABSORPTION, (criterion("flow_response", CriterionStatus.SATISFIED),)
    )
    reversal = evaluate_state_criteria(
        MarketState.REVERSAL, (criterion("opposite_persistence", CriterionStatus.SATISFIED),)
    )
    assert continuity.status is StateLabelStatus.TRUE
    assert absorption.status is StateLabelStatus.TRUE
    assert reversal.status is StateLabelStatus.TRUE


def test_known_failed_required_criterion_makes_conjunction_false():
    result = evaluate_state_criteria(
        MarketState.ABSORPTION,
        (
            criterion("classified_flow", CriterionStatus.UNAVAILABLE),
            criterion("limited_response", CriterionStatus.NOT_SATISFIED),
        ),
    )
    assert result.status is StateLabelStatus.FALSE


def test_ambiguous_is_not_silently_converted_to_false():
    result = evaluate_state_criteria(
        MarketState.TRANSITION,
        (criterion("distribution_shift", CriterionStatus.AMBIGUOUS),),
    )
    assert result.status is StateLabelStatus.AMBIGUOUS


def test_unavailable_is_not_silently_converted_to_false():
    result = evaluate_state_criteria(
        MarketState.ABSORPTION,
        (criterion("aggressor_coverage", CriterionStatus.UNAVAILABLE),),
    )
    assert result.status is StateLabelStatus.UNAVAILABLE


def test_all_criteria_must_be_satisfied_for_true():
    result = evaluate_state_criteria(
        MarketState.CONTINUITY,
        (
            criterion("terminal_displacement", CriterionStatus.SATISFIED),
            criterion("path_persistence", CriterionStatus.SATISFIED),
            criterion("invalidation", CriterionStatus.SATISFIED),
        ),
    )
    assert result.status is StateLabelStatus.TRUE


def test_duplicate_criterion_ids_rejected():
    with pytest.raises(ValueError, match="unique"):
        evaluate_state_criteria(
            MarketState.CONTINUITY,
            (
                criterion("same", CriterionStatus.SATISFIED),
                criterion("same", CriterionStatus.SATISFIED),
            ),
        )


def test_non_finite_observed_value_rejected():
    with pytest.raises(ValueError, match="finite"):
        CriterionEvidence("x", CriterionStatus.SATISFIED, "fixture", float("inf"))


def test_invalid_status_type_rejected():
    with pytest.raises(TypeError, match="CriterionStatus"):
        CriterionEvidence("x", "TRUE", "fixture")


def test_decision_timestamp_must_be_utc():
    from datetime import timedelta
    from qmsi.validation.state_label_contract import (
        MultiLabelStateResult, StateLabelDecision,
    )
    decisions = tuple(
        StateLabelDecision(
            state=state,
            status=StateLabelStatus.UNAVAILABLE,
            criteria=(criterion("not_implemented", CriterionStatus.UNAVAILABLE),),
            reason_codes=("not_implemented",),
        )
        for state in MarketState
    )
    with pytest.raises(ValueError, match="UTC"):
        MultiLabelStateResult(
            decision_timestamp=datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=1))),
            horizon_kind="TRADE_COUNT", horizon_value=10, session_id="S",
            contract_id="WIN", dataset_version="v1", dataset_sha256="a" * 64,
            experiment_config_sha256="b" * 64, criteria_version="v1",
            decisions=decisions,
        )


def test_result_requires_exactly_six_states():
    from qmsi.validation.state_label_contract import (
        MultiLabelStateResult, StateLabelDecision,
    )
    one = StateLabelDecision(
        state=MarketState.CONTINUITY,
        status=StateLabelStatus.UNAVAILABLE,
        criteria=(criterion("not_implemented", CriterionStatus.UNAVAILABLE),),
        reason_codes=("not_implemented",),
    )
    with pytest.raises(ValueError, match="exactly the six"):
        MultiLabelStateResult(
            decision_timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            horizon_kind="TRADE_COUNT", horizon_value=10, session_id="S",
            contract_id="WIN", dataset_version="v1", dataset_sha256="a" * 64,
            experiment_config_sha256="b" * 64, criteria_version="v1",
            decisions=(one,),
        )

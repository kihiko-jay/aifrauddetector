"""Integration-style tests for refund flow (with mocked DB)."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.fraud_engine.rule_engine import RuleContext
from app.services.fraud_engine.risk_scorer import evaluate_refund_request, RiskScorer
from app.services.fraud_engine.ml_interface import get_ml_fraud_probability


@pytest.mark.asyncio
async def test_evaluate_refund_request_returns_decision():
    """evaluate_refund_request returns approve/reject/escalate with full payload."""
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=MagicMock(
        scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[]))),
    ))
    # If no rules in DB, get_enabled_rules returns []
    with patch("app.services.fraud_engine.risk_scorer.get_enabled_rules",
               new_callable=AsyncMock, return_value=[]):
        context = RuleContext(
            user_id=str(uuid.uuid4()),
            order_id=str(uuid.uuid4()),
            amount_cents=10000,
            currency="USD",
        )
        result = await evaluate_refund_request(mock_session, context, use_ml=True)
    assert result.decision in ("approve", "reject", "escalate")
    assert 0 <= result.final_score <= 100
    assert result.decision_reason
    assert isinstance(result.triggered_rules, list)
    assert isinstance(result.rule_contributions, list)


@pytest.mark.asyncio
async def test_mock_fraud_scenario_high_risk():
    """High-risk context produces reject or escalate."""
    context = RuleContext(
        user_id=str(uuid.uuid4()),
        order_id=str(uuid.uuid4()),
        amount_cents=80000,
        currency="USD",
        user_refund_count_90d=4,
        user_order_count=1,
        user_first_order_amount_cents=80000,
        distinct_cards_count=5,
        request_ip_country="XX",
        shipping_country="US",
        ip_mismatch=True,
        is_vpn_or_proxy=True,
        high_risk_country=True,
        chargeback_count=2,
    )
    ml_prob = await get_ml_fraud_probability(context.to_features())
    assert ml_prob is not None
    assert ml_prob > 0.5
    scorer = RiskScorer()
    from app.services.fraud_engine.rule_engine import RuleResult
    # Simulate high rule contributions
    results = [
        RuleResult("cb", "Chargeback", 40, 80, True, "chargebacks", {}),
        RuleResult("ip", "IP Mismatch", 25, 25, True, "mismatch", {}),
        RuleResult("val", "High Value", 20, 20, True, "high", {}),
    ]
    out = scorer.evaluate(results, ml_prob)
    assert out.decision in ("reject", "escalate")
    assert out.final_score >= 31

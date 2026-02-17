"""Unit tests for fraud risk engine: rules and risk scorer."""

import pytest

from app.services.fraud_engine.rules import (
    chargeback_history,
    first_time_high_value,
    high_refund_frequency,
    high_value_refund,
    ip_mismatch,
    multiple_cards,
    suspicious_geolocation,
)
from app.services.fraud_engine.rule_engine import RuleContext
from app.services.fraud_engine.risk_scorer import RiskScorer


class TestHighRefundFrequency:
    def test_not_triggered_when_under_limit(self, sample_rule_context):
        sample_rule_context.user_refund_count_90d = 2
        result = high_refund_frequency(sample_rule_context, {"max_refunds": 3})
        assert result.triggered is False
        assert result.score_contribution == 0

    def test_triggered_when_over_limit(self, sample_rule_context):
        sample_rule_context.user_refund_count_90d = 5
        result = high_refund_frequency(
            sample_rule_context,
            {"max_refunds": 3, "score_per_refund": 15},
        )
        assert result.triggered is True
        assert result.score_contribution > 0


class TestIPMismatch:
    def test_not_triggered_when_match(self, sample_rule_context):
        sample_rule_context.ip_mismatch = False
        result = ip_mismatch(sample_rule_context, {})
        assert result.triggered is False

    def test_triggered_when_mismatch(self, sample_rule_context):
        sample_rule_context.ip_mismatch = True
        result = ip_mismatch(
            sample_rule_context,
            {"score_if_mismatch": 25},
        )
        assert result.triggered is True
        assert result.score_contribution == 25


class TestHighValueRefund:
    def test_not_triggered_below_threshold(self, sample_rule_context):
        sample_rule_context.amount_cents = 10000
        result = high_value_refund(
            sample_rule_context,
            {"threshold_cents": 50000},
        )
        assert result.triggered is False

    def test_triggered_above_threshold(self, sample_rule_context):
        sample_rule_context.amount_cents = 60000
        result = high_value_refund(
            sample_rule_context,
            {"threshold_cents": 50000, "score_contribution": 20},
        )
        assert result.triggered is True
        assert result.score_contribution == 20


class TestChargebackHistory:
    def test_not_triggered_no_chargebacks(self, sample_rule_context):
        result = chargeback_history(sample_rule_context, {})
        assert result.triggered is False

    def test_triggered_with_chargebacks(self, sample_rule_context):
        sample_rule_context.chargeback_count = 2
        result = chargeback_history(
            sample_rule_context,
            {"score_per_chargeback": 40},
        )
        assert result.triggered is True
        assert result.score_contribution == 80


class TestRiskScorer:
    def test_auto_approve_threshold(self, sample_rule_context):
        from app.services.fraud_engine.rule_engine import RuleResult
        results = [
            RuleResult("r1", "Rule 1", 10, 5, False, "ok", {}),
            RuleResult("r2", "Rule 2", 10, 10, False, "ok", {}),
        ]
        scorer = RiskScorer(auto_approve_max=30, manual_review_max=70, auto_reject_min=71)
        out = scorer.evaluate(results, ml_probability=None)
        assert out.final_score <= 30
        assert out.decision == "approve"

    def test_escalate_threshold(self):
        from app.services.fraud_engine.rule_engine import RuleResult
        results = [
            RuleResult("r1", "Rule 1", 20, 25, True, "risk", {}),
            RuleResult("r2", "Rule 2", 20, 25, True, "risk", {}),
        ]
        scorer = RiskScorer(auto_approve_max=30, manual_review_max=70, auto_reject_min=71)
        out = scorer.evaluate(results, ml_probability=None)
        assert 31 <= out.final_score <= 70
        assert out.decision == "escalate"

    def test_auto_reject_threshold(self, high_risk_context):
        from app.services.fraud_engine.rule_engine import RuleResult
        results = [
            RuleResult("r1", "Chargeback", 40, 40, True, "chargeback", {}),
            RuleResult("r2", "IP Mismatch", 25, 25, True, "mismatch", {}),
            RuleResult("r3", "High Value", 20, 20, True, "high", {}),
        ]
        scorer = RiskScorer(auto_approve_max=30, manual_review_max=70, auto_reject_min=71)
        out = scorer.evaluate(results, ml_probability=0.8)
        assert out.final_score >= 71
        assert out.decision == "reject"
        assert out.triggered_rules
        assert out.rule_contributions


class TestExplainability:
    def test_result_contains_triggered_rules_and_contributions(self, high_risk_context):
        from app.services.fraud_engine.rule_engine import RuleResult
        results = [
            RuleResult("a", "A", 10, 15, True, "msg", {}),
            RuleResult("b", "B", 10, 0, False, "ok", {}),
        ]
        scorer = RiskScorer()
        out = scorer.evaluate(results, None)
        assert isinstance(out.triggered_rules, list)
        assert isinstance(out.rule_contributions, list)
        assert out.decision_reason

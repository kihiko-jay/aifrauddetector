"""Risk scoring: aggregate rule results, apply thresholds, optional ML."""

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.services.fraud_engine.ml_interface import get_ml_fraud_probability
from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    evaluate_rules,
    get_enabled_rules,
)

# Import rules to register them
from app.services.fraud_engine import rules  # noqa: F401

settings = get_settings()


@dataclass
class FraudEvaluationResult:
    """Full explainability payload for a refund evaluation."""

    final_score: int
    decision: str  # "approve" | "reject" | "escalate"
    decision_reason: str
    triggered_rules: list[dict] = field(default_factory=list)
    rule_contributions: list[dict] = field(default_factory=list)
    ml_score: float | None = None
    ml_used: bool = False
    features_snapshot: dict | None = None


class RiskScorer:
    """Aggregate rule scores and apply thresholds."""

    def __init__(
        self,
        auto_approve_max: int | None = None,
        manual_review_max: int | None = None,
        auto_reject_min: int | None = None,
        use_ml: bool = True,
        ml_weight: float = 0.3,
    ):
        self.auto_approve_max = auto_approve_max or settings.fraud_auto_approve_max
        self.manual_review_max = manual_review_max or settings.fraud_manual_review_max
        self.auto_reject_min = auto_reject_min or settings.fraud_auto_reject_min
        self.use_ml = use_ml
        self.ml_weight = ml_weight

    def _rule_score(self, results: list[RuleResult]) -> float:
        """Weighted sum of rule contributions (capped at 100)."""
        total = 0.0
        for r in results:
            total += r.score_contribution
        return min(100.0, total)

    def _combine_with_ml(
        self,
        rule_score: float,
        ml_probability: float | None,
    ) -> tuple[float, bool, float | None]:
        """Combine rule score with ML probability. Returns (final_0_100, ml_used, ml_score)."""
        if not self.use_ml or ml_probability is None:
            return (rule_score, False, None)
        # Linear blend: (1 - ml_weight) * rule_score + ml_weight * (ml_probability * 100)
        ml_contribution = ml_probability * 100.0
        combined = (1 - self.ml_weight) * rule_score + self.ml_weight * ml_contribution
        return (min(100.0, combined), True, ml_probability)

    def _decision(self, final_score: float) -> tuple[str, str]:
        """Map score to decision and reason."""
        if final_score <= self.auto_approve_max:
            return "approve", "Risk score within auto-approve threshold"
        if final_score < self.auto_reject_min:
            return "escalate", "Risk score requires manual review"
        return "reject", "Risk score exceeds auto-reject threshold"

    def evaluate(
        self,
        rule_results: list[RuleResult],
        ml_probability: float | None = None,
    ) -> FraudEvaluationResult:
        """Produce final score and decision from rule results and optional ML."""
        rule_score = self._rule_score(rule_results)
        final_score, ml_used, ml_score = self._combine_with_ml(
            rule_score, ml_probability
        )
        decision, decision_reason = self._decision(final_score)
        triggered = [r for r in rule_results if r.triggered]
        triggered_rules = [
            {
                "rule_key": r.rule_key,
                "rule_name": r.rule_name,
                "message": r.message,
                "score_contribution": r.score_contribution,
            }
            for r in triggered
        ]
        rule_contributions = [
            {
                "rule_key": r.rule_key,
                "weight": r.weight,
                "score_contribution": r.score_contribution,
                "triggered": r.triggered,
            }
            for r in rule_results
        ]
        return FraudEvaluationResult(
            final_score=int(round(final_score)),
            decision=decision,
            decision_reason=decision_reason,
            triggered_rules=triggered_rules,
            rule_contributions=rule_contributions,
            ml_score=ml_score,
            ml_used=ml_used,
            features_snapshot=None,
        )


async def evaluate_refund_request(
    session: AsyncSession,
    context: RuleContext,
    use_ml: bool = True,
) -> FraudEvaluationResult:
    """
    Full pipeline: load rules, evaluate, optionally call ML, return result.
    """
    rules_list = await get_enabled_rules(session)
    rule_results = evaluate_rules(context, rules_list)
    features = context.to_features()
    ml_prob = None
    if use_ml:
        ml_prob = await get_ml_fraud_probability(features)
    scorer = RiskScorer(use_ml=use_ml)
    result = scorer.evaluate(rule_results, ml_prob)
    result.features_snapshot = features
    return result

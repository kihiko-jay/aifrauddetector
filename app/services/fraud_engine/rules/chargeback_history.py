"""Chargeback history rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("chargeback_history")
def chargeback_history(context: RuleContext, config: dict) -> RuleResult:
    """Score based on prior chargebacks."""
    score_per_chargeback = config.get("score_per_chargeback", 40)
    count = context.chargeback_count
    if count == 0:
        return RuleResult(
            rule_key="chargeback_history",
            rule_name="Chargeback History",
            weight=float(config.get("weight", 40)),
            score_contribution=0,
            triggered=False,
            message="No chargeback history",
            details={"chargeback_count": 0},
        )
    contribution = min(100, count * score_per_chargeback)
    return RuleResult(
        rule_key="chargeback_history",
        rule_name="Chargeback History",
        weight=float(config.get("weight", 40)),
        score_contribution=contribution,
        triggered=True,
        message=f"User has {count} prior chargeback(s)",
        details={"chargeback_count": count},
    )

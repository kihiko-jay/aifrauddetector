"""High-value refund threshold rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("high_value_refund")
def high_value_refund(context: RuleContext, config: dict) -> RuleResult:
    """Score if refund amount exceeds threshold."""
    threshold_cents = config.get("threshold_cents", 50000)
    score_contribution = config.get("score_contribution", 20)
    if context.amount_cents < threshold_cents:
        return RuleResult(
            rule_key="high_value_refund",
            rule_name="High Value Refund",
            weight=float(config.get("weight", 20)),
            score_contribution=0,
            triggered=False,
            message=f"Amount {context.amount_cents} below threshold {threshold_cents}",
            details={"amount_cents": context.amount_cents, "threshold_cents": threshold_cents},
        )
    return RuleResult(
        rule_key="high_value_refund",
        rule_name="High Value Refund",
        weight=float(config.get("weight", 20)),
        score_contribution=score_contribution,
        triggered=True,
        message=f"High value refund: {context.amount_cents} cents (threshold {threshold_cents})",
        details={"amount_cents": context.amount_cents, "threshold_cents": threshold_cents},
    )

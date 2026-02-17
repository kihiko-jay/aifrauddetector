"""High refund frequency per user rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("high_refund_frequency")
def high_refund_frequency(context: RuleContext, config: dict) -> RuleResult:
    """Score based on number of refunds in window_days."""
    window_days = config.get("window_days", 90)
    max_refunds = config.get("max_refunds", 3)
    score_per_refund = config.get("score_per_refund", 15)
    count = context.user_refund_count_90d
    if count <= max_refunds:
        return RuleResult(
            rule_key="high_refund_frequency",
            rule_name="High Refund Frequency",
            weight=float(config.get("weight", 15)),
            score_contribution=0,
            triggered=False,
            message=f"Refund count ({count}) within limit ({max_refunds})",
            details={"refund_count": count, "max_refunds": max_refunds},
        )
    extra = count - max_refunds
    contribution = min(100, extra * score_per_refund)
    return RuleResult(
        rule_key="high_refund_frequency",
        rule_name="High Refund Frequency",
        weight=float(config.get("weight", 15)),
        score_contribution=contribution,
        triggered=True,
        message=f"High refund frequency: {count} refunds in last {window_days} days",
        details={"refund_count": count, "max_refunds": max_refunds},
    )

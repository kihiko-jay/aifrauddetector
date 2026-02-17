"""First-time buyer high-value order rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("first_time_high_value")
def first_time_high_value(context: RuleContext, config: dict) -> RuleResult:
    """Score if first order is high value and user is requesting refund."""
    threshold_cents = config.get("threshold_cents", 30000)
    score = config.get("score", 30)
    first_order_amount = context.user_first_order_amount_cents
    if first_order_amount is None or context.user_order_count > 1:
        return RuleResult(
            rule_key="first_time_high_value",
            rule_name="First-Time Buyer High Value",
            weight=float(config.get("weight", 30)),
            score_contribution=0,
            triggered=False,
            message="Not first order or no first order amount",
            details={"user_order_count": context.user_order_count},
        )
    if first_order_amount < threshold_cents:
        return RuleResult(
            rule_key="first_time_high_value",
            rule_name="First-Time Buyer High Value",
            weight=float(config.get("weight", 30)),
            score_contribution=0,
            triggered=False,
            message=f"First order amount {first_order_amount} below threshold",
            details={"first_order_amount_cents": first_order_amount},
        )
    return RuleResult(
        rule_key="first_time_high_value",
        rule_name="First-Time Buyer High Value",
        weight=float(config.get("weight", 30)),
        score_contribution=score,
        triggered=True,
        message=f"First-time buyer high value order: {first_order_amount} cents",
        details={"first_order_amount_cents": first_order_amount},
    )

"""IP vs shipping address mismatch rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("ip_mismatch")
def ip_mismatch(context: RuleContext, config: dict) -> RuleResult:
    """Score if request IP country differs from shipping country."""
    score_if_mismatch = config.get("score_if_mismatch", 25)
    if not context.ip_mismatch:
        return RuleResult(
            rule_key="ip_mismatch",
            rule_name="IP vs Shipping Mismatch",
            weight=float(config.get("weight", 25)),
            score_contribution=0,
            triggered=False,
            message="IP country matches shipping country",
            details={
                "request_ip_country": context.request_ip_country,
                "shipping_country": context.shipping_country,
            },
        )
    return RuleResult(
        rule_key="ip_mismatch",
        rule_name="IP vs Shipping Mismatch",
        weight=float(config.get("weight", 25)),
        score_contribution=score_if_mismatch,
        triggered=True,
        message="IP country does not match shipping address",
        details={
            "request_ip_country": context.request_ip_country,
            "shipping_country": context.shipping_country,
        },
    )

"""Multiple cards per account rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("multiple_cards")
def multiple_cards(context: RuleContext, config: dict) -> RuleResult:
    """Score based on number of distinct payment cards."""
    max_cards = config.get("max_cards", 3)
    score_per_extra = config.get("score_per_extra_card", 10)
    count = context.distinct_cards_count
    if count <= max_cards:
        return RuleResult(
            rule_key="multiple_cards",
            rule_name="Multiple Cards Per Account",
            weight=float(config.get("weight", 12)),
            score_contribution=0,
            triggered=False,
            message=f"Card count ({count}) within limit ({max_cards})",
            details={"distinct_cards": count, "max_cards": max_cards},
        )
    extra = count - max_cards
    contribution = min(100, extra * score_per_extra)
    return RuleResult(
        rule_key="multiple_cards",
        rule_name="Multiple Cards Per Account",
        weight=float(config.get("weight", 12)),
        score_contribution=contribution,
        triggered=True,
        message=f"Multiple cards on account: {count} distinct cards",
        details={"distinct_cards": count, "max_cards": max_cards},
    )

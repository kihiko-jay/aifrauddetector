"""Rule-based fraud engine: load rules from DB and evaluate context."""

from dataclasses import dataclass, field
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fraud_rule import FraudRule


@dataclass
class RuleResult:
    """Result of a single rule evaluation."""

    rule_key: str
    rule_name: str
    weight: float
    score_contribution: float
    triggered: bool
    message: str
    details: dict = field(default_factory=dict)


@dataclass
class RuleContext:
    """Context passed to fraud rules for evaluation."""

    user_id: str
    order_id: str
    amount_cents: int
    currency: str
    # User/order metadata
    user_refund_count_90d: int = 0
    user_order_count: int = 0
    user_first_order_amount_cents: int | None = None
    distinct_cards_count: int = 0
    # Geo
    request_ip_country: str | None = None
    shipping_country: str | None = None
    ip_mismatch: bool = False
    is_vpn_or_proxy: bool = False
    high_risk_country: bool = False
    # History
    chargeback_count: int = 0
    # Extra
    extra: dict = field(default_factory=dict)

    def to_features(self) -> dict[str, Any]:
        """Feature dict for ML interface."""
        return {
            "user_refund_count_90d": self.user_refund_count_90d,
            "user_order_count": self.user_order_count,
            "user_first_order_amount_cents": self.user_first_order_amount_cents,
            "distinct_cards_count": self.distinct_cards_count,
            "request_ip_country": self.request_ip_country,
            "shipping_country": self.shipping_country,
            "ip_mismatch": self.ip_mismatch,
            "is_vpn_or_proxy": self.is_vpn_or_proxy,
            "high_risk_country": self.high_risk_country,
            "chargeback_count": self.chargeback_count,
            "amount_cents": self.amount_cents,
        }


# Registry: rule_key -> evaluator(context, config) -> RuleResult
RULE_REGISTRY: dict[str, Callable[["RuleContext", dict], RuleResult]] = {}


def register_rule(rule_key: str):
    """Decorator to register a rule evaluator."""

    def decorator(fn: Callable[[RuleContext, dict], RuleResult]):
        RULE_REGISTRY[rule_key] = fn
        return fn

    return decorator


async def get_enabled_rules(session: AsyncSession) -> list[FraudRule]:
    """Load enabled fraud rules from DB ordered by sort_order."""
    result = await session.execute(
        select(FraudRule)
        .where(FraudRule.is_enabled == True)
        .order_by(FraudRule.sort_order)
    )
    return list(result.scalars().all())


def evaluate_rules(context: RuleContext, rules: list[FraudRule]) -> list[RuleResult]:
    """Evaluate all rules against context. Returns list of RuleResult."""
    results: list[RuleResult] = []
    for rule in rules:
        evaluator = RULE_REGISTRY.get(rule.rule_key)
        if not evaluator:
            results.append(
                RuleResult(
                    rule_key=rule.rule_key,
                    rule_name=rule.name,
                    weight=float(rule.weight),
                    score_contribution=0,
                    triggered=False,
                    message="Rule not implemented",
                    details={},
                )
            )
            continue
        result = evaluator(context, rule.config or {})
        results.append(result)
    return results

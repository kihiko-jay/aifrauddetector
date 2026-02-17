"""Suspicious geolocation (VPN, high-risk country) rule."""

from app.services.fraud_engine.rule_engine import (
    RuleContext,
    RuleResult,
    register_rule,
)


@register_rule("suspicious_geolocation")
def suspicious_geolocation(context: RuleContext, config: dict) -> RuleResult:
    """Score if IP from high-risk country or VPN/proxy."""
    high_risk_countries = config.get("high_risk_countries") or []
    vpn_score = config.get("vpn_score", 20)
    high_risk_score = config.get("high_risk_country_score", 25)
    details: dict = {}
    contribution = 0
    triggered = False
    if context.is_vpn_or_proxy:
        contribution += vpn_score
        triggered = True
        details["vpn_or_proxy"] = True
    if context.high_risk_country and context.request_ip_country:
        contribution += high_risk_score
        triggered = True
        details["high_risk_country"] = context.request_ip_country
    contribution = min(100, contribution)
    return RuleResult(
        rule_key="suspicious_geolocation",
        rule_name="Suspicious Geolocation",
        weight=float(config.get("weight", 20)),
        score_contribution=contribution,
        triggered=triggered,
        message="Suspicious geolocation (VPN or high-risk country)" if triggered else "Geolocation OK",
        details=details or {"ok": True},
    )

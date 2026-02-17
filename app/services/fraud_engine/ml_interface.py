"""Pluggable ML model interface for fraud probability. Model-agnostic."""

from typing import Any

# Optional: import real model (e.g. sklearn, tensorflow) when available
# from app.services.fraud_engine.ml_model import load_model, predict


async def get_ml_fraud_probability(features: dict[str, Any]) -> float | None:
    """
    Return fraud probability in [0, 1] or None if ML is disabled/unavailable.
    Mock implementation; replace with real model inference (e.g. sklearn, TF).
    """
    return _mock_ml_score(features)


def _mock_ml_score(features: dict[str, Any]) -> float:
    """Shared mock logic (sync)."""
    score = 0.0
    if features.get("chargeback_count", 0) > 0:
        score += 0.4
    if features.get("ip_mismatch"):
        score += 0.2
    if features.get("user_refund_count_90d", 0) > 3:
        score += 0.2
    if features.get("high_risk_country"):
        score += 0.15
    if features.get("is_vpn_or_proxy"):
        score += 0.1
    if (features.get("amount_cents") or 0) > 50000:
        score += 0.1
    return min(1.0, score)


def get_ml_fraud_probability_sync(features: dict[str, Any]) -> float | None:
    """Synchronous version for use in Celery or non-async code."""
    return _mock_ml_score(features)

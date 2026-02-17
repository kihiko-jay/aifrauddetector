"""Tests for ML fraud probability interface (mock)."""

import pytest

from app.services.fraud_engine.ml_interface import (
    get_ml_fraud_probability,
    get_ml_fraud_probability_sync,
    _mock_ml_score,
)


@pytest.mark.asyncio
async def test_ml_returns_float_between_0_and_1():
    features = {
        "chargeback_count": 0,
        "ip_mismatch": False,
        "user_refund_count_90d": 0,
        "high_risk_country": False,
        "is_vpn_or_proxy": False,
        "amount_cents": 10000,
    }
    score = await get_ml_fraud_probability(features)
    assert score is not None
    assert 0 <= score <= 1


@pytest.mark.asyncio
async def test_ml_higher_with_risk_features():
    low_risk = {
        "chargeback_count": 0,
        "ip_mismatch": False,
        "user_refund_count_90d": 0,
        "high_risk_country": False,
        "is_vpn_or_proxy": False,
        "amount_cents": 10000,
    }
    high_risk = {
        "chargeback_count": 1,
        "ip_mismatch": True,
        "user_refund_count_90d": 5,
        "high_risk_country": True,
        "is_vpn_or_proxy": True,
        "amount_cents": 100000,
    }
    low_score = await get_ml_fraud_probability(low_risk)
    high_score = await get_ml_fraud_probability(high_risk)
    assert high_score > low_score


def test_sync_mock_same_as_async():
    features = {"chargeback_count": 1, "ip_mismatch": True}
    sync_score = get_ml_fraud_probability_sync(features)
    assert sync_score == _mock_ml_score(features)
    assert 0 <= sync_score <= 1

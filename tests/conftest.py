"""Pytest fixtures: test client, rule contexts for risk engine tests."""

import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest_asyncio.fixture
async def client():
    """HTTP client for API tests (requires DB/Redis for full flow)."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture
def sample_rule_context():
    """Sample RuleContext for unit tests."""
    from app.services.fraud_engine.rule_engine import RuleContext
    return RuleContext(
        user_id=str(uuid.uuid4()),
        order_id=str(uuid.uuid4()),
        amount_cents=10000,
        currency="USD",
        user_refund_count_90d=0,
        user_order_count=5,
        user_first_order_amount_cents=5000,
        distinct_cards_count=1,
        request_ip_country="US",
        shipping_country="US",
        ip_mismatch=False,
        is_vpn_or_proxy=False,
        high_risk_country=False,
        chargeback_count=0,
    )


@pytest.fixture
def high_risk_context():
    """High-risk RuleContext (multiple refunds, IP mismatch, chargeback)."""
    from app.services.fraud_engine.rule_engine import RuleContext
    return RuleContext(
        user_id=str(uuid.uuid4()),
        order_id=str(uuid.uuid4()),
        amount_cents=60000,
        currency="USD",
        user_refund_count_90d=5,
        user_order_count=1,
        user_first_order_amount_cents=60000,
        distinct_cards_count=4,
        request_ip_country="XX",
        shipping_country="US",
        ip_mismatch=True,
        is_vpn_or_proxy=True,
        high_risk_country=True,
        chargeback_count=1,
    )
